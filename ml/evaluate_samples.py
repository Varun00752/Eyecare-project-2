"""
Batch evaluator & model comparison utility for retinal datasets / Kaggle APTOS samples.

Examples:
  # 1) Save baseline for current ml/dr_model.keras
  python ml/evaluate_samples.py --dir kaggle_samples --csv labels.csv --out baseline_v1.csv

  # 2) Evaluate a new candidate model and compare side-by-side against baseline_v1.csv
  python ml/evaluate_samples.py --dir kaggle_samples --csv labels.csv --model ml/new_model.keras --baseline baseline_v1.csv --out results_v2.csv
"""
import argparse
import csv
import glob
import os
import sys
import tempfile
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from ml.predict import predict_dr, warmup_model


def _load_csv_labels(csv_path):
    labels = {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            code = (row.get("id_code") or row.get("image") or row.get("filename") or "").strip()
            diag = row.get("diagnosis") or row.get("label") or row.get("grade")
            if code and diag is not None and str(diag).strip() != "":
                labels[os.path.splitext(code)[0]] = int(diag)
    return labels


def _compute_qwk(y_true, y_pred, n_classes=5):
    """Pure-NumPy Quadratic Weighted Kappa (standard APTOS 2019 competition metric)."""
    if len(y_true) == 0:
        return 0.0
    O = np.zeros((n_classes, n_classes), dtype=np.float64)
    for t, p in zip(y_true, y_pred):
        O[int(t), int(p)] += 1.0
    hist_true = O.sum(axis=1)
    hist_pred = O.sum(axis=0)
    E = np.outer(hist_true, hist_pred) / float(len(y_true))
    W = np.zeros((n_classes, n_classes), dtype=np.float64)
    for i in range(n_classes):
        for j in range(n_classes):
            W[i, j] = ((i - j) ** 2) / float((n_classes - 1) ** 2)
    denom = float(np.sum(W * E))
    if denom == 0.0:
        return 0.0
    return 1.0 - float(np.sum(W * O)) / denom


def _summarize_metrics(y_true, y_pred, latencies):
    n = len(y_true)
    exact = sum(1 for t, p in zip(y_true, y_pred) if t == p)
    within1 = sum(1 for t, p in zip(y_true, y_pred) if abs(t - p) <= 1)
    mae = sum(abs(t - p) for t, p in zip(y_true, y_pred)) / float(n)
    qwk = _compute_qwk(y_true, y_pred)

    # Referable DR binary screening (>= Grade 2)
    tp = sum(1 for t, p in zip(y_true, y_pred) if t >= 2 and p >= 2)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t >= 2 and p < 2)
    tn = sum(1 for t, p in zip(y_true, y_pred) if t < 2 and p < 2)
    fp = sum(1 for t, p in zip(y_true, y_pred) if t < 2 and p >= 2)
    ref_acc = (tp + tn) / float(n)
    ref_sens = tp / float(tp + fn) if (tp + fn) else 0.0
    ref_spec = tn / float(tn + fp) if (tn + fp) else 0.0

    return {
        "n": n,
        "exact_correct": exact,
        "exact_acc": (exact / float(n)) * 100.0,
        "within1_acc": (within1 / float(n)) * 100.0,
        "mae": mae,
        "qwk": qwk,
        "ref_acc": ref_acc * 100.0,
        "ref_sens": ref_sens * 100.0,
        "ref_spec": ref_spec * 100.0,
        "avg_ms": float(np.mean(latencies)) if latencies else 0.0,
    }


