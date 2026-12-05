"""
Batch evaluator for local retinal datasets or Kaggle APTOS sample folders.

Usage examples:
  python ml/evaluate_samples.py --dir path/to/kaggle_samples
  python ml/evaluate_samples.py --dir path/to/images --csv path/to/train.csv --limit 50
"""
import argparse
import csv
import glob
import os
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from ml.predict import predict_dr, warmup_model, LABELS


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


def evaluate_directory(image_dir, csv_path=None, limit=0, out_csv=None):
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
    warmup_model()

    rows = []
    matched_total = 0
    matched_correct = 0

    with tempfile.TemporaryDirectory() as tmpdir:
        for path in files:
            name = os.path.basename(path)
            stem = os.path.splitext(name)[0]
            try:
                res = predict_dr(path, output_dir=tmpdir)
            except Exception as e:
                print(f"[SKIP] {name}: {e}")
                continue

            m = res.get("metrics", {})
            gt = gt_map.get(stem)
            status_tag = ""
            if gt is not None:
                matched_total += 1
                is_ok = (res["grade"] == gt)
                if is_ok:
                    matched_correct += 1
                status_tag = f" | true=G{gt} ({'OK' if is_ok else 'MISS'})"

            print(
                f"{name:32s} -> G{res['grade']} {res['label']:16s} "
                f"conf={res['confidence']*100:5.1f}% "
                f"refRisk={m.get('referable_risk', 0)*100:5.1f}% "
                f"margin={m.get('decision_margin', 0)*100:5.1f}% "
                f"camSpread={m.get('attention_coverage', 0)*100:4.1f}% "
                f"qual={m.get('quality_score', 0):3d}/100"
                f"{status_tag}"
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
                "warning": res.get("warning") or "",
            })

    if matched_total > 0:
        acc = (matched_correct / matched_total) * 100.0
        print(f"\nLabeled Evaluation Summary: {matched_correct}/{matched_total} correct ({acc:.2f}% exact grade accuracy)")

    if out_csv and rows:
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Saved evaluation results to {out_csv}")

    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate retinal fundus folder and print screening parameters.")
    parser.add_argument("--dir", required=True, help="Directory containing PNG/JPG fundus images")
    parser.add_argument("--csv", default=None, help="Optional Kaggle CSV with id_code,diagnosis columns")
    parser.add_argument("--limit", type=int, default=0, help="Max images to evaluate (0 = all)")
    parser.add_argument("--out", default=None, help="Optional output CSV report path")
    args = parser.parse_args()
    raise SystemExit(evaluate_directory(args.dir, csv_path=args.csv, limit=args.limit, out_csv=args.out))
