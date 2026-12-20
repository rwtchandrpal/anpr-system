import json
from pathlib import Path

import convert_public
import pytest

from labels import read_images, read_rows


def _npds(root: Path) -> None:
    for part, images, annotations in [
        (
            "train",
            [
                {"id": 0, "file_name": "V_P_I_1_jpg.rf.aa11.jpg", "width": 640, "height": 640},
                {"id": 1, "file_name": "V_P_I_1_jpg.rf.bb22.jpg", "width": 640, "height": 640},
            ],
            [
                {"id": 0, "image_id": 0, "bbox": [10.4, 20.6, 100, 30]},
                {"id": 1, "image_id": 1, "bbox": [600, 600, 80, 80]},  # clipped to 640
            ],
        ),
        (
            "valid",
            [
                {"id": 0, "file_name": "V_P_I_2_jpg.rf.cc33.jpg", "width": 640, "height": 640},
                {"id": 1, "file_name": "V_P_I_3_jpg.rf.dd44.jpg", "width": 640, "height": 640},
            ],
            [
                {"id": 0, "image_id": 0, "bbox": [5, 5, 50, 20]},
                {"id": 1, "image_id": 0, "bbox": [700, 700, 10, 10]},  # outside: skipped
            ],
        ),
    ]:
        (root / part).mkdir(parents=True)
        coco = {"images": images, "annotations": annotations, "categories": []}
        (root / part / "_annotations.coco.json").write_text(json.dumps(coco), encoding="utf-8")


def _zenodo(root: Path) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    images = root / "images"
    images.mkdir(parents=True)
    for name in ["AP1.png", "y (1).jpg", "y (2).jpg", "C (1).png"]:
        (images / name).write_bytes(b"")
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.append(["Image", "GroundTruthNumber"])
    sheet.append(["AP1.png", "AP 05 BY 7799"])  # normalised, valid
    sheet.append(["Y1.png", "AP39H807"])  # sheet says .png, file is "y (1).jpg"
    sheet.append(["Y2.png", "XX99"])  # not a valid plate: kept, tagged
    sheet.append(["C1.png", "DZ17YXR"])  # C group: left out
    sheet.append(["DL36.png", "DL5CH7599"])  # no such file: left out
    book.save(root / "number_plate.xlsx")


def test_convert_both_datasets(tmp_path: Path):
    public = tmp_path / "public"
    _zenodo(public / convert_public.ZENODO_DIR)
    _npds(public / convert_public.NPDS_DIR)
    out = public / "labels.csv"

    assert convert_public.main(["--public-dir", str(public), "--out", str(out)]) == 0
    rows = read_rows(out)
    zen = {r["image"].rsplit("/", 1)[1]: r for r in rows if r["source"] == "zenodo_bapatla"}
    assert set(zen) == {"AP1.png", "y (1).jpg", "y (2).jpg"}
    assert zen["AP1.png"]["plate"] == "AP05BY7799"
    assert zen["AP1.png"]["conditions"] == ""
    assert zen["y (1).jpg"]["plate"] == "AP39H807"
    assert zen["y (2).jpg"]["conditions"] == "text_unverified"
    assert all(r["x1"] == "" and r["layout"] == "" for r in zen.values())
    assert (out.parent / next(iter(zen.values()))["image"]).exists()

    npds = [r for r in rows if r["source"] == "npds"]
    first = next(r for r in npds if r["image"].endswith("aa11.jpg"))
    assert (first["x1"], first["y1"], first["x2"], first["y2"]) == ("10", "21", "110", "51")
    clipped = next(r for r in npds if r["image"].endswith("bb22.jpg"))
    assert (clipped["x2"], clipped["y2"]) == ("640", "640")
    assert first["group"] == clipped["group"] == "npds:v_p_i_1_jpg"
    assert first["conditions"] == "greyscale;stretched;augmented"
    assert all(r["plate"] == "" for r in npds)
    valid = [r for r in npds if "/valid/" in r["image"]]
    assert len(valid) == 2  # one box kept, one image without a plate
    assert all("augmented" not in r["conditions"] for r in valid)

    by_image = {i.image.rsplit("/", 1)[1]: i for i in read_images(out)}
    assert by_image["V_P_I_3_jpg.rf.dd44.jpg"].plates == []


def test_missing_dataset_folder_is_skipped(tmp_path: Path):
    public = tmp_path / "public"
    _npds(public / convert_public.NPDS_DIR)
    rows, stats = convert_public.convert(public, public / "labels.csv")
    assert rows and all(r["source"] == "npds" for r in rows)
    assert stats["npds: train images"] == 2
