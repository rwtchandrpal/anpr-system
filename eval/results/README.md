# Results

Each run writes `<name>.json` (all numbers) and `<name>.md` (table). Numbers only, no images.

## ACC-05: zero-shot baselines (pretrained models), 2026-12-20

Models: `det-oim-yolov9t384-v1+ocr-fpo-cctxs-v2` (see `ml/README.md`). Threshold τ = 0.80.

**Split used.** The public data split into train/val, by plate and by group, with no test set
(public data never goes into `test_locked/`):

```powershell
python eval/split.py --labels data/public/labels.csv --out data/splits/public   # seed 7, val 0.15
```

This gave 17,687 train and 3,073 val images. SHA-256 prefixes: `labels.csv` `be76704c0d58a514`,
`val.csv` `08184c0c625a4214`, `train.csv` `f866f4b4d67640c8`. **Fine-tuning (ACC-06/07) must
train on `train.csv` only and compare against the val numbers below.** If you re-split, re-run
the baselines.

Each public set measures only one thing: Bapatla has plate text but no boxes, so it gives
end-to-end text accuracy. NPDS has boxes but no text, so it gives detection only.
NPDS is run with `--exclude-conditions augmented`, which leaves out the flipped and rotated copies.

| Run | Images | Result |
|---|---|---|
| [Bapatla, val](baseline-pretrained-bapatla-val.md) | 215 | End-to-end exact match **0.316** raw, **0.367** with grammar |
| [Bapatla, all](baseline-pretrained-bapatla-all.md) | 1,451 | 0.289 raw, 0.331 with grammar |
| [NPDS, val, no augmented](baseline-pretrained-npds-val.md) | 362 | Detection P **0.877** / R **0.807** / AP@0.5 **0.785** |
| [NPDS, all, no augmented](baseline-pretrained-npds-all.md) | 2,415 | P 0.861 / R 0.782 / AP@0.5 0.762 |

The "all" runs include images that fine-tuning will train on. They are fair only for the
zero-shot model and are shown to give a larger sample.

Three-way outcome at τ = 0.80 (accepted means format-valid and confidence ≥ τ):

| Run | Accepted correct | **Accepted wrong** | Rejected | Accuracy when accepted |
|---|---|---|---|---|
| Bapatla, val | 51 | **15** | 149 | 0.773 |
| Bapatla, all | 305 | **88** | 1,058 | 0.776 |

Latency on a team laptop (CPU, ONNX Runtime), Bapatla val: detect 40 ms mean / 60 ms p95,
OCR 7 / 16 ms, grammar < 1 ms.

### What the baseline shows

- **The detector is usable as-is** on Indian photos (recall ≈ 0.8). Some NPDS "false
  positives" are probably unlabelled second plates (see `data/README.md`).
- **The OCR is the weak stage.** About 1 in 3 plates are read exactly.
- **Confident wrong reads are common: about 22% of accepted reads.** In 9 of the 15
  val cases the OCR **dropped the last character** of a 10-character plate (e.g. `AP39TP0211`
  → `AP39TP021`) with confidence up to 0.99. In 2 more it dropped other characters. The
  grammar accepts the shorter text because old-style plates with 1 to 3 digits are valid. Wider crops did not reliably fix it, so this
  is the model, not our crop code. India is not in the model's training regions.
- This is not yet a wrong Allow: Allow also needs an exact match with an active registered
  vehicle. But it means **τ = 0.80 is not safe for this OCR**. Fine-tuning (ACC-07) and
  threshold calibration (ACC-11) must fix this. Recheck the accepted-wrong count after both.
- Grammar v2 adds about +5 points of exact match (0.316 → 0.367).

### Not done yet

- The other OCR baselines from the plan (PaddleOCR rec, EasyOCR, Tesseract) need extra
  packages and recogniser adapters.
- OCR on ground-truth crops (which isolates the recogniser) needs a set with both boxes and
  text. Neither public set has both; our own labelled gate photos (ACC-01) will.
- Two-row plates are not tagged in the public labels (`layout=unknown`), so there is no
  two-row slice yet.
