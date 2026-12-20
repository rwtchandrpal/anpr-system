"""Download the pretrained models and write models/manifest.json (MVP-03).

Usage (from the repo root):  python ml/scripts/get_models.py [--model-dir models]

Files are checked against pinned SHA-256 hashes. Weights are never committed (git-ignored).
Model choice and licences: ml/README.md.
"""

import argparse
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

DETECTOR = {
    "name": "yolo-v9-t-384-license-plate-end2end",
    "version": "det-oim-yolov9t384-v1",
    "type": "yolo_v9_end2end",
    "file": "detector/yolo-v9-t-384-license-plates-end2end.onnx",
    "url": "https://github.com/ankandrew/open-image-models/releases/download/assets/"
    "yolo-v9-t-384-license-plates-end2end.onnx",
    "sha256": "888397b96d761c89db40bc9c305838e8652660f5e282c2cadebbe8d2951a77a8",
    "input_size": 384,
    "score_threshold": 0.25,
}
RECOGNIZER = {
    "name": "cct-xs-v2-global-model",
    "version": "ocr-fpo-cctxs-v2",
    "type": "fast_plate_ocr",
    "file": "ocr/cct_xs_v2_global.onnx",
    "url": "https://github.com/ankandrew/cnn-ocr-lp/releases/download/arg-plates/"
    "cct_xs_v2_global.onnx",
    "sha256": "8031afb5fdc6b4d80462c9d542f1284ebd2cfddf5dbacd62609848d7e2855f44",
    "config_file": "ocr/cct_xs_v2_global_plate_config.yaml",
    "config_url": "https://github.com/ankandrew/cnn-ocr-lp/releases/download/arg-plates/"
    "cct_xs_v2_global_plate_config.yaml",
    "config_sha256": "0335c74a305173bb6f393efed0fde03cadeaa0b649ed8e19f431016d8232d0a6",
}
OCR_KEYS = (
    "max_plate_slots",
    "alphabet",
    "pad_char",
    "img_height",
    "img_width",
    "image_color_mode",
    "keep_aspect_ratio",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(url: str, target: Path, expected: str) -> None:
    if target.exists() and sha256(target) == expected:
        print(f"ok       {target}")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".part")
    print(f"download {url}")
    urllib.request.urlretrieve(url, tmp)  # noqa: S310 - fixed https URLs above
    actual = sha256(tmp)
    if actual != expected:
        tmp.unlink()
        raise SystemExit(f"Checksum mismatch for {target.name}: got {actual}")
    tmp.replace(target)
    print(f"saved    {target}")


def read_simple_yaml(path: Path, keys: tuple[str, ...]) -> dict:
    """Read top-level ``key: value`` lines (enough for fast-plate-ocr plate configs)."""
    values: dict = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, raw = line.partition(":")
        key = key.strip()
        if not sep or key not in keys:
            continue
        raw = raw.split(" #")[0].strip()
        if raw[:1] in "'\"":
            values[key] = raw[1:-1]
        elif raw.lower() in ("true", "false"):
            values[key] = raw.lower() == "true"
        elif raw.isdigit():
            values[key] = int(raw)
        else:
            values[key] = raw
    missing = set(keys) - set(values)
    if missing:
        raise SystemExit(f"{path.name} is missing {sorted(missing)}")
    return values


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model-dir", default=os.environ.get("MODEL_DIR", "models"))
    args = parser.parse_args(argv)
    root = Path(args.model_dir)

    fetch(DETECTOR["url"], root / DETECTOR["file"], DETECTOR["sha256"])
    fetch(RECOGNIZER["url"], root / RECOGNIZER["file"], RECOGNIZER["sha256"])
    fetch(RECOGNIZER["config_url"], root / RECOGNIZER["config_file"], RECOGNIZER["config_sha256"])

    ocr_config = read_simple_yaml(root / RECOGNIZER["config_file"], OCR_KEYS)
    keep = ("name", "version", "type", "file", "sha256")
    manifest = {
        "detector": {k: DETECTOR[k] for k in (*keep, "input_size", "score_threshold")},
        "recognizer": {k: RECOGNIZER[k] for k in keep} | ocr_config,
    }
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote    {root / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
