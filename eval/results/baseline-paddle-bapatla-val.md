# Evaluation: baseline-paddle-bapatla-val

Models: `det-oim-yolov9t384-v1+ocr-paddle-PP-OCRv5_mobile_rec-3.8.0` · labels: `data\splits\public\val.csv` · filters: `{'source': 'zenodo_bapatla', 'exclude_conditions': '', 'limit': 0}` · images: 215 · run: 2026-12-20T18:08:41+00:00

| Metric | Value |
|---|---|
| Detection precision / recall (images=0) | 0.000 / 0.000 |
| Detection AP@0.5 | 0.000 |
| OCR exact match on true crops (n=0) | 0.000 |
| OCR CER on true crops | 0.000 |
| End-to-end exact match, raw (n=215) | 0.265 |
| End-to-end exact match, with grammar | 0.270 |
| Accepted correct / **wrong** / rejected (τ=0.8) | 56 / **9** / 150 |
| Coverage / accuracy when accepted | 0.302 / 0.862 |
| Latency detect mean / p95 (ms) | 33.7 / 51.1 |
| Latency ocr mean / p95 (ms) | 87.3 / 265.6 |
| Latency grammar mean / p95 (ms) | 0.1 / 0.1 |

| Slice | n | Exact match |
|---|---|---|
| cond=text_unverified | 3 | 0.000 |
| layout=unknown | 215 | 0.270 |
