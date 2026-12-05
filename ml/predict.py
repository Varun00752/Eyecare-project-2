import os
import time
import uuid
import numpy as np
import cv2

LABELS = ["No DR", "Mild", "Moderate", "Severe", "Proliferative DR"]

GRADE_ADVICE = {
    0: "No signs detected. Repeat screening every 12 months.",
    1: "Mild changes. Control blood sugar, re-screen in 6-12 months.",
    2: "Moderate. Consult an ophthalmologist within 1-3 months.",
    3: "Severe. Consult an ophthalmologist urgently.",
    4: "Proliferative. Seek immediate specialist care."
}

_MODEL = None
_MODEL_LOADED = False
_FAST_PREDICTOR = None
_FAST_PREDICTOR_KEY = None


def load_model_once():
    """
    Lazy-load the EfficientNet model (ml/dr_model.keras).
    If missing or load fails, gracefully fall back to demo mode.
    """
    global _MODEL, _MODEL_LOADED, _FAST_PREDICTOR, _FAST_PREDICTOR_KEY
    if _MODEL_LOADED:
        return _MODEL

    _FAST_PREDICTOR = None
    _FAST_PREDICTOR_KEY = None

    model_path = os.path.join(os.path.dirname(__file__), "dr_model.keras")
    if os.path.exists(model_path):
        try:
            import tensorflow as tf
            _MODEL = tf.keras.models.load_model(model_path, compile=False)
            print(f"[ML Module] Successfully loaded real model from {model_path}")
        except Exception as e:
            print(f"[ML Module] Warning: Failed to load model file ({e}). Falling back to DEMO MODE.")
            _MODEL = None
    else:
        print("[ML Module] dr_model.keras not found. Running in DEMO MODE.")
        _MODEL = None

    _MODEL_LOADED = True
    return _MODEL


def warmup_model():
    """Pre-load dr_model.keras and compile the single-pass Grad-CAM graph for fast localhost scans."""
    model = load_model_once()
    if model is None:
        return False
    try:
        import tensorflow as tf
        dummy = tf.zeros((1, 380, 380, 3), dtype=tf.float32)
        runner = _get_fast_predictor(model, last_conv="top_conv")
        _ = runner(dummy)
        print("[ML Module] Warmed up EfficientNet-B3 + top_conv Grad-CAM graph.")
        return True
    except Exception as e:
        print(f"[ML Module] Warmup skipped ({e}).")
        return False


def is_demo_mode():
    """Returns True if running in fallback demo mode (i.e. model not loaded)."""
    return load_model_once() is None


