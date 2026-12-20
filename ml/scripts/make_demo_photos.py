"""Draw synthetic vehicle photos for demos and manual testing (no real plates or people).

Usage: python ml/scripts/make_demo_photos.py [--out data/demo]
"""

import argparse
import importlib.util
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[2]
PLATES = ["MH12AB1234", "KA01MJ2022", "22BH1234AA", "DL3CAB1234", "TN09BC4321"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=str(ROOT / "data" / "demo"))
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("synthetic", ROOT / "core/tests/synthetic.py")
    synthetic = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(synthetic)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for plate in PLATES:
        path = out / f"demo-{plate}.jpg"
        cv2.imwrite(str(path), synthetic.plate_scene(plate))
        print(path)


if __name__ == "__main__":
    main()
