import io

import imagehash
import numpy as np
from PIL import Image, ImageChops

EDIT_SOFTWARE = [
    "photoshop", "gimp", "canva", "picsart", "snapseed", "lightroom", "pixlr",
    "photopea", "paint", "fotor", "inshot", "facetune", "editor",
]


def load_image(file_bytes: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(file_bytes))
    img.load()
    return img


def exif_info(img: Image.Image) -> dict:
    exif = img.getexif()
    software = str(exif.get(0x0131, "")) if exif else ""
    software = software or str(img.info.get("Software", ""))
    return {
        "has_exif": bool(exif),
        "software": software,
        "edited": any(k in software.lower() for k in EDIT_SOFTWARE),
    }


def ela(img: Image.Image, quality: int = 90, scale: int = 15):
    """Error Level Analysis: returns a heatmap image (visual aid only)."""
    rgb = img.convert("RGB")
    if max(rgb.size) > 1600:
        k = 1600 / max(rgb.size)
        rgb = rgb.resize((int(rgb.width * k), int(rgb.height * k)))
    buf = io.BytesIO()
    rgb.save(buf, "JPEG", quality=quality)
    buf.seek(0)
    resaved = Image.open(buf).convert("RGB")
    diff = np.asarray(ImageChops.difference(rgb, resaved)).astype(np.float32).mean(axis=2)
    return Image.fromarray(np.clip(diff * scale, 0, 255).astype(np.uint8))


def quality_info(img: Image.Image) -> dict:
    w, h = img.size
    return {"width": w, "height": h, "aspect": round(h / w, 2) if w else 0}


def image_hash(img: Image.Image) -> str:
    return str(imagehash.phash(img.convert("RGB")))