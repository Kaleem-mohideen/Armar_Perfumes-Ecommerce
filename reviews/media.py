"""
Validation & processing for customer photos / videos attached to reviews.

Never trust the browser: the file *content* is sniffed (magic bytes), images
are fully decoded by Pillow and re-encoded (which also strips EXIF/GPS
metadata), and MP4/MOV durations are read from the container header.
"""
import io
import os
import struct
import uuid

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.template.defaultfilters import filesizeformat
from django.utils.translation import gettext as _
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_FILES = 5
MAX_VIDEOS = 1
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_VIDEO_BYTES = 40 * 1024 * 1024
MAX_VIDEO_SECONDS = 60
MIN_IMAGE_SIDE = 200
MAX_IMAGE_PIXELS = 40_000_000  # refuse "decompression bombs"
IMAGE_MAX_SIDE = 1600
THUMB_SIDE = 480
# Whole request cap, checked before Django parses the upload (photos + one video + form fields).
MAX_REQUEST_BYTES = MAX_FILES * MAX_IMAGE_BYTES + MAX_VIDEO_BYTES

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm"}
ACCEPT_ATTR = "image/jpeg,image/png,image/webp,video/mp4,video/quicktime,video/webm"


def sniff(head):
    """Return ("image"|"video", format) from the first bytes of a file, or (None, None)."""
    if head.startswith(b"\xff\xd8\xff"):
        return "image", "jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image", "png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image", "webp"
    if head[4:8] == b"ftyp":
        return "video", "mov" if head[8:10] == b"qt" else "mp4"
    if head.startswith(b"\x1a\x45\xdf\xa3"):
        return "video", "webm"
    return None, None


def _read_head(upload, n=32):
    upload.seek(0)
    head = upload.read(n)
    upload.seek(0)
    return head


def mp4_duration(upload):
    """Seconds from the ``moov/mvhd`` box of an MP4/MOV file, or None if it can't be read."""
    def boxes(start, end):
        pos = start
        while pos + 8 <= end:
            upload.seek(pos)
            header = upload.read(8)
            if len(header) < 8:
                return
            size, kind = struct.unpack(">I4s", header)
            offset = 8
            if size == 1:  # 64-bit size
                size = struct.unpack(">Q", upload.read(8))[0]
                offset = 16
            elif size == 0:  # box runs to end of file
                size = end - pos
            if size < offset:
                return
            yield kind, pos + offset, pos + size
            pos += size

    try:
        upload.seek(0, os.SEEK_END)
        total = upload.tell()
        for kind, body, end in boxes(0, total):
            if kind != b"moov":
                continue
            for inner, inner_body, _end in boxes(body, end):
                if inner != b"mvhd":
                    continue
                upload.seek(inner_body)
                version = upload.read(1)[0]
                upload.read(3)  # flags
                if version == 1:
                    upload.read(16)
                    timescale, duration = struct.unpack(">IQ", upload.read(12))
                else:
                    upload.read(8)
                    timescale, duration = struct.unpack(">II", upload.read(8))
                return duration / timescale if timescale else None
    except (struct.error, IndexError, OSError):
        return None
    finally:
        upload.seek(0)
    return None


def validate_upload(upload):
    """Return "image" or "video" for a valid upload, else raise ValidationError with a friendly message."""
    name = os.path.basename(upload.name or "file")
    ext = os.path.splitext(name)[1].lower()
    kind, fmt = sniff(_read_head(upload))
    if kind is None or (ext not in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS):
        raise ValidationError(
            _("“%(name)s” isn't a supported file. Use JPG, PNG or WEBP photos, or an MP4, MOV or WEBM video.")
            % {"name": name}, code="file_type")
    if (kind == "image") != (ext in IMAGE_EXTENSIONS):
        raise ValidationError(_("“%(name)s” doesn't match its file extension.") % {"name": name}, code="file_mismatch")

    if kind == "image":
        if upload.size > MAX_IMAGE_BYTES:
            raise ValidationError(_("“%(name)s” is too large (%(size)s). Photos can be up to %(max)s.") % {
                "name": name, "size": filesizeformat(upload.size), "max": filesizeformat(MAX_IMAGE_BYTES)},
                code="file_size")
        try:
            with Image.open(upload) as img:
                width, height = img.size
                if width * height > MAX_IMAGE_PIXELS:
                    raise ValidationError(_("“%(name)s” has too many pixels.") % {"name": name}, code="pixels")
                img.verify()  # detects truncated / corrupt files
        except ValidationError:
            raise
        except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
            raise ValidationError(_("“%(name)s” looks damaged and couldn't be opened.") % {"name": name},
                                  code="corrupt")
        finally:
            upload.seek(0)
        if min(width, height) < MIN_IMAGE_SIDE:
            raise ValidationError(_("“%(name)s” is too small — photos need to be at least %(px)s px on each side.")
                                  % {"name": name, "px": MIN_IMAGE_SIDE}, code="too_small")
        return "image"

    if upload.size > MAX_VIDEO_BYTES:
        raise ValidationError(_("“%(name)s” is too large (%(size)s). Videos can be up to %(max)s.") % {
            "name": name, "size": filesizeformat(upload.size), "max": filesizeformat(MAX_VIDEO_BYTES)},
            code="file_size")
    if fmt in ("mp4", "mov"):
        seconds = mp4_duration(upload)
        if seconds is None:
            raise ValidationError(_("“%(name)s” couldn't be read — please export it again as MP4.") % {"name": name},
                                  code="corrupt")
        if seconds > MAX_VIDEO_SECONDS:
            raise ValidationError(_("“%(name)s” is %(s)d seconds long. Please keep videos under %(max)d seconds.")
                                  % {"name": name, "s": round(seconds), "max": MAX_VIDEO_SECONDS}, code="duration")
    return "video"


def process_image(upload):
    """Re-encode to WEBP (max 1600 px) + a 480 px thumbnail. Strips all metadata. Returns (file, thumb, w, h)."""
    upload.seek(0)
    with Image.open(upload) as img:
        img = ImageOps.exif_transpose(img)  # respect phone orientation before metadata is dropped
        img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
        if img.mode == "RGBA":
            backdrop = Image.new("RGB", img.size, (250, 246, 238))
            backdrop.paste(img, mask=img.split()[-1])
            img = backdrop
        img.thumbnail((IMAGE_MAX_SIDE, IMAGE_MAX_SIDE), Image.LANCZOS)
        full = io.BytesIO()
        img.save(full, "WEBP", quality=84, method=4)
        width, height = img.size
        thumb_img = ImageOps.fit(img, (THUMB_SIDE, THUMB_SIDE), Image.LANCZOS)
        thumb = io.BytesIO()
        thumb_img.save(thumb, "WEBP", quality=80, method=4)
    stem = uuid.uuid4().hex
    return ContentFile(full.getvalue(), f"{stem}.webp"), ContentFile(thumb.getvalue(), f"{stem}-thumb.webp"), width, height


def video_filename(upload):
    kind, fmt = sniff(_read_head(upload))
    ext = {"mp4": ".mp4", "mov": ".mov", "webm": ".webm"}.get(fmt, ".mp4")
    return f"{uuid.uuid4().hex}{ext}"
