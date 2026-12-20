# Evaluation: baseline-pretrained-bapatla-val

Models: `det-oim-yolov9t384-v1+ocr-fpo-cctxs-v2` · labels: `data\splits\public\val.csv` · filters: `{'source': 'zenodo_bapatla', 'exclude_conditions': '', 'limit': 0}` · images: 215 · run: 2026-12-20T17:40:20+00:00

| Metric | Value |
|---|---|
| Detection precision / recall (images=0) | 0.000 / 0.000 |
| Detection AP@0.5 | 0.000 |
| OCR exact match on true crops (n=0) | 0.000 |
| OCR CER on true crops | 0.000 |
| End-to-end exact match, raw (n=215) | 0.316 |
| End-to-end exact match, with grammar | 0.367 |
| Accepted correct / **wrong** / rejected (τ=0.8) | 51 / **15** / 149 |
| Coverage / accuracy when accepted | 0.307 / 0.773 |
| Latency detect mean / p95 (ms) | 40.4 / 60.2 |
| Latency ocr mean / p95 (ms) | 6.9 / 15.6 |
| Latency grammar mean / p95 (ms) | 0.2 / 0.2 |

| Slice | n | Exact match |
|---|---|---|
| cond=text_unverified | 3 | 0.667 |
| layout=unknown | 215 | 0.367 |
