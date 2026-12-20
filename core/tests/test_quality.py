import cv2
import numpy as np

from anpr_core.quality import crop_quality


def plate(h: int = 40, w: int = 180, blur: int = 0) -> np.ndarray:
    img = np.full((h, w, 3), 255, dtype=np.uint8)
    cv2.putText(
        img, "MH12AB1234", (4, int(h * 0.75)), cv2.FONT_HERSHEY_SIMPLEX, h / 40, (0, 0, 0), 2
    )
    if blur:
        img = cv2.GaussianBlur(img, (blur, blur), 0)
    return img


def test_sharp_beats_blurred():
    assert crop_quality(plate()) > crop_quality(plate(blur=9))


def test_bigger_beats_smaller():
    assert crop_quality(plate(40, 180)) > crop_quality(plate(16, 72))


def test_bad_aspect_is_penalised():
    good = plate(40, 180)
    squashed = cv2.resize(good, (40, 40))
    assert crop_quality(good) > crop_quality(squashed)


def test_detector_score_scales_and_range():
    q = crop_quality(plate())
    assert 0 < q <= 1
    assert crop_quality(plate(), detector_score=0.5) < q


def test_empty_or_tiny_crop_is_zero():
    assert crop_quality(np.zeros((0, 0, 3), dtype=np.uint8)) == 0.0
    assert crop_quality(np.zeros((3, 3, 3), dtype=np.uint8)) == 0.0
