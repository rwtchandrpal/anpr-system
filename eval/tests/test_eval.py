import csv
from pathlib import Path

import cv2
import pytest

import split
from labels import COLUMNS, read_images
from metrics import (
    cer,
    detection_score,
    edit_distance,
    exact_match,
    iou,
    match_boxes,
    percentile,
    three_way,
)


def test_iou():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert iou((0, 0, 10, 10), (5, 0, 15, 10)) == pytest.approx(1 / 3)
    assert iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0


def test_detection_score():
    truth = [(0, 0, 10, 10), (50, 50, 60, 60)]
    predicted = [((0, 0, 10, 10), 0.9), ((100, 100, 110, 110), 0.8), ((1, 0, 10, 10), 0.7)]
    score = detection_score(match_boxes(predicted, truth), len(truth))
    assert (score.tp, score.fp, score.fn) == (1, 2, 1)
    assert score.precision == pytest.approx(1 / 3) and score.recall == 0.5
    assert score.ap50 == pytest.approx(0.5)  # recall 0.5 reached at precision 1.0


def test_text_metrics():
    assert edit_distance("MH12AB1234", "MH12A81234") == 1
    assert cer(["MH12A81234"], ["MH12AB1234"]) == pytest.approx(0.1)
    assert exact_match(["A", "B"], ["A", "C"]) == 0.5


def test_three_way_outcome():
    reads = [
        ("MH12AB1234", True, 0.9),
        ("MH12AB1235", True, 0.95),
        ("X", False, 0.99),
        ("KA01MJ2022", True, 0.5),
    ]
    truths = ["MH12AB1234", "MH12AB1234", "MH12AB1234", "KA01MJ2022"]
    result = three_way(reads, truths, 0.8)
    assert (result.accepted_correct, result.accepted_wrong, result.rejected) == (1, 1, 2)
    assert result.coverage == 0.5 and result.accepted_accuracy == 0.5


def test_percentile():
    assert percentile([1, 2, 3, 4, 5], 0.5) == 3
    assert percentile([], 0.95) == 0.0


def _row(image, plate, day, source="gate", box=("1", "1", "5", "5"), group="", layout="one_row"):
    values = [image, plate, *box, layout, "", source, day, group]
    return dict(zip(COLUMNS, values, strict=True))


def test_split_is_plate_disjoint_and_uses_gate_test_days():
    rows = [
        _row("a.jpg", "MH12AB1234", "2027-01-20"),  # test
        _row("b.jpg", "MH12AB1234", "2027-01-05"),  # shows a test plate -> dropped
        _row("c.jpg", "KA01MJ2022", "2027-01-05"),
        _row("d.jpg", "KA01MJ2022", "2027-01-06"),  # same plate as c -> same split
        _row("e.jpg", "KA01MJ2022", "2027-01-07"),
        _row("e.jpg", "TN09BC4321", "2027-01-07"),  # links TN09 to KA01
        _row("f.jpg", "TN09BC4321", "2027-01-08"),
        _row("g.jpg", "DL3CAB1234", "2027-01-20", source="phone"),  # not gate: not test
        *[_row(f"x{i}.jpg", f"GJ01AA{i:04d}", "2027-01-09") for i in range(10)],
    ]
    parts = split.split(rows, {"2027-01-20"}, val_fraction=0.3, seed=1)
    images = {k: {r["image"] for r in v} for k, v in parts.items()}
    assert images["test"] == {"a.jpg"}
    assert "b.jpg" not in images["train"] | images["val"]
    linked = {"c.jpg", "d.jpg", "e.jpg", "f.jpg"}
    assert linked <= images["train"] or linked <= images["val"]
    assert "g.jpg" in images["train"] | images["val"]
    split.check_disjoint(parts)


def test_check_disjoint_catches_overlap():
    with pytest.raises(split.SplitError):
        split.check_disjoint({"train": [_row("a", "P1", "d")], "test": [_row("b", "P1", "d")]})


def test_lock_and_verify(tmp_path: Path):
    image = tmp_path / "img" / "a.jpg"
    image.parent.mkdir()
    image.write_bytes(b"jpeg")
    labels = tmp_path / "test.csv"
    with labels.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerow(_row("a.jpg", "MH12AB1234", "2027-01-20"))
    locked = tmp_path / "locked"
    split.lock(labels, image.parent, locked)
    assert split.verify(locked) == []
    with pytest.raises(split.SplitError):
        split.lock(labels, image.parent, locked)  # never replace a locked set
    image.write_bytes(b"changed")
    assert split.verify(locked) == ["changed a.jpg"]


def test_split_keeps_a_group_together():
    rows = [
        _row("t.jpg", "MH12AB1234", "2027-01-20"),  # test
        *[_row(f"copy{i}.jpg", "", "", source="npds", group="npds:p1") for i in range(5)],
        *[_row(f"x{i}.jpg", f"GJ01AA{i:04d}", "2027-01-09") for i in range(20)],
    ]
    for seed in range(5):
        parts = split.split(rows, {"2027-01-20"}, val_fraction=0.5, seed=seed)
        copies = [k for k, v in parts.items() if any(r["group"] == "npds:p1" for r in v)]
        assert len(copies) == 1
        assert sum(r["group"] == "npds:p1" for r in parts[copies[0]]) == 5


