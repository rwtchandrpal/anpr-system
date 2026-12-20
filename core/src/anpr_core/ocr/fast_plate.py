"""fast-plate-ocr recogniser in ONNX (e.g. ``cct-xs-v2-global-model``).

Input: uint8 NHWC, resized to ``img_height x img_width`` (RGB or grayscale; the model
normalises pixels itself). Output ``plate``: ``[N, slots, len(alphabet)]`` probabilities,
one character per slot, padded with ``pad_char``.
"""

from pathlib import Path

import cv2
import numpy as np

from anpr_core.types import TextRead


def preprocess(
    crops_bgr: list[np.ndarray], height: int, width: int, color_mode: str = "rgb"
) -> np.ndarray:
    batch = []
    for crop in crops_bgr:
        if color_mode == "rgb":
            img = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)
        else:
            img = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        img = cv2.resize(img, (width, height), interpolation=cv2.INTER_LINEAR)
        if img.ndim == 2:
            img = img[:, :, None]
        batch.append(img)
    return np.stack(batch).astype(np.uint8)


def decode(probs: np.ndarray, alphabet: str, pad_char: str, slots: int) -> list[TextRead]:
    """Greedy decode per slot. Confidence is the weakest slot (including the pad slots),
    so one doubtful character, or a doubtful end of plate, lowers the whole read."""
    probs = np.asarray(probs, dtype=np.float32).reshape(-1, slots, len(alphabet))
    reads = []
    for sample in probs:
        idx = sample.argmax(axis=1)
        best = sample[np.arange(slots), idx]
        chars = [alphabet[i] for i in idx]
        text_chars, char_conf = [], []
        for ch, p in zip(chars, best, strict=True):
            if ch == pad_char:
                continue
            text_chars.append(ch)
            char_conf.append(float(p))
        reads.append(
            TextRead(
                text="".join(text_chars),
                confidence=float(best.min()) if len(best) else 0.0,
                char_confidences=char_conf,
            )
        )
    return reads


class FastPlateOcrRecognizer:
    def __init__(
        self,
        model_path: str | Path,
        *,
        version: str,
        alphabet: str,
        pad_char: str,
        max_plate_slots: int,
        img_height: int,
        img_width: int,
        image_color_mode: str = "rgb",
        providers: list[str] | None = None,
        **_: object,
    ) -> None:
        import onnxruntime as ort  # optional dependency: anpr-core[onnx]

        self.version = version
        self.alphabet = alphabet
        self.pad_char = pad_char
        self.slots = max_plate_slots
        self.size = (img_height, img_width)
        self.color_mode = image_color_mode
        self._session = ort.InferenceSession(
            str(model_path), providers=providers or ["CPUExecutionProvider"]
        )
        self._input = self._session.get_inputs()[0].name
        names = [o.name for o in self._session.get_outputs()]
        self._output = "plate" if "plate" in names else names[0]

    def recognize(self, crops: list[np.ndarray]) -> list[TextRead]:
        if not crops:
            return []
        batch = preprocess(crops, *self.size, self.color_mode)
        (probs,) = self._session.run([self._output], {self._input: batch})
        return decode(probs, self.alphabet, self.pad_char, self.slots)
