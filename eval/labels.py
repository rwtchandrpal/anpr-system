"""Label files shared by the split script (ACC-03) and the evaluation harness (ACC-04).

Format (proposal until the labelling guidelines, MVP-51, are agreed): a UTF-8 CSV with one row
per plate (an image with two plates has two rows; an image with no plate has one row with
empty ``plate`` and box):

    image,plate,x1,y1,x2,y2,layout,conditions,source,capture_day,group
    gate/2027-01-10/0001.jpg,MH12AB1234,412,610,588,660,one_row,blur;angle,gate,2027-01-10,

- ``image``: path relative to the labels file's folder.
- ``plate``: exact text as on the plate, normalised (A-Z, 0-9); empty if unreadable to a person.
- ``x1..y2``: plate box in pixels; empty if there is no plate.
- ``layout``: ``one_row`` or ``two_row``; empty if not labelled (read as ``unknown``).
- ``conditions``: ``;``-separated tags.
- ``source``: ``gate``, ``phone`` or a public dataset name. ``capture_day``: YYYY-MM-DD.
- ``group`` (optional column): images with the same non-empty group always go to the same
  split, e.g. augmented copies of one photo in a public dataset that has no plate text.
"""

import csv
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

COLUMNS = [
    "image",
    "plate",
    "x1",
    "y1",
    "x2",
    "y2",
    "layout",
    "conditions",
    "source",
    "capture_day",
    "group",
]
OPTIONAL_COLUMNS = {"group"}


@dataclass
class PlateLabel:
    plate: str
    box: tuple[int, int, int, int] | None
    layout: str = "one_row"
    conditions: list[str] = field(default_factory=list)


@dataclass
class ImageLabel:
    image: str
    source: str
    capture_day: str
    plates: list[PlateLabel] = field(default_factory=list)

    @property
    def plate_texts(self) -> set[str]:
        return {p.plate for p in self.plates if p.plate}


def _box(row: dict[str, str]) -> tuple[int, int, int, int] | None:
    values = [row.get(k, "").strip() for k in ("x1", "y1", "x2", "y2")]
    if not all(values):
        return None
    x1, y1, x2, y2 = (int(float(v)) for v in values)
    return (x1, y1, x2, y2)


def read_rows(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        missing = set(COLUMNS) - OPTIONAL_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing columns {sorted(missing)}")
        return list(reader)


def read_images(path: str | Path) -> list[ImageLabel]:
    """Group label rows by image, in file order."""
    images: dict[str, ImageLabel] = {}
    for row in read_rows(path):
        image = images.setdefault(
            row["image"], ImageLabel(row["image"], row["source"], row["capture_day"])
        )
        box = _box(row)
        plate = row["plate"].strip().upper()
        if plate or box:
            conditions = [c for c in row["conditions"].split(";") if c]
            image.plates.append(PlateLabel(plate, box, row["layout"] or "unknown", conditions))
    return list(images.values())


def write_rows(path: str | Path, rows: list[dict[str, str]]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def rows_by_image(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[row["image"]].append(row)
    return grouped
