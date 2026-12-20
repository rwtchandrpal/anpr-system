# ml/

Training and evaluation work for the detector and OCR models.

- `configs/`: training configs (detector, OCR), versioned.
- `notebooks/`: Kaggle/Colab notebooks for fine-tuning.
- `scripts/`: dataset conversion, splitting and export (ONNX/OpenVINO) scripts.

Model weights are not committed; record where each version is stored and its `model_version` tag.

## Pretrained models (Phase 1 MVP)

Download them with `python ml/scripts/get_models.py` (the models need `pip install -e "./core[onnx]"` to run).
The script checks pinned SHA-256 hashes and writes `models/manifest.json`, which
`anpr_core.models.load_pipeline` reads.

| Role | Model | `version` tag | Source | Code licence | Weights / data licence |
|---|---|---|---|---|---|
| Detector | `yolo-v9-t-384-license-plate-end2end` (YOLOv9-t, 384 px, NMS in graph) | `det-oim-yolov9t384-v1` | [open-image-models](https://github.com/ankandrew/open-image-models) release `assets` | MIT | **Not stated**: ask the author before the public release (PIL-14) |
| OCR | `cct-xs-v2-global-model` (CCT-XS, 10 slots, 64x128 RGB) | `ocr-fpo-cctxs-v2` | [fast-plate-ocr](https://github.com/ankandrew/fast-plate-ocr), files in `ankandrew/cnn-ocr-lp` release `arg-plates` | MIT | **Not stated**: same as above |

Why these:

- Both ship ONNX files that run on CPU with ONNX Runtime, so no PyTorch is needed in the app.
- MIT code is compatible with our AGPL-3.0-or-later licence.
- The OCR model is the **v2** global model because it has 10 character slots. The v1 model has
  9, which cannot hold a normal Indian plate such as `MH12AB1234`.

Known limits (to fix in Phase 2 by fine-tuning):

- India is not in the OCR model's region list, so Indian plates may not be in its training data.
  Expect more `LOW_CONFIDENCE` and `INVALID_FORMAT` Checks, never wrong Allows.
- The OCR reads two-row plates as a single image; accuracy on them is unknown.
- OCR confidence is the weakest character slot (including padding slots), which is conservative.

## OCR baselines (ACC-05, evaluation only)

Used only in `eval/` to compare against; not part of the app and not shipped. Results:
`eval/results/README.md`.

| Engine | Version | Code licence | Weights licence |
|---|---|---|---|
| [EasyOCR](https://github.com/JaidedAI/EasyOCR), English model | 1.7.2 | Apache-2.0 | Apache-2.0 (downloaded by the package) |
| [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) `PP-OCRv5_mobile_rec` | paddleocr 3.8.0, paddlepaddle 3.3.1 | Apache-2.0 | Apache-2.0 |
| [Tesseract](https://github.com/tesseract-ocr/tesseract) (UB Mannheim Windows build), `eng` | 5.4.0.20240606 | Apache-2.0 | Apache-2.0 |

All are compatible with AGPL-3.0-or-later. PaddleOCR rec is the second OCR candidate for
fine-tuning (ACC-07).

Checked so far: the pipeline reads synthetic plates drawn by `core/tests/synthetic.py`;
the real-photo sanity check is MVP-08.
