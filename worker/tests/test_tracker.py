from anpr_core.types import PlateBox
from gate_worker.tracker import Tracker, TrackerConfig, iou


def box(x: int, y: int = 100, score: float = 0.9, w: int = 100, h: int = 30) -> PlateBox:
    return PlateBox((x, y, x + w, y + h), score)


def test_iou():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert iou((0, 0, 10, 10), (10, 10, 20, 20)) == 0.0


def test_moving_plate_keeps_one_id():
    tracker = Tracker()
    ids = set()
    for step in range(10):
        matched, ended = tracker.update([box(50 + step * 25)])
        ids |= {t.id for t, _ in matched}
        assert ended == []
    assert ids == {1}


def test_two_vehicles_get_two_ids():
    tracker = Tracker()
    matched, _ = tracker.update([box(50), box(400)])
    assert sorted(t.id for t, _ in matched) == [1, 2]
    matched, _ = tracker.update([box(60), box(410)])
    assert {t.id: d.xyxy[0] for t, d in matched} == {1: 60, 2: 410}


def test_weak_detection_keeps_track_but_does_not_start_one():
    tracker = Tracker()
    tracker.update([box(50)])
    matched, _ = tracker.update([box(55, score=0.2)])  # blurry frame
    assert [t.id for t, _ in matched] == [1]
    matched, _ = tracker.update([box(600, score=0.2)])  # weak, far away: no new track
    assert matched == [] and len(tracker.tracks) == 1


def test_track_ends_after_max_lost_frames():
    tracker = Tracker(TrackerConfig(max_lost_frames=2))
    tracker.update([box(50)])
    assert tracker.update([])[1] == []
    assert tracker.update([])[1] == []
    _, ended = tracker.update([])
    assert [t.id for t in ended] == [1] and tracker.tracks == []
    matched, _ = tracker.update([box(50)])
    assert [t.id for t, _ in matched] == [2]  # a new vehicle, new id


def test_constant_velocity_helps_fast_motion():
    tracker = Tracker()
    tracker.update([box(0)])
    tracker.update([box(50)])  # IoU 0.33: matched, velocity now 50 px per frame
    # 120 overlaps the last box only at IoU 0.18 (< 0.2) but the predicted box at 100 well.
    assert iou(box(50).xyxy, box(120).xyxy) < TrackerConfig().match_iou
    matched, _ = tracker.update([box(120)])
    assert [t.id for t, _ in matched] == [1]
