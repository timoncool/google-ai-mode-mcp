"""Only the trusted stdio client opens paths. The relay never receives them."""
import asyncio
import io
import os
from pathlib import Path

MAX_IMAGES = 10
MAX_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 32_000_000
FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}


def _read_image(value: str) -> bytes:
    from PIL import Image, ImageOps

    path = Path(value)
    if not path.is_absolute() or path.drive.startswith(("\\", "/")) or value.startswith(("//", "\\")):
        raise ValueError("provide an absolute local path, not a URL or network share")
    fmt = FORMATS.get(path.suffix.lower())
    if not fmt or ":" in value[len(path.drive):] or "\x00" in value:
        raise ValueError("expected a PNG, JPEG or WebP path")
    try:
        if not path.is_file() or path.is_symlink() or path.resolve() != Path(os.path.abspath(path)):
            raise ValueError("expected a regular local file without symbolic links")
        if not 0 < path.stat().st_size <= MAX_BYTES:
            raise ValueError("file is empty or exceeds 20 MiB")
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("file exceeds 20 MiB")
        with Image.open(io.BytesIO(raw), formats=[fmt]) as image:
            if image.width * image.height > MAX_PIXELS or getattr(image, "is_animated", False):
                raise ValueError("expected one still image up to 32 megapixels")
            # Decode all pixels, respect orientation, discard metadata and trailing data.
            pixels = ImageOps.exif_transpose(image).convert("RGBA" if image.has_transparency_data else "RGB")
            pixels.info.clear()
            output = io.BytesIO()
            pixels.save(output, "PNG", compress_level=2)
            if output.tell() > MAX_BYTES:
                raise ValueError("lossless PNG exceeds 20 MiB; crop or resize the screenshot")
            return output.getvalue()
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("unreadable image or content does not match the file extension") from exc


async def prepare_images(paths: list[str]) -> list[bytes]:
    if len(paths) > MAX_IMAGES:
        raise ValueError("Google AI Mode accepts up to 10 images per turn; use follow_up for the rest")
    async def decode(index, value):
        try:
            return await asyncio.to_thread(_read_image, value)
        except ValueError as exc:
            raise ValueError(f"image {index}: {exc}") from exc

    # Pillow decodes/encodes in native code. Share asyncio's thread pool across
    # questions and preserve the caller's order even if a small image wins.
    return await asyncio.gather(*(decode(i, path) for i, path in enumerate(paths, 1)))
