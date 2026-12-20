"""Plate-disjoint train/val/test split and the locked test set (ACC-03, PRD E-2).

    python eval/split.py --labels data/labelled/labels.csv --out data/splits \
        --test-days 2027-01-20,2027-01-21 [--val-fraction 0.15] [--seed 7]
    python eval/split.py --labels data/public/labels.csv --out data/splits/public
    python eval/split.py --lock data/splits/test.csv --locked-dir data/test_locked
    python eval/split.py --verify data/test_locked

Rules:
- The test set is our own gate images (``source == gate``) from the given separate days.
- No plate appears in more than one split: images sharing a plate stay together, and any
  train/val image showing a test plate is dropped from train/val.
- Images with the same ``group`` (e.g. augmented copies of one photo) also stay together.
- Without ``--test-days`` it writes only train and val (e.g. for public data, which never
  goes into the test set). Fine-tuning must not train on that val set: it holds the baselines.
- ``--lock`` copies the test labels to the locked folder with a SHA-256 manifest of the
  labels and every image; ``--verify`` checks nothing changed. Never train or tune on it.
"""

import argparse
import hashlib
import json
import random
import shutil
import sys
from pathlib import Path

from labels import read_rows, rows_by_image, write_rows


class SplitError(ValueError):
    pass


def _plates(rows: list[dict[str, str]]) -> set[str]:
    return {r["plate"].strip().upper() for r in rows if r["plate"].strip()}


def _groups(rows: list[dict[str, str]]) -> set[str]:
    return {g for r in rows if (g := (r.get("group") or "").strip())}


def split(
    rows: list[dict[str, str]], test_days: set[str], val_fraction: float, seed: int
) -> dict[str, list[dict[str, str]]]:
    images = rows_by_image(rows)
    test_images = {
        name
        for name, rs in images.items()
        if rs[0]["source"] == "gate" and rs[0]["capture_day"] in test_days
    }
    if test_days and not test_images:
        raise SplitError("No gate images on the test days")
    test_plates: set[str] = set().union(*(_plates(images[n]) for n in test_images))

    # Images (outside the test days) that show a test plate cannot be used anywhere.
    rest = [n for n in images if n not in test_images and not (_plates(images[n]) & test_plates)]
    dropped = len(images) - len(test_images) - len(rest)

    # Group images connected by shared plates so a plate never spans train and val.
    groups: dict[str, set[str]] = {}
    for name, root in _components(rest, images).items():
        groups.setdefault(root, set()).add(name)
    keys = sorted(groups)
    random.Random(seed).shuffle(keys)
    n_val = round(len(keys) * val_fraction)
    val_keys = set(keys[:n_val])

    out: dict[str, list[dict[str, str]]] = {"train": [], "val": [], "test": []}
    for key in keys:
        target = "val" if key in val_keys else "train"
        for name in sorted(groups[key]):
            out[target].extend(images[name])
    for name in sorted(test_images):
        out["test"].extend(images[name])
    check_disjoint(out)
    print(f"dropped {dropped} images that show a test plate", file=sys.stderr)
    return out


def _components(names: list[str], images: dict[str, list[dict[str, str]]]) -> dict[str, str]:
    """Union-find: map each image to a group id.

    Images that share any plate, or the same non-empty ``group`` value, share a group id.
    """
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for name in names:
        node = f"img:{name}"
        find(node)
        for plate in _plates(images[name]):
            parent[find(node)] = find(f"plate:{plate}")
        for group in {(r.get("group") or "").strip() for r in images[name]} - {""}:
            parent[find(node)] = find(f"group:{group}")
    return {name: find(f"img:{name}") for name in names}


def check_disjoint(parts: dict[str, list[dict[str, str]]]) -> None:
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            shared = _plates(parts[a]) & _plates(parts[b])
            if shared:
                raise SplitError(f"{a} and {b} share plates: {sorted(shared)[:5]}")
            groups = _groups(parts[a]) & _groups(parts[b])
            if groups:
                raise SplitError(f"{a} and {b} share groups: {sorted(groups)[:5]}")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def lock(test_labels: Path, image_root: Path, locked_dir: Path) -> Path:
    """Freeze the test set: copy labels and write hashes of labels and images."""
    if (locked_dir / "MANIFEST.json").exists():
        raise SplitError(f"{locked_dir} is already locked; never replace a locked test set")
    locked_dir.mkdir(parents=True, exist_ok=True)
    labels = locked_dir / "labels.csv"
    shutil.copyfile(test_labels, labels)
    images = sorted({r["image"] for r in read_rows(labels)})
    manifest = {
        "labels.csv": _sha256(labels),
        "image_root": str(image_root),
        "images": {name: _sha256(image_root / name) for name in images},
    }
    path = locked_dir / "MANIFEST.json"
    path.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    return path


def verify(locked_dir: Path) -> list[str]:
    """Return a list of problems (empty if the locked set is unchanged)."""
    manifest = json.loads((locked_dir / "MANIFEST.json").read_text(encoding="utf-8"))
    problems = []
    if _sha256(locked_dir / "labels.csv") != manifest["labels.csv"]:
        problems.append("labels.csv changed")
    root = Path(manifest["image_root"])
    for name, digest in manifest["images"].items():
        path = root / name
        if not path.is_file():
            problems.append(f"missing {name}")
        elif _sha256(path) != digest:
            problems.append(f"changed {name}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Plate-disjoint splits and locked test set")
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--out", type=Path, default=Path("data/splits"))
    parser.add_argument("--test-days", default="")
    parser.add_argument("--val-fraction", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--lock", type=Path, help="test.csv to freeze")
    parser.add_argument("--image-root", type=Path, help="folder the image paths are relative to")
    parser.add_argument("--locked-dir", type=Path, default=Path("data/test_locked"))
    parser.add_argument("--verify", type=Path, help="locked folder to check")
    args = parser.parse_args(argv)

    if args.verify:
        problems = verify(args.verify)
        print("\n".join(problems) or "locked test set unchanged")
        return 1 if problems else 0
    if args.lock:
        root = args.image_root or args.lock.parent
        print(f"wrote {lock(args.lock, root, args.locked_dir)}")
        return 0
    if not args.labels:
        parser.error("--labels is required to split")
    test_days = {d for d in args.test_days.split(",") if d}
    parts = split(read_rows(args.labels), test_days, args.val_fraction, args.seed)
    for name, rows in parts.items():
        if name == "test" and not test_days:
            continue
        write_rows(args.out / f"{name}.csv", rows)
        images = len({r["image"] for r in rows})
        print(f"{name}: {images} images, {len(_plates(rows))} plates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
