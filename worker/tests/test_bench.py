import pytest
from test_run_loop import make_worker, run
from videos import ROOT

from anpr_core.pipeline import Pipeline
from gate_worker import bench
from gate_worker.config import WorkerSettings


class NoPlates:
    version = "det-none"

    def detect(self, image):
        return []


class NoText:
    version = "ocr-none"

    def recognize(self, crops):
        return []


def test_summarise():
    s = bench.summarise([float(x) for x in range(1, 101)])
    assert s["n"] == 100 and s["p50"] == 51 and s["p95"] == 96 and s["max"] == 100
    assert bench.summarise([]) == {"n": 0}


def test_worker_records_stage_timings_and_resets():
    worker, detector, sent = make_worker()
    run(worker, detector)
    timings = worker.take_timings()
    assert len(timings["detect"]) == len(timings["track"]) == 45
    assert len(timings["read"]) == len(sent) == 1
    assert all(ms >= 0 for ms in timings["detect"])
    assert worker.take_timings() == {"detect": [], "track": [], "read": []}


def test_ort_threads_setting():
    assert WorkerSettings.from_env({}).ort_threads is None
    assert WorkerSettings.from_env({"ORT_THREADS": "0"}).ort_threads is None
    assert WorkerSettings.from_env({"ORT_THREADS": "2"}).ort_threads == 2


def test_bench_run_counts_frames(video):
    result = bench.run(
        str(video), Pipeline(NoPlates(), NoText()), WorkerSettings(detect_every_n=3), warmup=0
    )
    assert result["frames_read"] == 45 and result["frames_processed"] == 15
    assert result["vehicles_read"] == 0 and result["processed_fps"] > 0
    assert result["ms"]["decode"]["n"] == 45 and result["ms"]["detect"]["n"] == 15
    assert "Processed:" in bench.report(result)


def test_bench_with_real_models_meets_5_fps(video):
    """VID-18 target: at least 5 processed frames per second on a CPU laptop."""
    pytest.importorskip("onnxruntime")
    models = ROOT / "models"
    if not (models / "manifest.json").is_file():
        pytest.skip("models not downloaded")
    from anpr_core.models import load_pipeline

    result = bench.run(
        str(video), load_pipeline(models, threads=2), WorkerSettings(detect_every_n=1)
    )
    assert result["plates"] == ["MH12AB1234"]
    assert result["processed_fps"] >= 5, result["ms"]


def test_heartbeat_log_shows_stage_medians(caplog):
    import logging
    import threading

    from gate_worker.main import _heartbeats

    class Client:
        queue: list = []
        sent = 0

        def __init__(self):
            self.beats = []

        def heartbeat(self, body):
            self.beats.append(body)

    class Reader:
        connected = True

    worker, detector, _ = make_worker()
    run(worker, detector)
    client, stop = Client(), threading.Event()
    with caplog.at_level(logging.INFO, logger="gate_worker"):
        thread = threading.Thread(target=_heartbeats, args=(client, Reader(), worker, stop, 5))
        thread.start()
        threading.Timer(0.8, stop.set).start()
        thread.join(timeout=3)
    assert client.beats and client.beats[0]["camera_id"] == 1
    assert "median detect" in caplog.text and "read" in caplog.text