def evaluate_directory(image_dir, csv_path=None, model_path=None, baseline_csv=None, limit=0, out_csv=None):
    patterns = ("*.png", "*.jpg", "*.jpeg")
    files = []
    for pat in patterns:
        files.extend(glob.glob(os.path.join(image_dir, pat)))
    files = sorted(files)
    if limit > 0:
        files = files[:limit]

    if not files:
        print(f"No PNG/JPG retinal images found in: {image_dir}")
        return 1

    gt_map = _load_csv_labels(csv_path) if csv_path else {}
    warmup_model(model_path=model_path)

    rows = []
    y_true = []
    y_pred = []
    latencies = []

    with tempfile.TemporaryDirectory() as tmpdir:
        for path in files:
            name = os.path.basename(path)
            stem = os.path.splitext(name)[0]
            try:
                res = predict_dr(path, output_dir=tmpdir, model_path=model_path)
            except Exception as e:
                print(f"[SKIP] {name}: {e}")
                continue

            m = res.get("metrics", {})
            gt = gt_map.get(stem)
            status_tag = ""
            if gt is not None:
                y_true.append(gt)
                y_pred.append(res["grade"])
                is_ok = (res["grade"] == gt)
                status_tag = f" | true=G{gt} ({'OK' if is_ok else 'MISS'})"
            if "inference_ms" in m:
                latencies.append(m["inference_ms"])

            print(
                f"{name:28s} -> G{res['grade']} {res['label']:16s} "
                f"conf={res['confidence']*100:5.1f}% "
                f"refRisk={m.get('referable_risk', 0)*100:5.1f}% "
                f"margin={m.get('decision_margin', 0)*100:5.1f}% "
                f"camSpread={m.get('attention_coverage', 0)*100:4.1f}% "
                f"qual={m.get('quality_score', 0):3d}/100"
                f"{status_tag}",
                flush=True,
            )
            rows.append({
                "filename": name,
                "predicted_grade": res["grade"],
                "predicted_label": res["label"],
                "true_grade": gt if gt is not None else "",
                "confidence": res["confidence"],
                "referable_risk": m.get("referable_risk", ""),
                "referable_status": m.get("referable_status", ""),
                "decision_margin": m.get("decision_margin", ""),
                "certainty_band": m.get("certainty_band", ""),
                "attention_coverage": m.get("attention_coverage", ""),
                "attention_pattern": m.get("attention_pattern", ""),
                "quality_score": m.get("quality_score", ""),
                "quality_label": m.get("quality_label", ""),
                "inference_ms": m.get("inference_ms", ""),
                "warning": res.get("warning") or "",
            })

    summary = None
    if y_true:
        summary = _summarize_metrics(y_true, y_pred, latencies)
        print("\n=== Benchmark Summary ===")
        print(f"Samples evaluated     : {summary['n']}")
        print(f"Exact Grade Accuracy  : {summary['exact_correct']}/{summary['n']} ({summary['exact_acc']:.2f}%)")
        print(f"Within-1 Grade Acc    : {summary['within1_acc']:.2f}%")
        print(f"Quadratic Weighted Kappa (QWK): {summary['qwk']:.4f}")
        print(f"Mean Absolute Error   : {summary['mae']:.4f}")
        print(f"Referable DR (>=G2)   : Acc={summary['ref_acc']:.1f}% | Sensitivity={summary['ref_sens']:.1f}% | Specificity={summary['ref_spec']:.1f}%")
        if latencies:
            print(f"Avg Scan Latency      : {summary['avg_ms']/1000.0:.2f}s")

    if baseline_csv and os.path.exists(baseline_csv) and y_true:
        base_true, base_pred, base_lat = [], [], []
        by_file = {r["filename"]: r for r in rows}
        with open(baseline_csv, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                tg = row.get("true_grade", "")
                pg = row.get("predicted_grade", "")
                if tg != "" and pg != "" and row.get("filename") in by_file:
                    base_true.append(int(tg))
                    base_pred.append(int(pg))
                    if row.get("inference_ms"):
                        base_lat.append(float(row["inference_ms"]))
        if base_true:
            base = _summarize_metrics(base_true, base_pred, base_lat)
            print("\n=== Side-by-Side Comparison (Baseline vs New Model) ===")
            print(f"Metric                 | Baseline      | New Model     | Delta")
            print(f"-----------------------+---------------+---------------+----------")
            print(f"Exact Grade Accuracy   | {base['exact_acc']:6.2f}%       | {summary['exact_acc']:6.2f}%       | {summary['exact_acc']-base['exact_acc']:+6.2f}%")
            print(f"Within-1 Grade Acc     | {base['within1_acc']:6.2f}%       | {summary['within1_acc']:6.2f}%       | {summary['within1_acc']-base['within1_acc']:+6.2f}%")
            print(f"QWK Score              | {base['qwk']:7.4f}       | {summary['qwk']:7.4f}       | {summary['qwk']-base['qwk']:+7.4f}")
            print(f"Mean Abs Error (MAE)   | {base['mae']:7.4f}       | {summary['mae']:7.4f}       | {summary['mae']-base['mae']:+7.4f}")
            print(f"Referable DR Acc (>=2) | {base['ref_acc']:6.2f}%       | {summary['ref_acc']:6.2f}%       | {summary['ref_acc']-base['ref_acc']:+6.2f}%")
            print(f"Referable Sensitivity  | {base['ref_sens']:6.2f}%       | {summary['ref_sens']:6.2f}%       | {summary['ref_sens']-base['ref_sens']:+6.2f}%")

    if out_csv and rows:
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Saved evaluation results to {out_csv}")

    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate retinal fundus folder and compare DR models.")
    parser.add_argument("--dir", required=True, help="Directory containing PNG/JPG fundus images")
    parser.add_argument("--csv", default=None, help="Optional Kaggle CSV with id_code,diagnosis columns")
    parser.add_argument("--model", default=None, help="Optional path to .keras/.h5 model (defaults to ml/dr_model.keras)")
    parser.add_argument("--baseline", default=None, help="Optional baseline CSV saved from a previous model run for comparison")
    parser.add_argument("--limit", type=int, default=0, help="Max images to evaluate (0 = all)")
    parser.add_argument("--out", default=None, help="Optional output CSV report path")
    args = parser.parse_args()
    raise SystemExit(
        evaluate_directory(
            args.dir,
            csv_path=args.csv,
            model_path=args.model,
            baseline_csv=args.baseline,
            limit=args.limit,
            out_csv=args.out,
        )
    )
