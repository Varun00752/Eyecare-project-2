import os
import cv2
import numpy as np
from ml.predict import predict_dr, load_model_once, is_demo_mode, LABELS

def create_synthetic_retina(filename, condition="normal"):
    """Generate realistic synthetic fundus photos with different retinal conditions."""
    img = np.zeros((300, 300, 3), dtype=np.uint8)
    
    # Base retinal background: orange-red circular eye fundus
    cv2.circle(img, (150, 150), 135, (18, 65, 195), -1)  # BGR
    # Macula (darker reddish center)
    cv2.circle(img, (120, 150), 25, (10, 40, 140), -1)
    # Optic disc (yellowish-bright circular region)
    cv2.circle(img, (200, 150), 22, (90, 200, 245), -1)
    
    # Blood vessels: branching arcs
    cv2.ellipse(img, (180, 150), (60, 40), 30, 0, 180, (10, 20, 110), 3)
    cv2.ellipse(img, (180, 150), (70, 50), -30, 0, 180, (10, 20, 110), 2)
    cv2.ellipse(img, (150, 150), (90, 70), 60, 0, 160, (10, 25, 120), 2)

    if condition == "mild":
        # A few small microaneurysms (tiny dark red dots)
        np.random.seed(101)
        for _ in range(8):
            rx = np.random.randint(90, 170)
            ry = np.random.randint(90, 210)
            cv2.circle(img, (rx, ry), 2, (5, 5, 80), -1)

    elif condition == "moderate":
        # Multiple microaneurysms + hard exudates (bright yellowish lipid deposits)
        np.random.seed(202)
        for _ in range(16):
            rx = np.random.randint(80, 200)
            ry = np.random.randint(80, 220)
            cv2.circle(img, (rx, ry), 3, (5, 5, 70), -1)
        for _ in range(10):
            ex = np.random.randint(100, 160)
            ey = np.random.randint(110, 190)
            cv2.circle(img, (ex, ey), 4, (120, 220, 255), -1)

    elif condition == "severe_pdr":
        # Extensive hemorrhages (blot & flame hemorrhages) + cotton wool spots + neovascularization
        np.random.seed(303)
        for _ in range(25):
            rx = np.random.randint(70, 230)
            ry = np.random.randint(70, 230)
            cv2.ellipse(img, (rx, ry), (np.random.randint(4, 9), np.random.randint(3, 6)), np.random.randint(0, 180), 0, 360, (5, 10, 60), -1)
        for _ in range(12):
            cx = np.random.randint(90, 210)
            cy = np.random.randint(90, 210)
            cv2.circle(img, (cx, cy), 6, (180, 220, 230), -1)  # cotton wool spots

    os.makedirs(os.path.dirname(filename), exist_ok=True)
    cv2.imwrite(filename, img)
    return filename


def run_tests():
    print("=" * 65)
    print("TESTING TASK 10: REAL MODEL INTEGRATION & GRAD-CAM (top_conv)")
    print("=" * 65)

    # 1. Verify model loads
    model = load_model_once()
    assert model is not None, "Model failed to load from ml/dr_model.keras"
    assert not is_demo_mode(), "is_demo_mode() should be False when model is present"
    print("[1] Model successfully loaded into memory from ml/dr_model.keras.")
    print(f"    - Input shape: {model.input_shape}")
    print(f"    - Output classes: {model.output_shape[1]}")
    top_conv_layer = model.get_layer("top_conv")
    print(f"    - Target Grad-CAM Layer: {top_conv_layer.name} ({top_conv_layer.__class__.__name__})")

    # 2. Test with multiple retina images
    test_dir = os.path.join(os.path.dirname(__file__), "test_assets")
    test_cases = [
        ("Normal Retina (No DR)", os.path.join(test_dir, "retina_normal.png"), "normal"),
        ("Mild Retinopathy", os.path.join(test_dir, "retina_mild.png"), "mild"),
        ("Moderate Retinopathy", os.path.join(test_dir, "retina_moderate.png"), "moderate"),
        ("Severe / Proliferative Retinopathy", os.path.join(test_dir, "retina_severe.png"), "severe_pdr")
    ]

    results_table = []

    print("\n[2] Testing inference & Grad-CAM on retina test images:")
    for desc, img_path, cond in test_cases:
        create_synthetic_retina(img_path, cond)
        res = predict_dr(img_path)

        assert res["demo"] is False, f"Prediction for {desc} should NOT be in demo mode"
        assert res["grade"] in [0, 1, 2, 3, 4], f"Invalid grade {res['grade']}"
        assert res["label"] == LABELS[res["grade"]], f"Label mismatch"
        assert 0.0 <= res["confidence"] <= 1.0, f"Invalid confidence {res['confidence']}"
        assert len(res["probs"]) == 5, "Expected 5 class probabilities"
        assert abs(sum(res["probs"]) - 1.0) < 0.01, "Probabilities do not sum to 1.0"

        # Verify heatmap
        heatmap_path = os.path.join(os.path.dirname(__file__), "static", "heatmaps", res["heatmap_path"])
        assert os.path.exists(heatmap_path), f"Heatmap {heatmap_path} was not generated"
        h_img = cv2.imread(heatmap_path)
        assert h_img is not None and h_img.shape[:2] == (256, 256), "Heatmap image dimensions mismatch"

        results_table.append({
            "test_case": desc,
            "grade": res["grade"],
            "label": res["label"],
            "confidence": f"{res['confidence']*100:.2f}%",
            "probs": [round(p, 4) for p in res["probs"]],
            "demo": res["demo"],
            "heatmap": res["heatmap_path"]
        })

        print(f"  [PASS] {desc}:")
        print(f"      -> Predicted Grade: {res['grade']} ({res['label']})")
        print(f"      -> Confidence: {res['confidence']*100:.2f}%")
        print(f"      -> Class Probabilities: {[round(p, 3) for p in res['probs']]}")
        print(f"      -> Grad-CAM Heatmap saved: {res['heatmap_path']}")
        print(f"      -> Demo Mode: {res['demo']}")

    print("\n[3] Testing Fallback Behavior when dr_model.keras is missing:")
    # Test fallback by temporarily renaming model
    model_orig = os.path.join(os.path.dirname(__file__), "ml", "dr_model.keras")
    model_bak = os.path.join(os.path.dirname(__file__), "ml", "dr_model.keras.bak")

    import ml.predict as p_module
    try:
        os.rename(model_orig, model_bak)
        # Reset cached model
        p_module._MODEL = None
        p_module._MODEL_LOADED = False

        fallback_res = p_module.predict_dr(test_cases[0][1])
        assert fallback_res["demo"] is True, "Fallback should set demo=True when model is missing"
        print("  [PASS] Graceful fallback to DEMO MODE verified (demo=True) when model file is absent.")
    finally:
        # Restore model
        if os.path.exists(model_bak):
            os.rename(model_bak, model_orig)
        p_module._MODEL = None
        p_module._MODEL_LOADED = False
        p_module.load_model_once()
        print("  [PASS] Restored ml/dr_model.keras and reloaded model into memory.")

    print("\n" + "=" * 65)
    print("ALL TASK 10 CHECKS PASSED SUCCESSFULLY!")
    print("=" * 65)

if __name__ == "__main__":
    run_tests()
