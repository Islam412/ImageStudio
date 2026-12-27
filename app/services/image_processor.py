from __future__ import annotations

from io import BytesIO
from pathlib import Path
from uuid import uuid4
import logging
import re
import threading
import zipfile

from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps, UnidentifiedImageError

from app.config import (
    ALLOWED_EXTENSIONS, MAX_FILE_BYTES, MAX_OUTPUT_PIXELS, OUTPUT_DIR,
    PNG_COMPRESS_LEVEL, THUMB_SIZE,
)

logger = logging.getLogger("ImageStudio.processor")

# Reuse one lightweight rembg session across all images in this server process.
_REMBG_SESSION = None
_REMBG_LOCK = threading.Lock()
_UNIQUE_SUFFIX = re.compile(r"_[0-9a-f]{8}(?=\.png$)")


def _load_image(data: bytes, filename: str) -> Image.Image:
    if not data:
        raise ValueError("الملف فارغ.")
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("حجم الصورة أكبر من الحد المسموح (50MB).")
    if Path(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise ValueError("صيغة الملف غير مدعومة.")
    try:
        with Image.open(BytesIO(data)) as source:
            source.load()
            # Apply EXIF orientation, important for phone photos.
            return _normalize_mode(ImageOps.exif_transpose(source))
    except Image.DecompressionBombError as exc:
        raise ValueError("أبعاد الصورة كبيرة جدًا.") from exc
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError) as exc:
        raise ValueError("ملف صورة غير صالح أو تالف.") from exc


def _normalize_mode(image: Image.Image) -> Image.Image:
    """Convert to RGB/RGBA without losing transparency or clipping 16-bit data."""
    if image.mode in ("RGB", "RGBA"):
        return image.copy()
    if image.mode.startswith("I;16"):
        return image.convert("I").point(lambda v: v / 256).convert("L").convert("RGB")
    has_alpha = "A" in image.getbands() or "transparency" in image.info
    converted = image.convert("RGBA" if has_alpha else "RGB")
    # A CMYK/grayscale ICC profile does not describe the converted pixels.
    converted.info.pop("icc_profile", None)
    return converted


def get_rembg_session():
    """Create the shared rembg session once (thread-safe)."""
    global _REMBG_SESSION
    with _REMBG_LOCK:
        if _REMBG_SESSION is None:
            from rembg import new_session
            logger.info("Loading background-removal model: u2netp (first run may take longer)")
            # u2netp is smaller/faster than the default u2net model, with a modest quality trade-off.
            _REMBG_SESSION = new_session("u2netp")
            logger.info("Background-removal model loaded")
    return _REMBG_SESSION


def _remove_background(image: Image.Image) -> Image.Image:
    try:
        from rembg import remove
    except (Exception, SystemExit) as exc:
        raise RuntimeError(
            "ميزة إزالة الخلفية غير مثبتة. ثبّت المتطلبات الاختيارية من requirements-ai.txt "
            "ونزّل موديل rembg أثناء توفر الإنترنت مرة واحدة."
        ) from exc
    try:
        rgba = image.convert("RGBA")
        # Ask only for the mask and apply it as alpha: keeps edge colors intact.
        mask = remove(rgba.convert("RGB"), session=get_rembg_session(), only_mask=True).convert("L")
        rgba.putalpha(ImageChops.multiply(rgba.getchannel("A"), mask))
        # Drop the hidden background pixels: smaller files, nothing left behind.
        rgba.paste((0, 0, 0, 0), mask=rgba.getchannel("A").point(lambda a: 255 if a == 0 else 0))
        return rgba
    except Exception as exc:
        raise RuntimeError(
            "تعذرت إزالة الخلفية. تأكد من تثبيت rembg وتنزيل موديل u2netp مسبقًا."
        ) from exc


