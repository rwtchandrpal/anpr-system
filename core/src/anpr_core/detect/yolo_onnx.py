"""YOLOv9 "end2end" plate detector in ONNX (NMS inside the graph), e.g. open-image-models'
``yolo-v9-t-384-license-plate-end2end``.

Input: float32 RGB, NCHW, 0..1, letterboxed to a square. Output: ``[N, 7]`` rows of
``batch_id, x1, y1, x2, y2, class_id, score`` in letterboxed pixels.
"""

from pathlib import Path

import cv2
import numpy as np

from anpr_core.types import PlateBox

PAD_COLOR = (114, 114, 114)


def letterbox(image: np.ndarray, size: int) -> tuple[np.ndarray, float, tuple[float, float]]:
    """Resize keeping the aspect ratio and pad to ``size x size``. Returns image, ratio, pad."""
    h, w = image.shape[:2]
    ratio = min(size / h, size / w)
    new_w, new_h = int(round(w * ratio)), int(round(h * ratio))
    if (new_w, new_h) != (w, h):
        image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    dw, dh = (size - new_w) / 2, (size - new_h) / 2
    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    image = cv2.copyMakeBorder(
        image, top, bottom, left, right, cv2.BORDER_CONSTANT, value=PAD_COLOR
    )
    return image, ratio, (dw, dh)


def preprocess(image_bgr: np.ndarray, size: int) -> tuple[np.ndarray, float, tuple[float, float]]:
    boxed, ratio, pad = letterbox(image_bgr, size)
    tensor = boxed[:, :, ::-1].transpose(2, 0, 1).astype(np.float32) / 255.0
    return np.ascontiguousarray(tensor[None]), ratio, pad


def postprocess(
    output: np.ndarray,
    ratio: float,
    pad: tuple[float, float],
    image_shape: tuple[int, int],
    score_threshold: float,
) -> list[PlateBox]:
    """Map ``[N, 7]`` rows back to original-image pixel boxes, best score first."""
    h, w = image_shape
    boxes = []
    for row in np.asarray(output, dtype=np.float32).reshape(-1, 7):
        score = float(row[6])
        if not score >= score_threshold:
            continue
        x1 = (row[1] - pad[0]) / ratio
        y1 = (row[2] - pad[1]) / ratio
        x2 = (row[3] - pad[0]) / ratio
        y2 = (row[4] - pad[1]) / ratio
        xyxy = (
            int(np.clip(x1, 0, w)),
            int(np.clip(y1, 0, h)),
            int(np.clip(x2, 0, w)),
            int(np.clip(y2, 0, h)),
        )
        if xyxy[2] > xyxy[0] and xyxy[3] > xyxy[1]:
            boxes.append(PlateBox(xyxy=xyxy, score=score))
    return sorted(boxes, key=lambda b: b.score, reverse=True)


class YoloV9OnnxDetector:
    def __init__(
        self,
        model_path: str | Path,
        *,
        version: str,
        input_size: int,
        score_threshold: float = 0.25,
        providers: list[str] | None = None,
    ) -> None:
        import onnxruntime as ort  # optional dependency: anpr-core[onnx]

        self.version = version
        self.input_size = input_size
        self.score_threshold = score_threshold
        self._session = ort.InferenceSession(
            str(model_path), providers=providers or ["CPUExecutionProvider"]
        )
        self._input = self._session.get_inputs()[0].name

    def detect(self, image: np.ndarray) -> list[PlateBox]:
        tensor, ratio, pad = preprocess(image, self.input_size)
        (output,) = self._session.run(None, {self._input: tensor})[:1]
        return postprocess(output, ratio, pad, image.shape[:2], self.score_threshold)