def is_fundus_photo(img):
    """
    Check if the image resembles a retinal fundus photograph:
    Requires a dark/black border surrounding a circular orange-red region.
    """
    h, w = img.shape[:2]
    # Check corners for dark border
    m = max(5, min(h, w) // 10)
    tl = np.mean(img[:m, :m])
    tr = np.mean(img[:m, -m:])
    bl = np.mean(img[-m:, :m])
    br = np.mean(img[-m:, -m:])
    corner_mean = (tl + tr + bl + br) / 4.0

    # Check center region for circular orange-red characteristics
    ch_start, ch_end = h // 4, 3 * h // 4
    cw_start, cw_end = w // 4, 3 * w // 4
    center = img[ch_start:ch_end, cw_start:cw_end]

    b_mean = np.mean(center[:, :, 0])
    g_mean = np.mean(center[:, :, 1])
    r_mean = np.mean(center[:, :, 2])
    center_mean = np.mean(center)

    # 1. Red dominance & minimum illumination in center
    is_red_dominant = (r_mean > 40) and (r_mean > b_mean * 1.25) and (r_mean > g_mean * 0.95)

    # 2. Dark border surrounding the circular region
    has_dark_border = (corner_mean < 55) or (center_mean > corner_mean * 1.6 and corner_mean < 90)

    # 3. Reddish-orange hue percentage in HSV
    hsv_center = cv2.cvtColor(center, cv2.COLOR_BGR2HSV)
    hue = hsv_center[:, :, 0]
    sat = hsv_center[:, :, 1]
    val = hsv_center[:, :, 2]
    red_orange_mask = ((hue <= 28) | (hue >= 160)) & (sat >= 25) & (val >= 35)
    red_orange_fraction = np.mean(red_orange_mask)

    return bool(is_red_dominant and has_dark_border and (red_orange_fraction >= 0.40))


def _assess_image_quality(cropped_img):
    """
    Assess capture quality (sharpness, illumination, glare, resolution).
    Returns (warning_str_or_None, quality_dict).
    """
    warnings = []
    h, w = cropped_img.shape[:2]
    min_dim = min(h, w)
    if min_dim < 200:
        warnings.append(
            f"Low-resolution retinal crop ({w}x{h}px); subtle microaneurysms may be harder to detect."
        )

    gray = cv2.cvtColor(cropped_img, cv2.COLOR_BGR2GRAY)
    ch0, ch1 = h // 4, max(h // 4 + 1, 3 * h // 4)
    cw0, cw1 = w // 4, max(w // 4 + 1, 3 * w // 4)
    center_gray = gray[ch0:ch1, cw0:cw1]
    center_mean = float(np.mean(center_gray))
    overexposed_frac = float(np.mean(center_gray >= 245))

    if center_mean < 30.0:
        warnings.append("Image appears dark or underexposed; re-capture with better illumination.")
    elif overexposed_frac > 0.30:
        warnings.append("High glare or overexposure detected; reflections may obscure lesions.")

    sample_gray = cv2.resize(gray, (380, 380), interpolation=cv2.INTER_AREA)
    lap_var = float(cv2.Laplacian(sample_gray, cv2.CV_64F).var())
    if lap_var < 12.0:
        warnings.append("Image appears severely out of focus; capture a sharper fundus photo for best reliability.")

    # Smoothly roll focus (0-40), illumination/glare (0-40), and resolution (0-20) into 0-100 score
    focus_pts = min(40.0, (lap_var / 55.0) * 40.0)
    if center_mean < 40.0:
        exposure_pts = max(0.0, (center_mean / 40.0) * 40.0)
    elif center_mean > 190.0:
        exposure_pts = max(0.0, 40.0 - ((center_mean - 190.0) / 65.0) * 30.0)
    else:
        exposure_pts = 40.0
    exposure_pts = max(0.0, exposure_pts - overexposed_frac * 50.0)
    res_pts = min(20.0, (min_dim / 380.0) * 20.0)

    quality_score = int(round(np.clip(focus_pts + exposure_pts + res_pts, 0, 100)))
    if quality_score >= 75:
        quality_label = "Good"
    elif quality_score >= 50:
        quality_label = "Fair"
    else:
        quality_label = "Low Quality"

    quality_info = {
        "quality_score": quality_score,
        "quality_label": quality_label,
        "sharpness_var": round(lap_var, 1),
        "brightness_mean": round(center_mean, 1),
        "resolution": f"{w}x{h}",
    }
    return (" ".join(warnings) if warnings else None), quality_info


def compute_screening_metrics(probs, cam=None, natural_img=None, quality_info=None, inference_ms=None):
    """
    Compute transparent, clinically meaningful screening indicators directly
    from the model probabilities, Grad-CAM activation map, and image checks.
    """
    metrics = {}

    if probs and len(probs) == 5:
        referable_risk = round(float(sum(probs[2:])), 4)
        if referable_risk >= 0.50:
            referable_status = "Specialist Referral Advised"
        elif referable_risk >= 0.25:
            referable_status = "Monitor Closely"
        else:
            referable_status = "Routine Follow-Up"

        sorted_p = sorted([float(p) for p in probs], reverse=True)
        decision_margin = round(float(sorted_p[0] - sorted_p[1]), 4)
        if decision_margin >= 0.35:
            certainty_band = "High Certainty"
        elif decision_margin >= 0.15:
            certainty_band = "Moderate Certainty"
        else:
            certainty_band = "Borderline"

        metrics.update({
            "referable_risk": referable_risk,
            "referable_status": referable_status,
            "decision_margin": decision_margin,
            "certainty_band": certainty_band,
        })

    if cam is not None:
        cam_resized = cv2.resize(cam, (natural_img.shape[1], natural_img.shape[0])) if natural_img is not None else cam
        if natural_img is not None:
            retinal_mask = cv2.cvtColor(natural_img, cv2.COLOR_BGR2GRAY) > 10
            vals = cam_resized[retinal_mask] if retinal_mask.any() else cam_resized.ravel()
        else:
            vals = cam_resized.ravel()
        cov = float(np.mean(vals >= 0.50))
        if cov < 0.20:
            pattern = "Localized Focus"
        elif cov <= 0.40:
            pattern = "Regional Cluster"
        else:
            pattern = "Diffuse Pattern"
        metrics["attention_coverage"] = round(cov, 4)
        metrics["attention_pattern"] = pattern

    if quality_info:
        metrics.update(quality_info)

    if inference_ms is not None:
        metrics["inference_ms"] = round(float(inference_ms), 1)

    return metrics


def validate_image(path):
    """
    Validate input image format, readable status, dimensions, and fundus characteristics.
    Returns (cv2_image, warning_message).
    Raises ValueError if not a valid image or does not look like a fundus photograph.
    """
    if not os.path.exists(path):
        raise ValueError("Image file not found.")

    img = cv2.imread(path)
    if img is None:
        raise ValueError("File is not a valid or readable image.")

    h, w = img.shape[:2]
    if h < 100 or w < 100:
        raise ValueError(f"Image too small ({w}x{h}). Minimum size required is 100x100 pixels.")

    # Fundus check: dark border around circular orange-red region
    if not is_fundus_photo(img):
        raise ValueError("This does not look like a retinal image. Please upload a fundus photograph.")

    return img, None


def crop_black_borders(img, tol=10):
    """Crop surrounding black borders common in fundus photography."""
    if len(img.shape) == 2:
        mask = img > tol
        return img[np.ix_(mask.any(1), mask.any(0))]

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    mask = gray > tol

    if not mask.any():
        return img

    check_shape = img[np.ix_(mask.any(1), mask.any(0))]
    if check_shape.shape[0] == 0 or check_shape.shape[1] == 0:
        return img
    return check_shape


def _square_pad(img):
    """Center-pad rectangular crops to square so resizing preserves circular retinal anatomy."""
    h, w = img.shape[:2]
    if h == w:
        return img
    side = max(h, w)
    padded = np.zeros((side, side, 3), dtype=img.dtype)
    y0 = (side - h) // 2
    x0 = (side - w) // 2
    padded[y0:y0 + h, x0:x0 + w] = img
    return padded


def _prepare_inputs(path, img_size=380):
    """Return (ben_graham_float32_bgr, natural_resized_uint8_bgr, quality_warning, quality_info)."""
    img, _ = validate_image(path)
    cropped = crop_black_borders(img)
    warning, quality_info = _assess_image_quality(cropped)
    squared = _square_pad(cropped)
    resized = cv2.resize(squared, (img_size, img_size), interpolation=cv2.INTER_AREA)

    # Ben Graham local color normalization (matches EfficientNetB3 Kaggle training)
    enhanced_bgr = cv2.addWeighted(
        resized, 4, cv2.GaussianBlur(resized, (0, 0), img_size / 30), -4, 128
    )
    return enhanced_bgr.astype(np.float32), resized, warning, quality_info


def preprocess(path, img_size=380):
    """
    Preprocess fundus image to match EfficientNetB3 training:
    1. Validate and crop black borders
    2. Center square-pad to preserve retinal geometry and resize to 380x380
    3. Apply Ben Graham local color normalization
    4. Return float32 BGR array with pixel values in 0-255
    """
    enhanced_bgr, _, warning, _ = _prepare_inputs(path, img_size=img_size)
    return enhanced_bgr, warning


def overlay_heatmap(img_bgr, cam):
    """Overlay CAM heatmap over a retinal fundus image."""
    cam_resized = cv2.resize(cam, (img_bgr.shape[1], img_bgr.shape[0]))
    cam_normalized = np.uint8(255 * np.clip(cam_resized, 0, 1))
    heatmap_colored = cv2.applyColorMap(cam_normalized, cv2.COLORMAP_JET)

    # 60% original image + 40% heatmap overlay
    base = np.uint8(np.clip(img_bgr, 0, 255))
    overlay = cv2.addWeighted(base, 0.6, heatmap_colored, 0.4, 0)
    return overlay


def generate_demo_gradcam(img_shape, seed_val=42):
    """Generate a simulated Grad-CAM attention heatmap for demo fallback mode."""
    h, w = img_shape[:2]
    np.random.seed(seed_val % 1000)

    y, x = np.ogrid[:h, :w]
    center_y, center_x = h // 2 + np.random.randint(-25, 25), w // 2 + np.random.randint(-35, 35)
    dist_from_center = np.sqrt((x - center_x) ** 2 + (y - center_y) ** 2)

    cam = np.exp(-dist_from_center ** 2 / (2 * (40 + np.random.randint(10, 30)) ** 2))

    for _ in range(3):
        sx = np.random.randint(40, w - 40)
        sy = np.random.randint(40, h - 40)
        d = np.sqrt((x - sx) ** 2 + (y - sy) ** 2)
        cam += 0.45 * np.exp(-d ** 2 / (2 * (18 + np.random.randint(5, 15)) ** 2))

    cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
    return cam.astype(np.float32)


def _get_fast_predictor(model, last_conv="top_conv"):
    """
    Build and cache a compiled single-pass tf.function that returns
    (class_probabilities, grad_cam_heatmap, predicted_class) targeting `last_conv`.
    Eliminates duplicate forward passes during inference + Grad-CAM.
    """
    global _FAST_PREDICTOR, _FAST_PREDICTOR_KEY
    key = (id(model), last_conv)
    if _FAST_PREDICTOR is not None and _FAST_PREDICTOR_KEY == key:
        return _FAST_PREDICTOR

    import tensorflow as tf

    nested_backbone = None
    head_start_idx = None
    for idx, layer in enumerate(model.layers):
        if isinstance(layer, tf.keras.Model) and any(sl.name == last_conv for sl in layer.layers):
            nested_backbone = layer
            head_start_idx = idx + 1
            break

    if nested_backbone is not None:
        conv_layer = nested_backbone.get_layer(last_conv)
        backbone_multi = tf.keras.models.Model(
            inputs=nested_backbone.input,
            outputs=[conv_layer.output, nested_backbone.output],
        )
        head_layers = model.layers[head_start_idx:]

        @tf.function
        def _run(img_batch):
            with tf.GradientTape() as tape:
                conv_outputs, bb_out = backbone_multi(img_batch, training=False)
                tape.watch(conv_outputs)
                x = bb_out
                for head_layer in head_layers:
                    try:
                        x = head_layer(x, training=False)
                    except TypeError:
                        x = head_layer(x)
                predictions = x
                pred_class = tf.argmax(predictions[0])
                loss = predictions[:, pred_class]
            grads = tape.gradient(loss, conv_outputs)
            pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
            heatmap = tf.squeeze(conv_outputs[0] @ pooled_grads[..., tf.newaxis])
            heatmap = tf.maximum(heatmap, 0.0) / (tf.math.reduce_max(heatmap) + 1e-8)
            return predictions[0], heatmap, pred_class
    else:
        grad_model = tf.keras.models.Model(
            inputs=model.input,
            outputs=[model.get_layer(last_conv).output, model.output],
        )

        @tf.function
        def _run(img_batch):
            with tf.GradientTape() as tape:
                conv_outputs, predictions = grad_model(img_batch, training=False)
                tape.watch(conv_outputs)
                pred_class = tf.argmax(predictions[0])
                loss = predictions[:, pred_class]
            grads = tape.gradient(loss, conv_outputs)
            pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
            heatmap = tf.squeeze(conv_outputs[0] @ pooled_grads[..., tf.newaxis])
            heatmap = tf.maximum(heatmap, 0.0) / (tf.math.reduce_max(heatmap) + 1e-8)
            return predictions[0], heatmap, pred_class

    _FAST_PREDICTOR = _run
    _FAST_PREDICTOR_KEY = key
    return _FAST_PREDICTOR


def grad_cam(model, preprocessed_img, last_conv="top_conv"):
    """
    Compute Grad-CAM heatmap on `last_conv` (default `top_conv`) using TensorFlow GradientTape.
    Supports both flat models and nested Functional backbones (e.g. EfficientNetB3).
    """
    if model is None:
        return generate_demo_gradcam(preprocessed_img.shape), 0

    try:
        import tensorflow as tf
        img_rgb = cv2.cvtColor(preprocessed_img, cv2.COLOR_BGR2RGB)
        img_input = tf.constant(np.expand_dims(img_rgb, axis=0), dtype=tf.float32)
        runner = _get_fast_predictor(model, last_conv=last_conv)
        _, heatmap, pred_class = runner(img_input)
        return heatmap.numpy(), int(pred_class.numpy())
    except Exception as e:
        print(f"[ML Grad-CAM] Real Grad-CAM failed ({e}), generating demo heatmap.")
        return generate_demo_gradcam(preprocessed_img.shape), 0


def predict_dr(image_path, output_dir=None):
    """
    Run Diabetic Retinopathy prediction on the image at `image_path`.
    Uses real EfficientNet-B3 model with single-pass top_conv Grad-CAM when dr_model.keras is present,
    or falls back to deterministic demo mode if absent.

    Returns dict:
      {
        "grade": int (0-4),
        "label": str,
        "confidence": float (0-1),
        "probs": list[float] (sum=1.0),
        "heatmap_path": str (relative filename),
        "demo": bool,
        "warning": str or None,
        "advice": str,
        "metrics": dict
      }
    """
    t0 = time.perf_counter()
    preprocessed_img, natural_img, warning, quality_info = _prepare_inputs(image_path)
    model = load_model_once()

    is_demo = False
    grade = 0
    confidence = 0.0
    probs = [0.0] * 5
    cam = None

    if model is not None:
        try:
            import tensorflow as tf
            # The model's normalization layer expects RGB pixels in the 0-255 range.
            img_rgb = cv2.cvtColor(preprocessed_img, cv2.COLOR_BGR2RGB)
            img_input = tf.constant(np.expand_dims(img_rgb, axis=0), dtype=tf.float32)
            runner = _get_fast_predictor(model, last_conv="top_conv")
            preds_t, cam_t, grade_t = runner(img_input)
            preds = preds_t.numpy()
            grade = int(grade_t.numpy())
            confidence = float(preds[grade])
            probs = [float(p) for p in preds]
            cam = cam_t.numpy()
            is_demo = False
        except Exception as e:
            print(f"[ML Predict] Real inference error ({e}), falling back to demo mode.")
            model = None

    if model is None:
        # Fallback DEMO MODE when model file is missing or fails
        is_demo = True
        img_raw = cv2.imread(image_path)
        stat_hash = int(np.mean(img_raw) * 100 + img_raw.shape[0] * 3)
        np.random.seed(stat_hash % 9999)

        grade_pool = [0, 1, 2, 2, 3, 4]
        grade = int(np.random.choice(grade_pool))

        logits = np.random.uniform(0.1, 0.4, size=5)
        logits[grade] = np.random.uniform(1.2, 2.5)
        exp_l = np.exp(logits)
        probs = (exp_l / np.sum(exp_l)).tolist()
        confidence = float(probs[grade])

        cam = generate_demo_gradcam(preprocessed_img.shape, seed_val=stat_hash)

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    rounded_probs = [round(p, 4) for p in probs]
    metrics = compute_screening_metrics(
        rounded_probs,
        cam=cam,
        natural_img=natural_img,
        quality_info=quality_info,
        inference_ms=elapsed_ms,
    )

    # Overlay Grad-CAM on the natural cropped retinal image for clinical legibility
    overlay = overlay_heatmap(natural_img, cam)

    heatmap_filename = f"heatmap_{uuid.uuid4().hex[:12]}.png"
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        heatmap_save_path = os.path.join(output_dir, heatmap_filename)
    else:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        heatmap_save_path = os.path.join(base_dir, "static", "heatmaps", heatmap_filename)
        os.makedirs(os.path.dirname(heatmap_save_path), exist_ok=True)

    cv2.imwrite(heatmap_save_path, overlay)

    return {
        "grade": grade,
        "label": LABELS[grade],
        "confidence": round(confidence, 4),
        "probs": rounded_probs,
        "heatmap_path": heatmap_filename,
        "demo": is_demo,
        "warning": warning,
        "advice": GRADE_ADVICE[grade],
        "metrics": metrics,
    }


def predict_infection(path):
    """Optional bonus: eye infection screening. Returns None if model does not exist."""
    return None
