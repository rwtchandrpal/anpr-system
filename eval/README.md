# eval/

Evaluation scripts and results tables (PRD §6.4): baseline vs fine-tuned, per-frame vs
per-vehicle, grammar and voting gains, latency.

The scripts import `anpr_core` directly, so the reported numbers come from the same code the
app runs (architecture D3). Label format: see `labels.py` and `data/README.md`.

## Convert public datasets (ACC-02)

```powershell
python eval/convert_public.py --public-dir data/public --out data/public/labels.csv
```

Writes one labels file for the datasets in the "In use" table of `data/README.md`, with
`source` set to the dataset name. See the script's docstring for what is kept and tagged.

## Split the data (ACC-03)

```powershell
python eval/split.py --labels data/labelled/labels.csv --out data/splits --test-days 2027-01-20,2027-01-21
python eval/split.py --lock data/splits/test.csv --image-root data/labelled --locked-dir data/test_locked
python eval/split.py --verify data/test_locked
```

- The test set is our own **gate** images from separate days. No plate is in two splits
  (images linked by a shared plate stay together; train/val images showing a test plate are
  dropped). Images with the same `group` value also stay together.
- Without `--test-days` it writes only `train.csv` and `val.csv`. Use this for public data:
  `python eval/split.py --labels data/public/labels.csv --out data/splits/public`.
- `--lock` writes `MANIFEST.json` with SHA-256 hashes of the labels and every image. A locked
  set is never replaced, and is **never used for training or tuning**.

## Run an evaluation (ACC-04)

```powershell
python eval/run.py --labels data/test_locked/labels.csv --models models --name baseline-pretrained
```

Options: `--image-root` (when the labels file is not next to the images, e.g. a split file),
`--source <name>` (one dataset), `--exclude-conditions augmented` (`;`-separated tags to
skip), `--limit N` (smoke runs). Images whose plates have text but no box are left out of the
detection numbers.

Writes `eval/results/<name>.json` and `<name>.md`: detection P/R/AP@0.5, OCR exact match
and CER on ground-truth crops, end-to-end exact match (raw and with grammar), the three-way
outcome at the threshold (accepted-correct / **accepted-wrong** / rejected), per-stage
latency, and per-slice exact match (layout, conditions). Result files hold numbers only, no
images, so they can be committed.

## Public-data baselines (ACC-05)

Other OCR engines need their own packages, kept out of the app's environment in a separate
venv (Tesseract also needs its program: `winget install UB-Mannheim.TesseractOCR`). EasyOCR
and PaddleOCR download their model weights on first use. Everything runs locally.

```powershell
py -3.12 -m venv .venv-baselines
.venv-baselines\Scripts\python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.venv-baselines\Scripts\python -m pip install -e "./core[onnx]" easyocr pytesseract paddlepaddle paddleocr
.venv-baselines\Scripts\python eval/run.py --labels data/splits/public/val.csv --image-root data/public --source zenodo_bapatla --recognizer paddle --name baseline-paddle-bapatla-val
```

`--recognizer` is `easyocr`, `paddle` or `tesseract` (adapters in `ocr_baselines.py`).

```powershell
python eval/run.py --labels data/splits/public/val.csv --image-root data/public --source zenodo_bapatla --name baseline-pretrained-bapatla-val
python eval/run.py --labels data/splits/public/val.csv --image-root data/public --source npds --exclude-conditions augmented --name baseline-pretrained-npds-val
```

Results and findings: [results/README.md](results/README.md).
