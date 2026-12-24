# FixFirst test media package

A small, **licence-clean** package of photos and audio clips that exercises the
real FixFirst media pipeline end to end: upload → EXIF strip → ml extractors →
flags → deterministic safety gate → findings in the report.

Every file is **generated locally** (`generate_media.py`) — no downloads, no real
people, no copyright/privacy questions. Each file is crafted to trip a specific
branch of the real extractors (`ml/vision/photo.py`, `ml/audio/features.py`), so
the package is a deterministic regression check, not a random sample.

## Contents

### Photos (`photos/`)
| File | Designed to trigger |
|---|---|
| `01_clear_detail.jpg` | nothing — clean, mid-brightness, textured (healthy) |
| `02_blurry.jpg` | `image_blurry` (low Laplacian variance) |
| `03_dark.jpg` | `image_too_dark` (+ `image_blurry`) |
| `04_exif_meta.jpg` | carries camera EXIF → demonstrates the privacy strip |
| `05_label.png` | PNG path + text-chunk metadata strip |

Note: hazard flags (`scorch_marks`, `exposed_wiring`, …) require the optional
vision backend, which is **off by default** (a false hazard flag would wrongly
escalate). So synthetic photos only produce non-escalating *quality* flags; the
hazard-escalation path is tested via the documented flag input in part 3.

### Audio (`audio/`)
| File | Designed to trigger | Gate effect |
|---|---|---|
| `01_normal_hum.wav` | nothing (healthy motor hum) | — |
| `02_grinding.wav` | `grinding` | CHECK_FIRST |
| `03_buzzing.wav` | `buzzing` | CHECK_FIRST |
| `04_rattling.wav` | `rattling` | CHECK_FIRST |
| `05_silent.wav` | `silent` (informational) | — |

## How to run

```bash
# 1. (re)generate the media
.venv/bin/python test_media_package/generate_media.py

# 2. start the API (separate terminal)
PYTHONPATH=services/api .venv/bin/uvicorn fixfirst.main:app --port 8000

# 3. drive the media through the pipeline and write results.md / results.json
.venv/bin/python test_media_package/run_pipeline_test.py
```

`run_pipeline_test.py` checks three things:
1. **Privacy** — EXIF present in a source image is gone after the service's
   upload sanitiser.
2. **Media pipeline** — text + photo + audio posted as `multipart/form-data`;
   records verdict, mode, evidence flags, outcome and sample size.
3. **Hazard escalation** — an injected `scorch_marks` flag escalates to
   `DO_NOT_DIY` with all DIY steps suppressed.

Latest run: see `results.md` (all cases pass; EXIF 5 tags → 0; grinding/buzzing/
rattling each → CHECK_FIRST via rule `amb_unusual_noise`; hazard → DO_NOT_DIY).

## Using real-world samples instead

The pipeline accepts any JPEG/PNG (≤8 MiB, ≤3) and audio clip (≤10 MiB, ≤30 s).
If you want genuine fault recordings rather than synthetic ones, these open
sources are good starting points — **check each licence on its own page before
use**, and never commit real media into this repo:

- **Brushless DC motor sound dataset** (Mendeley Data) — 10 s clips labelled
  healthy / propeller fault / bearing fault; closest to real grinding/buzzing.
- **MIMII** — malfunctioning industrial machine sounds (valves, pumps, fans).
- **ToyADMOS** (NTT, Zenodo 3351307) — machine-condition sounds (has a LICENSE.pdf).
- **University of Ottawa motor vibration & acoustic fault dataset** (Data in
  Brief, 2024) — bearing/winding faults.
- Appliance **photos**: Wikimedia Commons (filter by CC licence).

Sources consulted: Mendeley brushless-DC motor sound dataset; MIMII; ToyADMOS
(Zenodo record 3351307); University of Ottawa motor fault dataset (Data in Brief,
Apr 2024). Verify licences before redistributing any of them.
