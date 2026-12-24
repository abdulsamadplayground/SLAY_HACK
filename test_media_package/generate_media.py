"""Generate a synthetic-but-targeted FixFirst test media package.

Each file is crafted to exercise a specific branch of the real extractors:

Photos (ml/vision/photo.py quality flags: dark<=32 luma, bright>=232, blur var<12):
  01_clear_detail.jpg  -> textured, mid-brightness  -> no quality flags (healthy)
  02_blurry.jpg        -> smooth/flat               -> image_blurry
  03_dark.jpg          -> very dark                 -> image_too_dark (+ blurry)
  04_exif_gps.jpg      -> carries EXIF incl. GPS     -> privacy strip demo
  05_label.png         -> PNG path                   -> metadata-strip demo

Audio (ml/audio/features.py: buzzing/grinding/rattling -> CHECK_FIRST; silent info):
  01_normal_hum.wav -> two mid tones         -> no flags (healthy motor)
  02_grinding.wav   -> broadband noise       -> grinding
  03_buzzing.wav    -> low 120 Hz tone       -> buzzing
  04_rattling.wav   -> repetitive thumps      -> rattling
  05_silent.wav     -> near silence          -> silent

Everything here is generated locally: no real people, no downloads, licence-clean.
Run:  .venv/bin/python test_media_package/generate_media.py
"""

from __future__ import annotations

import pathlib

import numpy as np
import soundfile as sf
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent
PHOTOS = ROOT / "photos"
AUDIO = ROOT / "audio"
PHOTOS.mkdir(parents=True, exist_ok=True)
AUDIO.mkdir(parents=True, exist_ok=True)

SR = 22050
RNG = np.random.default_rng(42)


def _norm(x: np.ndarray, peak: float = 0.3) -> np.ndarray:
    m = float(np.max(np.abs(x))) or 1.0
    return (x / m * peak).astype(np.float32)


# ---------------------------------------------------------------- photos
def make_photos() -> None:
    # 01 textured, mid-brightness -> high Laplacian variance -> NOT blurry
    detail = RNG.integers(60, 200, size=(256, 256, 3), dtype=np.uint8)
    Image.fromarray(detail, "RGB").save(PHOTOS / "01_clear_detail.jpg", quality=92)

    # 02 smooth gradient -> low Laplacian variance -> image_blurry
    grad = np.tile(np.linspace(90, 160, 256, dtype=np.uint8), (256, 1))
    blurry = np.stack([grad, grad, grad], axis=-1)
    Image.fromarray(blurry, "RGB").save(PHOTOS / "02_blurry.jpg", quality=92)

    # 03 very dark flat -> image_too_dark (+ blurry)
    dark = np.full((256, 256, 3), 12, dtype=np.uint8)
    Image.fromarray(dark, "RGB").save(PHOTOS / "03_dark.jpg", quality=92)

    # 04 textured + camera EXIF -> privacy strip demonstration. (We embed
    # standard EXIF tags; the stripper drops the whole APP1 segment, so any GPS
    # a real phone would add goes with it.)
    exif = Image.Exif()
    exif[0x010F] = "FixFirstTest"              # Make
    exif[0x0110] = "SyntheticCam 1.0"          # Model
    exif[0x0132] = "2026:12:21 10:00:00"       # DateTime
    exif[0x010E] = "device label — strip me"   # ImageDescription
    exif[0x0131] = "FixFirstGen/1.0"           # Software
    img4 = Image.fromarray(RNG.integers(60, 200, size=(256, 256, 3), dtype=np.uint8), "RGB")
    img4.save(PHOTOS / "04_exif_meta.jpg", quality=92, exif=exif)

    # 05 PNG with text metadata -> metadata-strip demo on the PNG path
    from PIL import PngImagePlugin

    meta = PngImagePlugin.PngInfo()
    meta.add_text("Comment", "device label photo — should be stripped")
    meta.add_text("Author", "FixFirstTest")
    png = Image.fromarray(RNG.integers(60, 200, size=(200, 200, 3), dtype=np.uint8), "RGB")
    png.save(PHOTOS / "05_label.png", pnginfo=meta)


# ---------------------------------------------------------------- audio
def make_audio() -> None:
    t = np.linspace(0, 3.0, int(SR * 3.0), endpoint=False)

    # 01 healthy hum: two mid tones -> centroid > 900 Hz, not noise -> no flags
    hum = np.sin(2 * np.pi * 800 * t) + 0.7 * np.sin(2 * np.pi * 1800 * t)
    sf.write(AUDIO / "01_normal_hum.wav", _norm(hum), SR)

    # 02 grinding: broadband white noise -> high flatness + high ZCR
    grind = RNG.standard_normal(t.shape)
    sf.write(AUDIO / "02_grinding.wav", _norm(grind), SR)

    # 03 buzzing: low 120 Hz tonal hum -> low flatness + low centroid
    buzz = np.sin(2 * np.pi * 120 * t) + 0.3 * np.sin(2 * np.pi * 240 * t)
    sf.write(AUDIO / "03_buzzing.wav", _norm(buzz), SR)

    # 04 rattling: repetitive damped low thumps at 6 Hz -> onsets>=3/s, high flux
    rattle = np.zeros_like(t)
    period = SR // 6
    for start in range(0, len(t), period):
        n = min(int(SR * 0.04), len(t) - start)
        env = np.exp(-np.linspace(0, 8, n))
        rattle[start:start + n] += env * np.sin(2 * np.pi * 180 * np.arange(n) / SR)
    sf.write(AUDIO / "04_rattling.wav", _norm(rattle, 0.5), SR)

    # 05 silent: tiny noise floor -> rms below silence threshold
    silent = RNG.standard_normal(t.shape) * 0.0008
    sf.write(AUDIO / "05_silent.wav", silent.astype(np.float32), SR)


if __name__ == "__main__":
    make_photos()
    make_audio()
    print(f"photos -> {PHOTOS}")
    print(f"audio  -> {AUDIO}")
    for p in sorted(PHOTOS.iterdir()):
        print("  ", p.name, p.stat().st_size, "B")
    for p in sorted(AUDIO.iterdir()):
        print("  ", p.name, p.stat().st_size, "B")
