# Evaluation: baseline-easyocr-bapatla-val

Models: `det-oim-yolov9t384-v1+ocr-easyocr-1.7.2-en` · labels: `data\splits\public\val.csv` · filters: `{'source': 'zenodo_bapatla', 'exclude_conditions': '', 'limit': 0}` · images: 215 · run: 2026-12-20T18:07:44+00:00

| Metric | Value |
|---|---|
| Detection precision / recall (images=0) | 0.000 / 0.000 |
| Detection AP@0.5 | 0.000 |
| OCR exact match on true crops (n=0) | 0.000 |
| OCR CER on true crops | 0.000 |
| End-to-end exact match, raw (n=215) | 0.037 |
| End-to-end exact match, with grammar | 0.070 |
| Accepted correct / **wrong** / rejected (τ=0.8) | 8 / **5** / 202 |
| Coverage / accuracy when accepted | 0.060 / 0.615 |
| Latency detect mean / p95 (ms) | 33.1 / 52.0 |
| Latency ocr mean / p95 (ms) | 2059.5 / 4993.5 |
| Latency grammar mean / p95 (ms) | 0.1 / 0.2 |

| Slice | n | Exact match |
|---|---|---|
| cond=text_unverified | 3 | 0.000 |
| layout=unknown | 215 | 0.070 |
