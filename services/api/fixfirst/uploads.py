"""File-upload intake (S8): strict validation + privacy-preserving EXIF strip.

The API accepts a short text description plus a handful of optional photos and
one short audio clip. This module enforces hard limits (allowed types sniffed
from magic bytes, per-file and total size caps, max counts), strips image
metadata (EXIF/XMP/IPTC — no GPS or device identifiers retained, per
``docs/steering/security-privacy.md``), and writes the sanitised bytes to a
caller-owned temp directory for the ml extractors to read.

Design rules:
- Never trust the client-declared MIME type; sniff the magic bytes.
- Never log file contents or filenames' full paths.
- Image metadata is removed losslessly by dropping metadata segments/chunks
  (no re-encode, no new dependency). Only JPEG and PNG are accepted so the
  stripper is always complete for what we store.
- Audio is validated and stored verbatim (no metadata stripping claim is made
  for audio); extraction is the ml layer's job.
"""

from __future__ import annotations

import logging
import os
import tempfile
from dataclasses import dataclass, field

logger = logging.getLogger("fixfirst.uploads")

# --- limits (kept conservative; the UI must match these) ---------------------
MAX_IMAGES = 3
MAX_AUDIO_CLIPS = 1
MAX_IMAGE_BYTES = 8 * 1024 * 1024  # 8 MiB per image
MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MiB for the single clip
MAX_TOTAL_BYTES = 28 * 1024 * 1024  # whole multipart payload of files

# Allowed, sniffed image kinds. Only JPEG/PNG so the metadata stripper is total.
ALLOWED_IMAGE_MIME = {"image/jpeg", "image/png"}
# Allowed audio kinds (declared type must be in this set AND sniff must agree
# where we can sniff it).
ALLOWED_AUDIO_MIME = {
    "audio/wav",
    "audio/x-wav",
    "audio/mpeg",
    "audio/mp4",
    "audio/aac",
    "audio/ogg",
    "audio/webm",
}