def test_check_disjoint_catches_shared_group():
    a = _row("a", "", "d", group="g1")
    b = _row("b", "", "d", group="g1")
    with pytest.raises(split.SplitError):
        split.check_disjoint({"train": [a], "val": [b]})


def test_labels_without_group_column_and_empty_layout(tmp_path: Path):
    labels = tmp_path / "labels.csv"
    old_columns = [c for c in COLUMNS if c != "group"]
    with labels.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=old_columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerow(_row("a.jpg", "MH12AB1234", "d", layout=""))
    (image,) = read_images(labels)
    assert image.plates[0].layout == "unknown"


def test_read_images_groups_rows(tmp_path: Path):
    labels = tmp_path / "labels.csv"
    with labels.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerow(_row("a.jpg", "MH12AB1234", "d"))
        writer.writerow(_row("a.jpg", "KA01MJ2022", "d"))
        writer.writerow(_row("b.jpg", "", "d", box=("", "", "", "")))
    images = read_images(labels)
    assert [len(i.plates) for i in images] == [2, 0]


def test_harness_end_to_end_on_synthetic_set(tmp_path: Path):
    pytest.importorskip("onnxruntime")
    import importlib.util

    root = Path(__file__).resolve().parents[2]
    models = root / "models"
    if not (models / "manifest.json").is_file():
        pytest.skip("models not downloaded")
    spec = importlib.util.spec_from_file_location("synthetic", root / "core/tests/synthetic.py")
    synthetic = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(synthetic)

    rows = []
    for plate in ["MH12AB1234", "22BH1234AA"]:
        cv2.imwrite(str(tmp_path / f"{plate}.jpg"), synthetic.plate_scene(plate))
        box = tuple(str(v) for v in synthetic.PLATE_BOX)
        rows.append(_row(f"{plate}.jpg", plate, "2027-01-20", box=box))
    labels = tmp_path / "labels.csv"
    with labels.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    import run

    assert (
        run.main(
            [
                "--labels",
                str(labels),
                "--models",
                str(models),
                "--name",
                "t",
                "--out",
                str(tmp_path / "out"),
            ]
        )
        == 0
    )
    result = (tmp_path / "out" / "t.json").read_text(encoding="utf-8")
    assert '"exact_match_grammar": 1.0' in result
    assert "Accepted correct" in (tmp_path / "out" / "t.md").read_text(encoding="utf-8")


def test_split_without_test_days_gives_train_and_val_only():
    rows = [_row(f"p{i}.jpg", f"AP0{i % 10}AB1234", "", source="public") for i in range(20)]
    parts = split.split(rows, set(), val_fraction=0.25, seed=3)
    assert parts["test"] == []
    assert len(parts["train"]) + len(parts["val"]) == 20
    assert parts["val"]
    split.check_disjoint(parts)


def test_split_with_test_days_but_no_gate_images_fails():
    with pytest.raises(split.SplitError):
        split.split([_row("a.jpg", "P1", "2027-01-20", source="phone")], {"2027-01-20"}, 0.2, 1)


def test_select_filters_source_and_conditions(tmp_path: Path):
    rows = [
        _row("a.jpg", "P1", "", source="npds"),
        _row("b.jpg", "P2", "", source="npds"),
        _row("c.jpg", "P3", "", source="bapatla"),
    ]
    rows[1]["conditions"] = "greyscale;augmented"
    labels = tmp_path / "labels.csv"
    with labels.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    import run

    images = read_images(labels)
    assert [i.image for i in run.select(images, "npds", {"augmented"})] == ["a.jpg"]
    assert [i.image for i in run.select(images, "", set())] == ["a.jpg", "b.jpg", "c.jpg"]


def test_text_only_images_are_left_out_of_detection(tmp_path: Path):
    import numpy as np

    import run
    from labels import ImageLabel, PlateLabel

    class Detector:
        def detect(self, image):
            raise AssertionError("detector must not run for detection scoring here")

    class Pipeline:
        detector = Detector()

        def read_plate(self, image):
            return None

    cv2.imwrite(str(tmp_path / "blank.png"), np.zeros((4, 4, 3), np.uint8))
    label = ImageLabel("blank.png", "bapatla", "", [PlateLabel("AP01AB1234", None)])
    result = run.evaluate([label], tmp_path, Pipeline(), 0.8)
    assert result["detection"]["images"] == 0
    assert result["end_to_end"]["n"] == 1


def test_ocr_baseline_helpers_join_rows_in_reading_order():
    from ocr_baselines import combine, order_lines

    def quad(x1, y1, x2, y2):
        return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]

    found = [
        (quad(60, 52, 120, 90), "1234", 0.7),  # bottom row, right piece
        (quad(0, 2, 100, 40), "MH12", 0.9),  # top row
        (quad(0, 50, 55, 88), "ab", 0.8),  # bottom row, left piece, slightly higher
    ]
    lines = order_lines(found)
    assert [t for t, _ in lines] == ["MH12", "ab", "1234"]
    read = combine(lines)
    assert read.text == "MH12AB1234"
    assert read.confidence == 0.7
    assert len(read.char_confidences) == len(read.text)
    assert combine([(" -", 0.9)]).text == ""
