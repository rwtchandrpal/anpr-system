# Evaluation: baseline-tesseract-bapatla-val

Models: `det-oim-yolov9t384-v1+ocr-tesseract-5.4.0.20240606` · labels: `data\splits\public\val.csv` · filters: `{'source': 'zenodo_bapatla', 'exclude_conditions': '', 'limit': 0}` · images: 215 · run: 2026-12-20T18:00:31+00:00

| Metric | Value |
|---|---|
| Detection precision / recall (images=0) | 0.000 / 0.000 |
| Detection AP@0.5 | 0.000 |
| OCR exact match on true crops (n=0) | 0.000 |
| OCR CER on true crops | 0.000 |
| End-to-end exact match, raw (n=215) | 0.037 |
| End-to-end exact match, with grammar | 0.051 |
| Accepted correct / **wrong** / rejected (τ=0.8) | 0 / **0** / 215 |
| Coverage / accuracy when accepted | 0.000 / 1.000 |
| Latency detect mean / p95 (ms) | 25.6 / 36.0 |
| Latency ocr mean / p95 (ms) | 232.1 / 385.1 |
| Latency grammar mean / p95 (ms) | 0.1 / 0.1 |

| Slice | n | Exact match |
|---|---|---|
| cond=text_unverified | 3 | 0.000 |
| layout=unknown | 215 | 0.051 |
