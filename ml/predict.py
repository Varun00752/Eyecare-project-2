import json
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
_MODEL_PATH = None
_MODEL_LOAD_ERROR = None
_FAST_PREDICTOR = None
_FAST_PREDICTOR_KEY = None


def _resolve_model_spec(model):
    """Inspect any loaded Keras model for input size, preprocessing mode, Grad-CAM layer, and rescaling."""
    in_shape = getattr(model, "input_shape", None)
    if isinstance(in_shape, list):
        in_shape = in_shape[0]
    img_size = 300
    if in_shape and len(in_shape) >= 3 and isinstance(in_shape[1], int) and in_shape[1] >= 64:
        img_size = int(in_shape[1])

    # Check if model or nested backbone already contains a Rescaling/Normalization layer (expects 0..255)
    has_rescaling = False
    last_conv = None
    for layer in model.layers:
        cls_name = layer.__class__.__name__.lower()
        if "rescaling" in cls_name:
            has_rescaling = True
        if hasattr(layer, "layers"):
            for sub in layer.layers:
                scls = sub.__class__.__name__.lower()
                if "rescaling" in scls:
                    has_rescaling = True
                if ("conv2d" in scls and "depthwise" not in scls) or sub.name == "top_conv":
                    last_conv = sub.name
        elif ("conv2d" in cls_name and "depthwise" not in cls_name) or layer.name == "top_conv":
            last_conv = layer.name

    mname = (getattr(model, "name", "") or "").lower()
    if "v3" in mname or img_size == 384:
        preprocess_mode = "clahe"
        model_label = f"EyeCare V3 ({img_size}\u00d7{img_size})"
    elif "v4" in mname or img_size == 300:
        preprocess_mode = "raw"
        model_label = f"EyeCare V4 (EfficientNet-B3 \u00b7 {img_size}\u00d7{img_size})"
    else:
        preprocess_mode = "ben_graham"
        model_label = f"EfficientNet ({img_size}\u00d7{img_size})"

    # Allow optional sidecar override via ml/model_config.json
    cfg_path = os.path.join(os.path.dirname(__file__), "model_config.json")
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if isinstance(cfg, dict):
                preprocess_mode = cfg.get("preprocess", preprocess_mode)
                model_label = cfg.get("model_label", model_label)
        except Exception:
            pass

    return {
        "img_size": img_size,
        "last_conv": last_conv or "top_conv",
        "expects_0_255": has_rescaling,
        "preprocess": preprocess_mode,
        "model_label": model_label,
    }


def load_model_once(model_path=None):
    """
    Lazy-load a Keras DR model (defaults to ml/dr_model.keras).
    Reloads automatically if `model_path` changes so multiple models can be benchmarked cleanly.
    Records load errors explicitly when a model file exists on disk so they are never masked as demo mode.
    """
    global _MODEL, _MODEL_LOADED, _MODEL_PATH, _MODEL_LOAD_ERROR, _FAST_PREDICTOR, _FAST_PREDICTOR_KEY
    target_path = os.path.abspath(model_path) if model_path else os.path.abspath(
        os.path.join(os.path.dirname(__file__), "dr_model.keras")
    )
    if _MODEL_LOADED and _MODEL_PATH == target_path:
        return _MODEL

    _FAST_PREDICTOR = None
    _FAST_PREDICTOR_KEY = None
    _MODEL_PATH = target_path
    _MODEL_LOAD_ERROR = None

    if os.path.exists(target_path):
        try:
            import tensorflow as tf
            _MODEL = tf.keras.models.load_model(target_path, compile=False)
            print(f"[ML Module] Successfully loaded real model from {target_path}")
        except Exception as e:
            _MODEL_LOAD_ERROR = f"Failed to load trained DR model ({os.path.basename(target_path)}): {e}"
            print(f"[ML Module] ERROR: {_MODEL_LOAD_ERROR}")
            _MODEL = None
    else:
        print(f"[ML Module] {os.path.basename(target_path)} not found. Running in DEMO MODE.")
        _MODEL = None

    _MODEL_LOADED = True
    return _MODEL


