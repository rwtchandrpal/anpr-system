"""One place to make ONNX Runtime sessions, so every model gets the same CPU settings."""

from pathlib import Path
from typing import Any


def make_session(
    model_path: str | Path, providers: list[str] | None = None, threads: int | None = None
) -> Any:
    """An inference session with full graph optimisation.

    ``threads`` limits intra-op threads (None: ONNX Runtime's default, one per physical core).
    Fewer threads can be faster when the camera reader and the worker share a small CPU.
    """
    import onnxruntime as ort  # optional dependency: anpr-core[onnx]

    options = ort.SessionOptions()
    options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    if threads:
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
    return ort.InferenceSession(
        str(model_path), sess_options=options, providers=providers or ["CPUExecutionProvider"]
    )
