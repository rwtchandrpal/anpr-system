import os
from pathlib import Path

import numpy as np
import pytest
from synthetic import PLATE_BOX, plate_scene

from anpr_core.detect import yolo_onnx
from anpr_core.ocr import fast_plate

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_"


def test_letterbox_keeps_aspect_and_pads():
    image = np.zeros((480, 640, 3), np.uint8)
    boxed, ratio, (dw, dh) = yolo_onnx.letterbox(image, 384)
    assert boxed.shape == (384, 384, 3)
    assert ratio == pytest.approx(0.6)
    assert (dw, dh) == (0, 48)


def test_detector_preprocess_is_rgb_nchw_float():
    image = np.zeros((10, 10, 3), np.uint8)
    image[:, :, 2] = 255  # red in BGR
    tensor, _, _ = yolo_onnx.preprocess(image, 32)
    assert tensor.shape == (1, 3, 32, 32) and tensor.dtype == np.float32
    assert tensor[0, 0, 16, 16] == 1.0 and tensor[0, 2, 16, 16] == 0.0  # channel 0 is R


def test_detector_postprocess_maps_back_and_filters():
    output = np.array(
        [
            [0, 50, 100, 150, 120, 0, 0.9],  # kept
            [0, 10, 10, 20, 20, 0, 0.1],  # below threshold
            [0, 60, 60, 60, 80, 0, 0.8],  # zero width
            [0, 0, 0, 10, 10, 0, np.nan],  # NaN score
        ],
        np.float32,
    )
    boxes = yolo_onnx.postprocess(output, 0.5, (0.0, 48.0), (480, 640), 0.25)
    assert len(boxes) == 1
    assert boxes[0].xyxy == (100, 104, 300, 144)
    assert boxes[0].score == pytest.approx(0.9)


def test_ocr_preprocess_shape_and_dtype():
    batch = fast_plate.preprocess([np.zeros((30, 90, 3), np.uint8)] * 2, 64, 128)
    assert batch.shape == (2, 64, 128, 3) and batch.dtype == np.uint8
    gray = fast_plate.preprocess([np.zeros((30, 90, 3), np.uint8)], 64, 128, "grayscale")
    assert gray.shape == (1, 64, 128, 1)


def _probs(text: str, slots: int = 10, p: float = 0.9) -> np.ndarray:
    probs = np.full((slots, len(ALPHABET)), (1 - p) / (len(ALPHABET) - 1), np.float32)
    for i, ch in enumerate(text.ljust(slots, "_")):
        probs[i, ALPHABET.index(ch)] = p
    return probs


def test_ocr_decode_strips_padding_and_uses_weakest_slot():
    probs = _probs("MH12AB123")
    probs[3] = probs[3] * 0  # make slot 3 doubtful
    probs[3, ALPHABET.index("2")] = 0.4
    probs[3, ALPHABET.index("Z")] = 0.35
    (read,) = fast_plate.decode(probs[None], ALPHABET, "_", 10)
    assert read.text == "MH12AB123"
    assert len(read.char_confidences) == 9
    assert read.confidence == pytest.approx(0.4)


def test_ocr_decode_flat_output_and_batch():
    flat = np.stack([_probs("KA01MJ2022").ravel(), _probs("").ravel()])
    reads = fast_plate.decode(flat, ALPHABET, "_", 10)
    assert [r.text for r in reads] == ["KA01MJ2022", ""]


# --- Real pretrained models (skipped when onnxruntime or the weights are missing) ----------

MODEL_DIR = Path(os.environ.get("MODEL_DIR", Path(__file__).resolve().parents[2] / "models"))


@pytest.fixture(scope="module")
def pipeline():
    pytest.importorskip("onnxruntime")
    if not (MODEL_DIR / "manifest.json").is_file():
        pytest.skip("models not downloaded (python ml/scripts/get_models.py)")
    from anpr_core.models import load_pipeline

    return load_pipeline(MODEL_DIR)


@pytest.mark.parametrize("text", ["MH12AB1234", "KA01MJ2022", "22BH1234AA"])
def test_detector_finds_synthetic_plate(pipeline, text):
    boxes = pipeline.detector.detect(plate_scene(text))
    assert boxes, "no plate found"
    x1, y1, x2, y2 = boxes[0].xyxy
    px1, py1, px2, py2 = PLATE_BOX
    assert abs(x1 - px1) < 15 and abs(y1 - py1) < 15 and abs(x2 - px2) < 15 and abs(y2 - py2) < 15


@pytest.mark.parametrize("text", ["MH12AB1234", "22BH1234AA"])
def test_read_plate_on_synthetic_scene(pipeline, text):
    read = pipeline.read_plate(plate_scene(text))
    assert read is not None
    assert read.normalized == text and read.format_valid
    assert read.model_version == "det-oim-yolov9t384-v1+ocr-fpo-cctxs-v2"


def test_recogniser_returns_one_read_per_crop(pipeline):
    x1, y1, x2, y2 = PLATE_BOX
    crop = plate_scene("MH12AB1234")[y1:y2, x1:x2]
    reads = pipeline.recognizer.recognize([crop, crop])
    assert len(reads) == 2
    assert all(0 <= r.confidence <= 1 for r in reads)


def test_no_plate_in_blank_image(pipeline):
    assert pipeline.read_plate(np.full((480, 640, 3), 90, np.uint8)) is None


def test_missing_manifest_raises(tmp_path):
    from anpr_core.models import ModelError, load_pipeline

    with pytest.raises(ModelError, match="get_models"):
        load_pipeline(tmp_path)