def warmup_model(model_path=None):
    """Pre-load the model and compile its single-pass Grad-CAM graph for fast localhost scans."""
    model = load_model_once(model_path=model_path)
    if model is None:
        return False
    try:
        import tensorflow as tf
        spec = _resolve_model_spec(model)
        dummy = tf.zeros((1, spec["img_size"], spec["img_size"], 3), dtype=tf.float32)
        runner = _get_fast_predictor(model, last_conv=spec["last_conv"])
        _ = runner(dummy)
        print(f"[ML Module] Warmed up {os.path.basename(_MODEL_PATH or 'model')} "
              f"({spec['img_size']}x{spec['img_size']}, grad_cam={spec['last_conv']}).")
        return True
    except Exception as e:
        print(f"[ML Module] Warmup skipped ({e}).")
        return False


def get_model_status(model_path=None, load=True):
    """Return structured status for the trained DR model (`loaded`, `demo_mode`, `error`)."""
    target_path = os.path.abspath(model_path) if model_path else os.path.abspath(
        os.path.join(os.path.dirname(__file__), "dr_model.keras")
    )
    if load:
        model = load_model_once(model_path=target_path)
    else:
        model = _MODEL if (_MODEL_LOADED and _MODEL_PATH == target_path) else None
    return {
        "loaded": model is not None,
        "demo_mode": (model is None and _MODEL_LOAD_ERROR is None and not os.path.exists(target_path)),
        "model_present": os.path.exists(target_path),
        "error": _MODEL_LOAD_ERROR,
        "model_path": target_path,
    }


def is_demo_mode():
    """Returns True only when running in simulated demo mode (model file absent without load error)."""
    return load_model_once() is None and _MODEL_LOAD_ERROR is None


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
    if h > 8000 or w > 8000:
        raise ValueError(f"Image dimensions too large ({w}x{h}). Maximum supported side is 8000 pixels.")

    # Fundus check: dark border around circular orange-red region
    if not is_fundus_photo(img):
        raise ValueError("This does not look like a retinal image. Please upload a fundus photograph.")

    return img, None


def _crop_with_box(img, tol=10):
    """Crop surrounding black borders and return (cropped_img, (y0, y1, x0, x1))."""
    h, w = img.shape[:2]
    gray = img if len(img.shape) == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    mask = gray > tol
    if not mask.any():
        return img, (0, h, 0, w)

    ys = np.where(mask.any(1))[0]
    xs = np.where(mask.any(0))[0]
    if len(ys) == 0 or len(xs) == 0:
        return img, (0, h, 0, w)

    y0, y1 = int(ys[0]), int(ys[-1]) + 1
    x0, x1 = int(xs[0]), int(xs[-1]) + 1
    cropped = img[y0:y1, x0:x1]
    if cropped.shape[0] == 0 or cropped.shape[1] == 0:
        return img, (0, h, 0, w)
    return cropped, (y0, y1, x0, x1)


def crop_black_borders(img, tol=10):
    """Crop surrounding black borders common in fundus photography."""
    cropped, _ = _crop_with_box(img, tol=tol)
    return cropped


def _square_pad_with_box(img):
    """Center-pad rectangular crops to square and return (padded_img, (side, y0, x0, h, w))."""
    h, w = img.shape[:2]
    if h == w:
        return img, (h, 0, 0, h, w)
    side = max(h, w)
    padded = np.zeros((side, side, 3), dtype=img.dtype)
    y0 = (side - h) // 2
    x0 = (side - w) // 2
    padded[y0:y0 + h, x0:x0 + w] = img
    return padded, (side, y0, x0, h, w)


def _square_pad(img):
    """Center-pad rectangular crops to square so resizing preserves circular retinal anatomy."""
    padded, _ = _square_pad_with_box(img)
    return padded


