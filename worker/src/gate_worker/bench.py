"""Speed benchmark for the worker (VID-18): ``gate-bench --source video.mp4``.

Runs the real worker loop (detect, track, best-crop buffer, OCR, vote, grammar, JPEG) on a
video file as fast as possible, with no API, and reports processed frames per second and the
time each stage takes. Use it to compare settings (``--threads``, ``--every``) on the gate
laptop, and to find the bottleneck.

Decoding is timed apart: in the live worker a separate thread reads the camera, so decoding
runs alongside processing rather than before it.
"""

import argparse
import json
import platform
import statistics
import time
from typing import Any

import cv2

from gate_worker.capture import Frame
from gate_worker.config import WorkerSettings
from gate_worker.main import Worker


def summarise(ms: list[float]) -> dict[str, float]:
    if not ms:
        return {"n": 0}
    ordered = sorted(ms)
    return {
        "n": len(ms),
        "mean": round(statistics.fmean(ms), 2),
        "p50": round(ordered[len(ordered) // 2], 2),
        "p95": round(ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))], 2),
        "max": round(ordered[-1], 2),
    }


def run(
    source: str,
    pipeline: Any,
    settings: WorkerSettings,
    *,
    repeat: int = 1,
    warmup: int = 5,
) -> dict[str, Any]:
    """Process ``source`` ``repeat`` times; return timings. ``pipeline`` is a loaded Pipeline."""
    sent: list[dict[str, Any]] = []
    worker = Worker(
        settings, pipeline, lambda payload, jpeg: sent.append(payload), source_kind="video"
    )
    decode_ms: list[float] = []
    process_ms: list[float] = []
    size = (0, 0)
    seq = 0
    fps = 25.0
    for _ in range(repeat):
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            raise SystemExit(f"Cannot open {source}")
        fps = cap.get(cv2.CAP_PROP_FPS) or fps
        while True:
            t = time.perf_counter()
            ok, image = cap.read()
            if not ok:
                break
            decode_ms.append((time.perf_counter() - t) * 1000)
            seq += 1
            size = (image.shape[1], image.shape[0])
            frame = Frame(seq=seq, t=seq / fps, image=image)
            if not worker.due(frame):
                continue
            t = time.perf_counter()
            worker.process(frame, now=seq / fps)
            process_ms.append((time.perf_counter() - t) * 1000)
        cap.release()
    t = time.perf_counter()
    worker.finish()
    finish_ms = (time.perf_counter() - t) * 1000

    stages = worker.take_timings()
    # Warm-up frames (first inferences are slow) are left out of the per-frame figures.
    process = process_ms[warmup:] or process_ms
    busy = sum(process) / 1000
    return {
        "source": source,
        "frame_size": list(size),
        "video_fps": round(fps, 2),
        "frames_read": seq,
        "frames_processed": len(process_ms),
        "detect_every_n": settings.detect_every_n,
        "threads": settings.ort_threads,
        "vehicles_read": len(sent),
        "plates": sorted({p["corrected"] or p["normalized"] or "<unread>" for p in sent}),
        "processed_fps": round(len(process) / busy, 2) if busy else None,
        "camera_fps_covered": round(settings.detect_every_n * len(process) / busy, 2)
        if busy
        else None,
        "ms": {
            "decode": summarise(decode_ms),
            "process_frame": summarise(process),
            "detect": summarise(stages["detect"][warmup:] or stages["detect"]),
            "track": summarise(stages["track"][warmup:] or stages["track"]),
            "read_vehicle": summarise(stages["read"]),
            "finish": round(finish_ms, 2),
        },
        "model_version": pipeline.model_version,
        "cpu": platform.processor() or platform.machine(),
    }


def report(result: dict[str, Any]) -> str:
    ms = result["ms"]
    lines = [
        f"{result['source']}: {result['frame_size'][0]}x{result['frame_size'][1]} "
        f"at {result['video_fps']} fps, {result['frames_read']} frames, "
        f"detection on every {result['detect_every_n']} "
        f"(threads: {result['threads'] or 'default'})",
        f"Processed: {result['processed_fps']} frames/s "
        f"(keeps up with a camera up to {result['camera_fps_covered']} fps)",
        f"Vehicles read: {result['vehicles_read']} {result['plates']}",
        "",
        f"{'stage':<14}{'n':>6}{'p50 ms':>10}{'p95 ms':>10}{'max ms':>10}",
    ]
    for name in ("decode", "detect", "track", "process_frame", "read_vehicle"):
        s = ms[name]
        if s["n"]:
            lines.append(f"{name:<14}{s['n']:>6}{s['p50']:>10}{s['p95']:>10}{s['max']:>10}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Measure worker speed on a video file.")
    parser.add_argument("--source", required=True, help="Video file")
    parser.add_argument("--model-dir", help="Model folder (MODEL_DIR)")
    parser.add_argument("--every", type=int, help="Detect on every Nth frame (DETECT_EVERY_N)")
    parser.add_argument("--threads", type=int, help="ONNX Runtime threads per model")
    parser.add_argument("--repeat", type=int, default=1, help="Play the video this many times")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of a table")
    args = parser.parse_args(argv)

    settings = WorkerSettings.from_env()
    if args.model_dir:
        settings.model_dir = args.model_dir
    if args.every:
        settings.detect_every_n = max(1, args.every)
    if args.threads is not None:
        settings.ort_threads = args.threads or None

    from anpr_core.models import load_pipeline

    pipeline = load_pipeline(settings.model_dir, threads=settings.ort_threads)
    result = run(args.source, pipeline, settings, repeat=max(1, args.repeat))
    print(json.dumps(result, indent=2) if args.json else report(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
