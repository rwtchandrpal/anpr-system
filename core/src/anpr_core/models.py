"""Load the active models from ``MODEL_DIR/manifest.json`` (architecture §4.4).

The manifest is written by ``ml/scripts/get_models.py``. Every entry stores the pipeline's
``model_version`` (``<detector>+<recogniser>``) so results stay traceable.
"""

import json
from pathlib import Path
from typing import Any

from anpr_core.pipeline import Pipeline


class ModelError(RuntimeError):
    pass


def load_manifest(model_dir: str | Path) -> dict[str, Any]:
    path = Path(model_dir) / "manifest.json"
    if not path.is_file():
        raise ModelError(f"{path} not found; run: python ml/scripts/get_models.py")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    for part in ("detector", "recognizer"):
        if part not in manifest or "file" not in manifest[part]:
            raise ModelError(f"manifest.json has no {part}.file")
        if not (Path(model_dir) / manifest[part]["file"]).is_file():
            raise ModelError(f"Model file missing: {manifest[part]['file']}")
    return manifest


def load_pipeline(model_dir: str | Path, threads: int | None = None) -> Pipeline:
    """Load the detector and recogniser named in the manifest. ``threads``: ONNX Runtime
    intra-op threads per model (None: its default)."""
    manifest = load_manifest(model_dir)
    root = Path(model_dir)
    det, rec = manifest["detector"], manifest["recognizer"]

    if det.get("type") != "yolo_v9_end2end":
        raise ModelError(f"Unknown detector type: {det.get('type')}")
    from anpr_core.detect.yolo_onnx import YoloV9OnnxDetector

    detector = YoloV9OnnxDetector(
        root / det["file"],
        version=det["version"],
        input_size=int(det["input_size"]),
        score_threshold=float(det.get("score_threshold", 0.25)),
        threads=threads,
    )

    if rec.get("type") != "fast_plate_ocr":
        raise ModelError(f"Unknown recogniser type: {rec.get('type')}")
    from anpr_core.ocr.fast_plate import FastPlateOcrRecognizer

    options = {
        k: v for k, v in rec.items() if k not in ("file", "version", "name", "type", "sha256")
    }
    recognizer = FastPlateOcrRecognizer(
        root / rec["file"], version=rec["version"], threads=threads, **options
    )
    return Pipeline(detector, recognizer)