def _apply_enhancement(resized_bgr, mode="raw", img_size=300):
    """Apply the model-matched retinal enhancement transform to a resized BGR image."""
    if mode == "raw":
        return resized_bgr
    if mode == "clahe":
        lab = cv2.cvtColor(resized_bgr, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        cl = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(l_ch)
        return cv2.cvtColor(cv2.merge((cl, a_ch, b_ch)), cv2.COLOR_LAB2BGR)
    if mode == "bg_then_clahe":
        bg = cv2.addWeighted(resized_bgr, 4, cv2.GaussianBlur(resized_bgr, (0, 0), img_size / 30), -4, 128)
        lab = cv2.cvtColor(bg, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        cl = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(l_ch)
        return cv2.cvtColor(cv2.merge((cl, a_ch, b_ch)), cv2.COLOR_LAB2BGR)
    # Default Ben Graham local color normalization
    return cv2.addWeighted(
        resized_bgr, 4, cv2.GaussianBlur(resized_bgr, (0, 0), img_size / 30), -4, 128
    )


def _prepare_inputs(path, img_size=300, mode="raw"):
    """Return (enhanced_float32_bgr, display_orig_bgr, quality_warning, quality_info, geom)."""
    img, _ = validate_image(path)
    orig_h, orig_w = img.shape[:2]
    cropped, crop_box = _crop_with_box(img)
    warning, quality_info = _assess_image_quality(cropped)
    squared, pad_box = _square_pad_with_box(cropped)
    resized = cv2.resize(squared, (img_size, img_size), interpolation=cv2.INTER_AREA)

    enhanced_bgr = _apply_enhancement(resized, mode=mode, img_size=img_size)

    # Build display base matching EXACT original aspect ratio (capped cleanly at 960px)
    scale = min(1.0, 960.0 / float(max(orig_h, orig_w)))
    disp_w = max(1, int(round(orig_w * scale)))
    disp_h = max(1, int(round(orig_h * scale)))
    display_base = (
        cv2.resize(img, (disp_w, disp_h), interpolation=cv2.INTER_AREA)
        if scale < 1.0
        else img.copy()
    )
    geom = {
        "img_size": img_size,
        "crop_box": crop_box,
        "pad_box": pad_box,
        "disp_scale": scale,
        "disp_shape": (disp_h, disp_w),
    }
    return enhanced_bgr.astype(np.float32), display_base, warning, quality_info, geom


def _map_cam_to_display(cam, display_base, geom):
    """
    Smoothly upscale `cam` (e.g. 12x12) with cubic interpolation + Gaussian blur,
    remove square-padding offsets, and place it back onto `display_base`'s exact coordinates
    so Grad-CAM aligns pixel-for-pixel with the Original Fundus in the comparison slider.
    """
    img_size = geom["img_size"]
    cy0, cy1, cx0, cx1 = geom["crop_box"]
    side, py0, px0, crop_h, crop_w = geom["pad_box"]
    scale = geom["disp_scale"]
    disp_h, disp_w = geom["disp_shape"]

    # 1. Smoothly upscale raw CAM grid to model input size to eliminate blocky polygons
    cam_f = np.maximum(np.asarray(cam, dtype=np.float32), 0.0)
    cam_up = cv2.resize(cam_f, (img_size, img_size), interpolation=cv2.INTER_CUBIC)
    sigma = max(4.0, img_size * 0.032)
    cam_up = cv2.GaussianBlur(cam_up, (0, 0), sigmaX=sigma, sigmaY=sigma)

    # 2. Un-pad square margins back to cropped retinal proportions
    sy0 = max(0, int(round(py0 * img_size / float(side))))
    sy1 = min(img_size, max(sy0 + 1, int(round((py0 + crop_h) * img_size / float(side)))))
    sx0 = max(0, int(round(px0 * img_size / float(side))))
    sx1 = min(img_size, max(sx0 + 1, int(round((px0 + crop_w) * img_size / float(side)))))
    cam_cropped = cam_up[sy0:sy1, sx0:sx1]

    # 3. Project cropped CAM cleanly onto exact display coordinates of the original fundus
    dy0 = max(0, int(round(cy0 * scale)))
    dy1 = min(disp_h, max(dy0 + 1, int(round(cy1 * scale))))
    dx0 = max(0, int(round(cx0 * scale)))
    dx1 = min(disp_w, max(dx0 + 1, int(round(cx1 * scale))))

    full_cam = np.zeros((disp_h, disp_w), dtype=np.float32)
    full_cam[dy0:dy1, dx0:dx1] = cv2.resize(
        cam_cropped, (dx1 - dx0, dy1 - dy0), interpolation=cv2.INTER_CUBIC
    )

    # 4. Suppress activation on black background border outside the circular retina
    gray = cv2.cvtColor(display_base, cv2.COLOR_BGR2GRAY)
    fg_mask = (gray > 12).astype(np.float32)
    fg_mask = cv2.GaussianBlur(fg_mask, (0, 0), sigmaX=max(2.0, min(disp_h, disp_w) * 0.008))
    full_cam = np.maximum(full_cam * fg_mask, 0.0)
    max_val = float(full_cam.max())
    if max_val > 1e-8:
        full_cam = full_cam / max_val
    return full_cam


def preprocess(path, img_size=300, mode="raw"):
    """
    Preprocess fundus image for active retinal DR model inference:
    crop black borders, preserve aspect ratio via square padding, resize to target size (300x300),
    returning float32 pixel values in 0-255.
    """
    enhanced_bgr, _, warning, _, _ = _prepare_inputs(path, img_size=img_size, mode=mode)
    return enhanced_bgr, warning


def overlay_heatmap(img_bgr, cam):
    """
    Clinically readable blue-to-crimson Grad-CAM overlay:
    - Outer black borders stay pure dark/black (suppressed via foreground mask)
    - Inside the circular retinal field, a sapphire-blue -> azure -> amber-gold -> crimson LUT
      avoids muddy green haze over orange retinas while highlighting focal lesions crisply.
    """
    h, w = img_bgr.shape[:2]
    base = np.float32(np.clip(img_bgr, 0, 255))
    cam_resized = cv2.resize(
        np.asarray(cam, dtype=np.float32),
        (w, h),
        interpolation=cv2.INTER_CUBIC,
    )
    cam_norm = np.clip(cam_resized, 0.0, 1.0)

    # Custom smooth BGR LUT (zero muddy green mid-band):
    # 0.00 deep sapphire blue -> 0.32 azure/cyan-blue -> 0.58 warm gold -> 0.80 orange -> 1.00 crimson
    pts_x = np.array([0.0, 0.32, 0.58, 0.80, 1.0], dtype=np.float32)
    xs_lut = np.linspace(0.0, 1.0, 256, dtype=np.float32)
    lut_b = np.interp(xs_lut, pts_x, [175.0, 225.0, 40.0, 10.0, 15.0])
    lut_g = np.interp(xs_lut, pts_x, [35.0, 110.0, 200.0, 130.0, 25.0])
    lut_r = np.interp(xs_lut, pts_x, [5.0, 20.0, 250.0, 255.0, 225.0])
    lut = np.stack([lut_b, lut_g, lut_r], axis=-1).astype(np.float32)

    cam_idx = np.clip(np.round(np.power(cam_norm, 1.2) * 255.0), 0, 255).astype(np.int32)
    heatmap_colored = lut[cam_idx]

    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    fg_mask = cv2.GaussianBlur((gray > 24).astype(np.float32), (0, 0), sigmaX=max(2.0, min(h, w) * 0.008))
    alpha = (0.40 + 0.34 * np.power(cam_norm, 1.1)) * fg_mask
    alpha_3c = alpha[:, :, None]

    blended = base * (1.0 - alpha_3c) + heatmap_colored * alpha_3c
    return np.uint8(np.clip(blended, 0, 255))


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
                if predictions.shape[-1] == 1:
                    pred_class = tf.cast(tf.clip_by_value(tf.round(predictions[0, 0]), 0.0, 4.0), tf.int64)
                    loss = predictions[:, 0]
                else:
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
                if predictions.shape[-1] == 1:
                    pred_class = tf.cast(tf.clip_by_value(tf.round(predictions[0, 0]), 0.0, 4.0), tf.int64)
                    loss = predictions[:, 0]
                else:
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
        print(f"[ML Grad-CAM] Real Grad-CAM failed ({e}).")
        raise RuntimeError(f"Real Grad-CAM execution failed: {e}") from e


def _regression_to_probs(score):
    """Convert a continuous regression score (0..4) into smooth normalized class probabilities."""
    dists = np.array([(float(score) - g) ** 2 for g in range(5)], dtype=np.float32)
    weights = np.exp(-2.0 * dists)
    return (weights / np.sum(weights)).tolist()


def predict_dr(image_path, output_dir=None, model_path=None):
    """
    Run Diabetic Retinopathy prediction on the image at `image_path`.
    Auto-detects input size, last Conv2D Grad-CAM layer, and classification vs regression output
    when a custom `model_path` (or replacement ml/dr_model.keras) is supplied.
    """
    t0 = time.perf_counter()
    model = load_model_once(model_path=model_path)
    if _MODEL_LOAD_ERROR:
        raise RuntimeError(_MODEL_LOAD_ERROR)
    if model is None and os.environ.get("EYECARE_REQUIRE_REAL_MODEL") == "1":
        raise RuntimeError(
            f"Real DR model is required (EYECARE_REQUIRE_REAL_MODEL=1) but was not found at {_MODEL_PATH}."
        )
    spec = (
        _resolve_model_spec(model)
        if model is not None
        else {
            "img_size": 300,
            "last_conv": "top_conv",
            "expects_0_255": True,
            "preprocess": "raw",
            "model_label": "Demo Simulation Mode",
        }
    )
    preprocessed_img, natural_img, warning, quality_info, geom = _prepare_inputs(
        image_path, img_size=spec["img_size"], mode=spec["preprocess"]
    )

    is_demo = False
    grade = 0
    confidence = 0.0
    probs = [0.0] * 5
    cam = None

    if model is not None:
        try:
            import tensorflow as tf
            img_rgb = cv2.cvtColor(preprocessed_img, cv2.COLOR_BGR2RGB)
            if not spec["expects_0_255"]:
                img_rgb = img_rgb / 255.0
            img_input = tf.constant(np.expand_dims(img_rgb, axis=0), dtype=tf.float32)
            runner = _get_fast_predictor(model, last_conv=spec["last_conv"])
            preds_t, cam_t, grade_t = runner(img_input)
            preds = preds_t.numpy()
            if len(preds) == 1:
                grade = int(grade_t.numpy())
                probs = _regression_to_probs(preds[0])
                confidence = float(probs[grade])
            else:
                grade = int(grade_t.numpy())
                probs = [float(p) for p in preds]
                confidence = float(preds[grade])
            cam = cam_t.numpy()
            is_demo = False
        except Exception as e:
            print(f"[ML Predict] ERROR: Real inference failed ({e}).")
            raise RuntimeError(f"Real DR model inference failed: {e}") from e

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
    display_cam = _map_cam_to_display(cam, natural_img, geom)
    metrics = compute_screening_metrics(
        rounded_probs,
        cam=display_cam,
        natural_img=natural_img,
        quality_info=quality_info,
        inference_ms=elapsed_ms,
    )
    metrics["model_label"] = spec["model_label"]
    metrics["input_size"] = spec["img_size"]

    # Overlay Grad-CAM on original-proportion fundus image with clean intensity-weighted alpha
    overlay = overlay_heatmap(natural_img, display_cam)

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
