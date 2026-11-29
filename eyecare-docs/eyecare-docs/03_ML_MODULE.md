# ML Module Spec (`ml/predict.py`)

## Labels
`["No DR", "Mild", "Moderate", "Severe", "Proliferative DR"]`

## Model
- File: `ml/dr_model.keras` (EfficientNet-B0, input 256x256x3, softmax over 5 classes).
- Trained with `train_dr.py` on APTOS 2019 (student runs this on Kaggle/Colab and copies the model file in).
- **If `dr_model.keras` is missing**, `predict.py` must fall back to a DEMO MODE that returns a random but plausible result and shows a visible banner "DEMO MODE - model not loaded". This lets the whole app be built and tested before training finishes.

## Functions to implement
```python
load_model_once()                 # lazy-load, cache globally
preprocess(path) -> np.ndarray    # crop black borders, resize 256, CLAHE on L channel of LAB, float32 0-255
predict_dr(path) -> dict
    # {"grade": int, "label": str, "confidence": float,
    #  "probs": list[float], "heatmap_path": str, "demo": bool}
grad_cam(model, img, last_conv="top_conv") -> (heatmap, class_index)
overlay_heatmap(img, cam) -> np.ndarray
predict_infection(path) -> dict   # optional bonus
```
Use the same preprocessing and Grad-CAM code as `train_dr.py`.

## Input validation
- Reject non-image or unreadable files with a friendly error.
- Reject images smaller than 100x100.
- Warn (do not block) if the image does not look like a fundus photo (very low red channel mean).

## Recommendation text per grade
| Grade | Advice shown to patient |
|---|---|
| 0 | No signs detected. Repeat screening every 12 months. |
| 1 | Mild changes. Control blood sugar, re-screen in 6-12 months. |
| 2 | Moderate. Consult an ophthalmologist within 1-3 months. |
| 3 | Severe. Consult an ophthalmologist urgently. |
| 4 | Proliferative. Seek immediate specialist care. |

## Infection screening (OPTIONAL bonus, build last)
- Binary classifier: normal vs conjunctivitis ("eye flu") from an external eye photo.
- Use a small MobileNetV2 transfer-learning model trained on a public Kaggle eye-disease dataset.
- If no model file exists, hide this feature from the UI instead of faking results.
- Always show: "Limited accuracy. Consult a doctor."

## Metrics to report (student fills in after training)
Accuracy, quadratic weighted kappa, confusion matrix, per-class recall.