def _enhance(image: Image.Image, scale: int) -> Image.Image:
    # Local enhancement: gentle denoise + contrast/color/sharpness + high-quality upscale.
    # This is not a generative AI super-resolution model.
    image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
    if image.mode == "RGBA":
        alpha = image.getchannel("A")
        rgb = image.convert("RGB")
        rgb = rgb.filter(ImageFilter.MedianFilter(size=3))
        rgb = ImageEnhance.Contrast(rgb).enhance(1.04)
        rgb = ImageEnhance.Color(rgb).enhance(1.03)
        rgb = ImageEnhance.Sharpness(rgb).enhance(1.25)
        if scale in (2, 4):
            rgb = rgb.resize((rgb.width * scale, rgb.height * scale), Image.Resampling.LANCZOS)
            rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.5, percent=115, threshold=3))
            alpha = alpha.resize(rgb.size, Image.Resampling.LANCZOS)
        rgb.putalpha(alpha)
        return rgb
    image = image.filter(ImageFilter.MedianFilter(size=3))
    image = ImageEnhance.Contrast(image).enhance(1.04)
    image = ImageEnhance.Color(image).enhance(1.03)
    image = ImageEnhance.Sharpness(image).enhance(1.25)
    if scale in (2, 4):
        image = image.resize((image.width * scale, image.height * scale), Image.Resampling.LANCZOS)
        image = image.filter(ImageFilter.UnsharpMask(radius=1.5, percent=115, threshold=3))
    return image


def process_image(data: bytes, filename: str, background: str, enhancement: str) -> tuple[str, Path]:
    if background not in {"original", "transparent", "white"}:
        raise ValueError("اختيار الخلفية غير صحيح.")
    if enhancement not in {"off", "2x", "4x"}:
        raise ValueError("اختيار تحسين الجودة غير صحيح.")

    image = _load_image(data, filename)
    icc_profile = image.info.get("icc_profile")
    logger.info("Image loaded: %s | dimensions=%sx%s", filename, image.width, image.height)
    scale = 1 if enhancement == "off" else int(enhancement[0])
    if scale > 1 and image.width * image.height * scale * scale > MAX_OUTPUT_PIXELS:
        raise ValueError("الصورة كبيرة جدًا على هذا التكبير. اختر تكبيرًا أقل.")

    if background != "original":
        image = _remove_background(image)

    if scale > 1:
        image = _enhance(image, scale)
        logger.info("Enhancement completed: %s | new_dimensions=%sx%s", filename, image.width, image.height)

    if background == "white":
        white = Image.new("RGB", image.size, (255, 255, 255))
        white.paste(image, mask=image.getchannel("A"))
        image = white

    output_name = f"{_safe_stem(filename)}_{uuid4().hex[:8]}.png"
    output_path = OUTPUT_DIR / output_name
    image.save(output_path, "PNG", compress_level=PNG_COMPRESS_LEVEL, icc_profile=icc_profile)
    _save_thumbnail(image, output_path, icc_profile)
    logger.info("PNG saved: %s", output_path)
    return output_name, output_path


def _safe_stem(filename: str) -> str:
    stem = re.sub(r"[^\w\-]+", "_", Path(filename).stem).strip("_")
    # Limit by bytes too: Arabic names take two bytes per character.
    return stem.encode("utf-8")[:120].decode("utf-8", "ignore") or "image"


def thumbnail_path(output_path: Path) -> Path:
    return output_path.parent / "thumbs" / f"{output_path.stem}.webp"


def _save_thumbnail(image: Image.Image, output_path: Path, icc_profile: bytes | None) -> None:
    """Small preview so the browser does not decode full-size PNGs. Best effort."""
    try:
        target = thumbnail_path(output_path)
        target.parent.mkdir(exist_ok=True)
        ratio = min(1.0, THUMB_SIZE[0] / image.width, THUMB_SIZE[1] / image.height)
        size = (max(1, round(image.width * ratio)), max(1, round(image.height * ratio)))
        image.resize(size, Image.Resampling.BILINEAR, reducing_gap=2.0).save(
            target, "WEBP", quality=80, method=2, icc_profile=icc_profile
        )
    except (OSError, ValueError):
        logger.warning("Could not create thumbnail for %s", output_path.name, exc_info=True)


def download_name(output_name: str) -> str:
    return _UNIQUE_SUFFIX.sub("", output_name)


def create_zip(paths: list[Path]) -> tuple[str, Path]:
    zip_name = f"images_{uuid4().hex[:12]}.zip"
    zip_path = OUTPUT_DIR / zip_name
    used: set[str] = set()
    # PNG is already compressed, so storing is much faster than deflating again.
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_STORED) as archive:
        for path in paths:
            name = download_name(path.name)
            stem, number = Path(name).stem, 2
            while name.casefold() in used:
                name = f"{stem} ({number}).png"
                number += 1
            used.add(name.casefold())
            archive.write(path, arcname=name)
    return zip_name, zip_path
