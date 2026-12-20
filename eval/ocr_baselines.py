"""Off-the-shelf OCR engines as ``Recognizer``s, for the zero-shot baselines (ACC-05).

Evaluation only: the app never uses these. Each engine is imported lazily and needs its own
packages (see ``eval/README.md``, "Other OCR baselines"); they all run locally.

- ``easyocr``: EasyOCR English model, ``readtext`` (finds text lines, so it can read two-row
  plates), lines joined top to bottom.
- ``paddle``: PaddleOCR text recognition only (``PP-OCRv5_mobile_rec``, one line per crop),
  the candidate we would fine-tune in ACC-07.
- ``tesseract``: Tesseract 5 LSTM, page mode 6 (a block of text, so two rows work too).

All read A-Z and 0-9 only. None gives a confidence per character, so every character gets
the confidence of its line, and the whole read gets the weakest line.
"""

from collections.abc import Callable

import numpy as np

from anpr_core.types import TextRead

ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def _clean(text: str) -> str:
    return "".join(ch for ch in text.upper() if ch in ALNUM)


def combine(lines: list[tuple[str, float]]) -> TextRead:
    """Join already-ordered (text, confidence) lines into one read."""
    text, chars = "", []
    for line, conf in lines:
        cleaned = _clean(line)
        text += cleaned
        chars += [float(conf)] * len(cleaned)
    if not text:
        return TextRead(text="", confidence=0.0, char_confidences=[])
    return TextRead(text=text, confidence=min(chars), char_confidences=chars)


def order_lines(found: list) -> list[tuple[str, float]]:
    """Order EasyOCR results ``(quad, text, conf)`` in reading order: group pieces into rows
    (centres closer than half a piece's height), rows top to bottom, pieces left to right."""
    items = []
    for quad, text, conf in found:
        ys, xs = [pt[1] for pt in quad], [pt[0] for pt in quad]
        items.append(((min(ys) + max(ys)) / 2, max(ys) - min(ys), min(xs), text, conf))
    items.sort()
    rows: list[list[tuple]] = []
    for item in items:
        if rows and abs(item[0] - rows[-1][-1][0]) < 0.5 * max(item[1], rows[-1][-1][1], 1):
            rows[-1].append(item)
        else:
            rows.append([item])
    return [(text, conf) for row in rows for *_, text, conf in sorted(row, key=lambda i: i[2])]


class EasyOcrRecognizer:
    def __init__(self) -> None:
        import easyocr

        self.version = f"ocr-easyocr-{easyocr.__version__}-en"
        self._reader = easyocr.Reader(["en"], gpu=False, verbose=False)

    def recognize(self, crops: list[np.ndarray]) -> list[TextRead]:
        reads = []
        for crop in crops:
            found = self._reader.readtext(crop, allowlist=ALNUM, detail=1, paragraph=False)
            reads.append(combine(order_lines(found)))
        return reads


class PaddleRecRecognizer:
    MODEL = "PP-OCRv5_mobile_rec"

    def __init__(self) -> None:
        import paddleocr
        from paddleocr import TextRecognition

        self.version = f"ocr-paddle-{self.MODEL}-{paddleocr.__version__}"
        self._model = TextRecognition(model_name=self.MODEL)

    def recognize(self, crops: list[np.ndarray]) -> list[TextRead]:
        if not crops:
            return []
        results = self._model.predict(input=list(crops), batch_size=len(crops))
        return [combine([(r["rec_text"], r["rec_score"])]) for r in results]


class TesseractRecognizer:
    CONFIG = f"--oem 1 --psm 6 -c tessedit_char_whitelist={ALNUM}"

    def __init__(self, cmd: str | None = None) -> None:
        import shutil
        from pathlib import Path

        import pytesseract

        default = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
        pytesseract.pytesseract.tesseract_cmd = (
            cmd or shutil.which("tesseract") or (str(default) if default.is_file() else "tesseract")
        )
        self._tess = pytesseract
        self.version = f"ocr-tesseract-{pytesseract.get_tesseract_version()}"

    def recognize(self, crops: list[np.ndarray]) -> list[TextRead]:
        import cv2

        reads = []
        for crop in crops:
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
            scale = 100 / max(gray.shape[0], 1)  # Tesseract likes characters ~30+ px tall
            if scale > 1:
                gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
            data = self._tess.image_to_data(
                gray, config=self.CONFIG, output_type=self._tess.Output.DICT
            )
            lines: dict[tuple[int, int, int], list[tuple[str, float]]] = {}
            for i, word in enumerate(data["text"]):
                if word.strip() and float(data["conf"][i]) >= 0:
                    key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
                    lines.setdefault(key, []).append((word, float(data["conf"][i]) / 100))
            reads.append(
                combine(
                    [
                        ("".join(w for w, _ in words), min(c for _, c in words))
                        for _, words in sorted(lines.items())
                    ]
                )
            )
        return reads


RECOGNIZERS: dict[str, Callable[[], object]] = {
    "easyocr": EasyOcrRecognizer,
    "paddle": PaddleRecRecognizer,
    "tesseract": TesseractRecognizer,
}
