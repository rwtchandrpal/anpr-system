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
- `--lock` writes `MANIFEST.json` with SHA-256 hashes of the labels and every image. A locked
  set is never replaced, and is **never used for training or tuning**.

## Run an evaluation (ACC-04)

```powershell
python eval/run.py --labels data/test_locked/labels.csv --models models --name baseline-pretrained
```

Writes `eval/results/<name>.json` and `<name>.md`: detection P/R/AP@0.5, OCR exact match
and CER on ground-truth crops, end-to-end exact match (raw and with grammar), the three-way
outcome at the threshold (accepted-correct / **accepted-wrong** / rejected), per-stage
latency, and per-slice exact match (layout, conditions). Result files hold numbers only, no
images, so they can be committed.
