"""Upload validation + privacy (EXIF strip) tests for the file-upload intake."""

from __future__ import annotations

import os
import struct
import zlib

import pytest
from fixfirst.uploads import (
    MAX_IMAGE_BYTES,
    IncomingFile,
    UploadError,
    process_uploads,
    sniff_image,
    strip_image_metadata,
)


# --- fixtures: crafted images carrying metadata ------------------------------
def _jpeg_with_exif() -> bytes:
    exif = b"Exif\x00\x00" + b"GPS_SECRET_51.5074,-0.1278"
    app1 = b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif
    jfif = b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    app0 = b"\xff\xe0" + struct.pack(">H", len(jfif) + 2) + jfif
    comment = b"camera-owner-name"
    com = b"\xff\xfe" + struct.pack(">H", len(comment) + 2) + comment
    return b"\xff\xd8" + app1 + app0 + com + b"\xff\xd9"


def _png_with_meta() -> bytes:
    def chunk(ctype: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + ctype
            + data
            + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
        )

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = chunk(b"IHDR", b"\x00" * 13)
    text = chunk(b"tEXt", b"Comment\x00secret-location-data")
    exif = chunk(b"eXIf", b"GPS_SECRET_payload")
    idat = chunk(b"IDAT", b"\x00")
    iend = chunk(b"IEND", b"")
    return sig + ihdr + text + exif + idat + iend


# --- EXIF / metadata stripping -----------------------------------------------
def test_jpeg_strip_removes_exif_and_gps_keeps_image() -> None:
    raw = _jpeg_with_exif()
    assert b"GPS_SECRET" in raw and b"Exif" in raw  # present before
    clean = strip_image_metadata(raw, "image/jpeg")
    assert b"GPS_SECRET" not in clean
    assert b"Exif" not in clean
    assert b"camera-owner-name" not in clean  # COM dropped too
    assert b"JFIF" in clean  # structural APP0 preserved
    assert clean[:2] == b"\xff\xd8" and clean[-2:] == b"\xff\xd9"


def test_png_strip_removes_text_and_exif_chunks() -> None:
    raw = _png_with_meta()
    assert b"secret-location-data" in raw and b"GPS_SECRET" in raw
    clean = strip_image_metadata(raw, "image/png")
    assert b"secret-location-data" not in clean
    assert b"GPS_SECRET" not in clean
    assert clean[:8] == b"\x89PNG\r\n\x1a\n"
    assert b"IHDR" in clean and b"IDAT" in clean and b"IEND" in clean


def test_sniff_rejects_spoofed_type() -> None:
    assert sniff_image(_jpeg_with_exif()) == "image/jpeg"
    assert sniff_image(_png_with_meta()) == "image/png"
    assert sniff_image(b"GIF89a....") is None


# --- limits + persistence -----------------------------------------------------
def test_process_uploads_stores_stripped_image_and_cleans_up() -> None:
    raw = _jpeg_with_exif()
    stored = process_uploads([IncomingFile("p.jpg", "image/jpeg", raw)], [])
    try:
        assert len(stored.images) == 1
        with open(stored.images[0].path, "rb") as fh:
            on_disk = fh.read()
        assert b"GPS_SECRET" not in on_disk  # what we persist is already clean
    finally:
        path = stored.images[0].path
        stored.cleanup()
        assert not os.path.exists(path)


def test_reject_unsupported_image_type() -> None:
    with pytest.raises(UploadError) as e:
        process_uploads([IncomingFile("x.gif", "image/gif", b"GIF89a" + b"\x00" * 20)], [])
    assert e.value.status_code == 415


def test_reject_oversized_image() -> None:
    big = b"\xff\xd8\xff" + b"\x00" * (MAX_IMAGE_BYTES + 10) + b"\xff\xd9"
    with pytest.raises(UploadError) as e:
        process_uploads([IncomingFile("big.jpg", "image/jpeg", big)], [])
    assert e.value.status_code == 413


def test_reject_too_many_images() -> None:
    raw = _jpeg_with_exif()
    parts = [IncomingFile(f"p{i}.jpg", "image/jpeg", raw) for i in range(4)]
    with pytest.raises(UploadError) as e:
        process_uploads(parts, [])
    assert e.value.status_code == 400


def test_reject_too_many_audio_clips() -> None:
    wav = b"RIFF" + b"\x00\x00\x00\x00" + b"WAVE" + b"\x00" * 16
    parts = [IncomingFile(f"a{i}.wav", "audio/wav", wav) for i in range(2)]
    with pytest.raises(UploadError) as e:
        process_uploads([], parts)
    assert e.value.status_code == 400
