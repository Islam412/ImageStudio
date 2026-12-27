from io import BytesIO
from PIL import Image
import pytest

from app.services.image_processor import process_image


def make_png():
    image = Image.new("RGB", (20, 12), (200, 30, 20))
    stream = BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


def test_original_conversion_creates_png(tmp_path, monkeypatch):
    import app.services.image_processor as processor
    monkeypatch.setattr(processor, "OUTPUT_DIR", tmp_path)
    name, path = process_image(make_png(), "sample.png", "original", "off")
    assert name.endswith(".png")
    assert path.exists()
    with Image.open(path) as result:
        assert result.format == "PNG"
        assert result.size == (20, 12)


def test_upscale_two_times(tmp_path, monkeypatch):
    import app.services.image_processor as processor
    monkeypatch.setattr(processor, "OUTPUT_DIR", tmp_path)
    _, path = process_image(make_png(), "sample.png", "original", "2x")
    with Image.open(path) as result:
        assert result.size == (40, 24)


def test_reject_unsupported_extension():
    with pytest.raises(ValueError):
        process_image(make_png(), "sample.exe", "original", "off")


def test_palette_transparency_is_kept(tmp_path, monkeypatch):
    import app.services.image_processor as processor
    monkeypatch.setattr(processor, "OUTPUT_DIR", tmp_path)
    image = Image.new("P", (8, 8), 0)
    stream = BytesIO()
    image.save(stream, format="PNG", transparency=0)
    _, path = process_image(stream.getvalue(), "logo.png", "original", "off")
    with Image.open(path) as result:
        assert result.convert("RGBA").getpixel((0, 0))[3] == 0


def test_zip_uses_original_names_without_collisions(tmp_path, monkeypatch):
    import zipfile
    import app.services.image_processor as processor
    monkeypatch.setattr(processor, "OUTPUT_DIR", tmp_path)
    paths = [process_image(make_png(), "منتج.png", "original", "off")[1] for _ in range(2)]
    _, zip_path = processor.create_zip(paths)
    with zipfile.ZipFile(zip_path) as archive:
        assert archive.namelist() == ["منتج.png", "منتج (2).png"]
