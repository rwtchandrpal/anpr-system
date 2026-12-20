# Evaluation: baseline-pretrained-bapatla-all

Models: `det-oim-yolov9t384-v1+ocr-fpo-cctxs-v2` · labels: `data\public\labels.csv` · filters: `{'source': 'zenodo_bapatla', 'exclude_conditions': '', 'limit': 0}` · images: 1451 · run: 2026-12-20T17:43:52+00:00

| Metric | Value |
|---|---|
| Detection precision / recall (images=0) | 0.000 / 0.000 |
| Detection AP@0.5 | 0.000 |
| OCR exact match on true crops (n=0) | 0.000 |
| OCR CER on true crops | 0.000 |
| End-to-end exact match, raw (n=1451) | 0.289 |
| End-to-end exact match, with grammar | 0.331 |
| Accepted correct / **wrong** / rejected (τ=0.8) | 305 / **88** / 1058 |
| Coverage / accuracy when accepted | 0.271 / 0.776 |
| Latency detect mean / p95 (ms) | 32.1 / 64.9 |
| Latency ocr mean / p95 (ms) | 5.2 / 9.8 |
| Latency grammar mean / p95 (ms) | 0.1 / 0.1 |

| Slice | n | Exact match |
|---|---|---|
| cond=text_unverified | 15 | 0.133 |
| layout=unknown | 1451 | 0.331 |
