# Evaluation: baseline-pretrained-npds-all

Models: `det-oim-yolov9t384-v1+ocr-fpo-cctxs-v2` · labels: `data\public\labels.csv` · filters: `{'source': 'npds', 'exclude_conditions': 'augmented', 'limit': 0}` · images: 2415 · run: 2026-12-20T17:45:02+00:00

| Metric | Value |
|---|---|
| Detection precision / recall (images=2415) | 0.861 / 0.782 |
| Detection AP@0.5 | 0.762 |
| OCR exact match on true crops (n=0) | 0.000 |
| OCR CER on true crops | 0.000 |
| End-to-end exact match, raw (n=0) | 0.000 |
| End-to-end exact match, with grammar | 0.000 |
| Accepted correct / **wrong** / rejected (τ=0.8) | 0 / **0** / 0 |
| Coverage / accuracy when accepted | 0.000 / 1.000 |
