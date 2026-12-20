"""Pipeline visuals for the presentation, from a synthetic demo photo (no real plate).

Runs the real anpr_core pipeline (pretrained models in models/) on the synthetic scene drawn by
core/tests/synthetic.py and saves each stage as a PNG in docs/presentation/assets/.
Run from the repo root with the project venv:  python docs/presentation/build/make_visuals.py
"""

import importlib.util
import json
from pathlib import Path

import cv2
import numpy as np

from anpr_core.models import load_pipeline
from anpr_core.ocr.fast_plate import preprocess

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs" / "presentation" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("synthetic", ROOT / "core/tests/synthetic.py")
synthetic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(synthetic)

pipe = load_pipeline(ROOT / "models")
results = {}
for plate in ["MH12AB1234", "22BH1234AA"]:
    scene = synthetic.plate_scene(plate)
    read = pipe.read_plate(scene)
    tag = plate.lower()
    cv2.imwrite(str(OUT / f"scene_{tag}.png"), scene)
    if read is None:
        results[plate] = None
        continue
    boxed = scene.copy()
    x1, y1, x2, y2 = read.box.xyxy
    cv2.rectangle(boxed, (x1, y1), (x2, y2), (0, 200, 0), 3)
    label = f"plate {read.box.score:.2f}"
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
    ly = max(th + 12, y1 - 6)
    cv2.rectangle(boxed, (x1 - 2, ly - th - 10), (x1 + tw + 10, ly + 4), (0, 140, 0), -1)
    cv2.putText(boxed, label, (x1 + 4, ly - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.imwrite(str(OUT / f"detect_{tag}.png"), boxed)
    cv2.imwrite(str(OUT / f"crop_{tag}.png"), read.crop)
    ocr_in = preprocess([read.crop], 64, 128, "rgb")[0]
    big = cv2.resize(cv2.cvtColor(ocr_in, cv2.COLOR_RGB2BGR), (512, 256), interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(str(OUT / f"ocrin_{tag}.png"), big)
    gray = cv2.cvtColor(read.crop, cv2.COLOR_BGR2GRAY)
    cv2.imwrite(str(OUT / f"gray_{tag}.png"), gray)
    results[plate] = {
        "raw": read.raw_text, "normalized": read.normalized, "corrected": read.corrected,
        "format": read.plate_format, "valid": read.format_valid,
        "confidence": round(float(read.confidence), 3), "det_score": round(float(read.box.score), 3),
        "char_conf": [round(float(c), 2) for c in read.char_confidences],
        "latency_ms": {k: round(v, 1) for k, v in read.latency_ms.items()},
        "scene_shape": list(scene.shape), "model_version": read.model_version,
    }
# Report figures, trimmed of white margins so they fill the slide.
FIG = ROOT / "docs" / "report" / "figures"
for name in ["fig1", "fig3", "fig4", "fig5", "fig6", "fig8", "fig9", "logo"]:
    img = cv2.imread(str(FIG / f"{name}.png"), cv2.IMREAD_UNCHANGED)
    if name != "logo":
        gray = cv2.cvtColor(img[:, :, :3], cv2.COLOR_BGR2GRAY)
        ys, xs = np.where(gray < 245)
        pad = 12
        img = img[max(0, ys.min() - pad): ys.max() + pad, max(0, xs.min() - pad): xs.max() + pad]
    cv2.imwrite(str(OUT / f"{name}.png"), img)

(OUT / "pipeline_results.json").write_text(json.dumps(results, indent=2))
print(json.dumps(results, indent=2))
