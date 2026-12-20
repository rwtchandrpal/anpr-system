import pytest

from gate_worker.config import WorkerSettings


def test_defaults_and_env():
    s = WorkerSettings.from_env(
        {
            "API_URL": "http://api:8000/",
            "CAMERA_ID": "2",
            "ROI": "0.1,0.2,0.9,1",
            "DETECT_EVERY_N": "0",
        }
    )
    assert s.api_url == "http://api:8000"
    assert s.camera_id == 2 and s.roi == (0.1, 0.2, 0.9, 1.0)
    assert s.detect_every_n == 1  # at least every frame


@pytest.mark.parametrize("roi", ["0,0,1", "0.5,0,0.4,1", "0,0,1.5,1"])
def test_bad_roi(roi):
    with pytest.raises(ValueError):
        WorkerSettings.from_env({"ROI": roi})
