import os
import sys
import numpy as np
import cv2
from ml.predict import predict_dr, LABELS, GRADE_ADVICE

def test_task5():
    print("Verifying Task 5: ML module in DEMO MODE...")
    
    # 1. Create a synthetic retinal fundus test image (250x250)
    test_dir = os.path.join(os.path.dirname(__file__), "test_assets")
    os.makedirs(test_dir, exist_ok=True)
    test_img_path = os.path.join(test_dir, "sample_fundus.png")
    
    # Create an image with typical fundus orange/reddish tone and circle mask
    img = np.zeros((250, 250, 3), dtype=np.uint8)
    cv2.circle(img, (125, 125), 110, (20, 80, 200), -1)  # BGR orange-red
    cv2.circle(img, (150, 120), 18, (80, 160, 240), -1)  # optic disc highlight
    cv2.imwrite(test_img_path, img)

    # 2. Call predict_dr
    result = predict_dr(test_img_path)

    # 3. Verify returned dict structure
    assert isinstance(result, dict), "Result is not a dict"
    assert "grade" in result and result["grade"] in [0, 1, 2, 3, 4], f"Invalid grade: {result.get('grade')}"
    assert result["label"] == LABELS[result["grade"]], "Label mismatch"
    assert 0.0 <= result["confidence"] <= 1.0, f"Invalid confidence: {result['confidence']}"
    assert len(result["probs"]) == 5, "Probs length is not 5"
    assert abs(sum(result["probs"]) - 1.0) < 0.05, f"Probs do not sum to 1: {sum(result['probs'])}"
    assert result["demo"] is True, "Demo flag should be True when model is absent"
    assert result["advice"] == GRADE_ADVICE[result["grade"]], "Advice mismatch"
    
    # Verify heatmap exists on disk
    heatmap_full_path = os.path.join(os.path.dirname(__file__), "static", "heatmaps", result["heatmap_path"])
    assert os.path.exists(heatmap_full_path), f"Heatmap file was not generated at {heatmap_full_path}"
    heatmap_img = cv2.imread(heatmap_full_path)
    assert heatmap_img is not None, "Heatmap file could not be read"
    assert heatmap_img.shape[:2] == (256, 256), f"Heatmap dimensions expected 256x256, got {heatmap_img.shape}"

    # 4. Test input validation: image too small
    small_path = os.path.join(test_dir, "small.png")
    cv2.imwrite(small_path, np.zeros((80, 80, 3), dtype=np.uint8))
    try:
        predict_dr(small_path)
        assert False, "Failed to reject image smaller than 100x100"
    except ValueError as e:
        assert "small" in str(e).lower()

    print(f"SUCCESS: Task 5 verification passed! predict_dr() returned: Grade {result['grade']} ({result['label']}), confidence {result['confidence']}, demo={result['demo']}, heatmap created.")

if __name__ == "__main__":
    test_task5()