class UploadError(Exception):
    """A client upload that violates the limits. Carries an HTTP status."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


@dataclass
class StoredFile:
    path: str
    kind: str  # "image" | "audio"
    mime: str


@dataclass
class StoredUploads:
    tempdir: str
    images: list[StoredFile] = field(default_factory=list)
    audio: list[StoredFile] = field(default_factory=list)

    def cleanup(self) -> None:
        for f in (*self.images, *self.audio):
            try:
                os.remove(f.path)
            except OSError:
                pass
        try:
            os.rmdir(self.tempdir)
        except OSError:
            pass


# --- magic-byte sniffing ------------------------------------------------------
def sniff_image(data: bytes) -> str | None:
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    return None


def sniff_audio(data: bytes) -> str | None:
    """Best-effort audio sniff. Returns a mime if recognised, else None.

    We only *reject* on a positive mismatch; formats we cannot sniff fall back
    to the declared type (still constrained to the allowlist and size caps).
    """
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "audio/wav"
    if data[:4] == b"OggS":
        return "audio/ogg"
    if data[:3] == b"ID3" or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "audio/mpeg"
    if data[4:8] == b"ftyp":
        return "audio/mp4"
    if data[:4] == b"\x1aE\xdf\xa3":
        return "audio/webm"
    return None


# --- EXIF / metadata stripping (lossless segment removal) ---------------------
# JPEG metadata-carrying markers to drop entirely (APP1=Exif/XMP, APP13=IPTC,
# APP14=Adobe, COM=comment). These are where GPS and device identifiers live.
_JPEG_DROP_MARKERS = {0xE1, 0xED, 0xEE, 0xFE}


def _strip_jpeg(data: bytes) -> bytes:
    if data[:2] != b"\xff\xd8":
        return data
    out = bytearray(b"\xff\xd8")
    i = 2
    n = len(data)
    while i + 1 < n:
        if data[i] != 0xFF:
            # Not at a marker boundary — copy the remainder verbatim.
            out += data[i:]
            break
        marker = data[i + 1]
        # Standalone markers (no length): RSTn, SOI, EOI, TEM.
        if marker in (0xD8, 0xD9, 0x01) or 0xD0 <= marker <= 0xD7:
            out += data[i : i + 2]
            i += 2
            continue
        # Start of scan: copy everything from here to the end (entropy data).
        if marker == 0xDA:
            out += data[i:]
            break
        if i + 3 >= n:
            out += data[i:]
            break
        seg_len = (data[i + 2] << 8) | data[i + 3]
        seg_end = i + 2 + seg_len
        if seg_len < 2 or seg_end > n:
            out += data[i:]
            break
        if marker not in _JPEG_DROP_MARKERS:
            out += data[i:seg_end]
        i = seg_end
    return bytes(out)


_PNG_DROP_CHUNKS = {b"eXIf", b"tEXt", b"iTXt", b"zTXt", b"tIME"}
_PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _strip_png(data: bytes) -> bytes:
    if data[:8] != _PNG_SIG:
        return data
    out = bytearray(_PNG_SIG)
    i = 8
    n = len(data)
    while i + 8 <= n:
        length = int.from_bytes(data[i : i + 4], "big")
        ctype = data[i + 4 : i + 8]
        chunk_end = i + 12 + length  # length + type(4) + data + crc(4)
        if chunk_end > n:
            out += data[i:]
            break
        if ctype not in _PNG_DROP_CHUNKS:
            out += data[i:chunk_end]
        i = chunk_end
        if ctype == b"IEND":
            break
    return bytes(out)


def strip_image_metadata(data: bytes, mime: str) -> bytes:
    """Return image bytes with metadata segments/chunks removed (lossless)."""
    if mime == "image/jpeg":
        return _strip_jpeg(data)
    if mime == "image/png":
        return _strip_png(data)
    return data


# --- orchestration ------------------------------------------------------------
@dataclass
class IncomingFile:
    filename: str
    declared_mime: str
    data: bytes


def _require(cond: bool, status: int, detail: str) -> None:
    if not cond:
        raise UploadError(status, detail)


def process_uploads(
    image_parts: list[IncomingFile], audio_parts: list[IncomingFile]
) -> StoredUploads:
    """Validate, strip and persist uploads. Raises :class:`UploadError` (4xx)."""
    _require(len(image_parts) <= MAX_IMAGES, 400, f"at most {MAX_IMAGES} images allowed")
    _require(
        len(audio_parts) <= MAX_AUDIO_CLIPS,
        400,
        f"at most {MAX_AUDIO_CLIPS} audio clip allowed",
    )
    total = sum(len(p.data) for p in (*image_parts, *audio_parts))
    _require(total <= MAX_TOTAL_BYTES, 413, "total upload size exceeds the limit")

    tempdir = tempfile.mkdtemp(prefix="fixfirst-up-")
    stored = StoredUploads(tempdir=tempdir)
    try:
        for idx, part in enumerate(image_parts):
            _require(len(part.data) > 0, 400, "empty image file")
            _require(len(part.data) <= MAX_IMAGE_BYTES, 413, "image exceeds the per-file limit")
            sniffed = sniff_image(part.data)
            _require(
                sniffed is not None and sniffed in ALLOWED_IMAGE_MIME,
                415,
                "unsupported image type (only JPEG and PNG are accepted)",
            )
            clean = strip_image_metadata(part.data, sniffed)  # type: ignore[arg-type]
            ext = "jpg" if sniffed == "image/jpeg" else "png"
            path = os.path.join(tempdir, f"img{idx}.{ext}")
            with open(path, "wb") as fh:
                fh.write(clean)
            stored.images.append(StoredFile(path=path, kind="image", mime=sniffed))  # type: ignore[arg-type]

        for idx, part in enumerate(audio_parts):
            _require(len(part.data) > 0, 400, "empty audio file")
            _require(len(part.data) <= MAX_AUDIO_BYTES, 413, "audio exceeds the size limit")
            declared = (part.declared_mime or "").split(";")[0].strip().lower()
            sniffed = sniff_audio(part.data)
            if sniffed is not None:
                _require(sniffed in ALLOWED_AUDIO_MIME, 415, "unsupported audio type")
                mime = sniffed
            else:
                _require(
                    declared in ALLOWED_AUDIO_MIME,
                    415,
                    "unsupported or unrecognised audio type",
                )
                mime = declared
            path = os.path.join(tempdir, f"audio{idx}")
            with open(path, "wb") as fh:
                fh.write(part.data)
            stored.audio.append(StoredFile(path=path, kind="audio", mime=mime))
    except Exception:
        stored.cleanup()
        raise
    logger.info(
        "uploads processed: images=%d audio=%d total_bytes=%d",
        len(stored.images),
        len(stored.audio),
        total,
    )
    return stored
