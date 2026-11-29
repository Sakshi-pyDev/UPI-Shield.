from functools import lru_cache

import numpy as np
from PIL import Image

MAX_SIDE = 1920


@lru_cache(maxsize=1)
def _engine():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


def run_ocr(img: Image.Image) -> list:
    """Return text lines with position, sorted top to bottom."""
    rgb = img.convert("RGB")
    if max(rgb.size) > MAX_SIDE:
        scale = MAX_SIDE / max(rgb.size)
        rgb = rgb.resize((int(rgb.width * scale), int(rgb.height * scale)))

    arr = np.array(rgb)[:, :, ::-1]  # RGB -> BGR
    result, _ = _engine()(arr)

    lines = []
    for box, text, conf in (result or []):
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        lines.append({
            "text": str(text).strip(),
            "conf": float(conf),
            "x": min(xs),
            "y": min(ys),
            "ny": min(ys) / rgb.height,
            "h": max(ys) - min(ys),
        })
    lines.sort(key=lambda l: (round(l["y"] / 10), l["x"]))
    return lines

if __name__ == "__main__":
    import sys

    from src.screenshot.forensics import load_image

    with open(sys.argv[1], "rb") as fh:
        for l in run_ocr(load_image(fh.read())):
            print(f"h={l['h']:.0f}  {l['text']}")