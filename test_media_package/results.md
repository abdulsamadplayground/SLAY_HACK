# FixFirst test-media pipeline results

## 1. Privacy / EXIF strip
- Source EXIF tags: **5** → sanitised: **0** — ✅ stripped

## 2. Media pipeline (multipart upload → analysis → findings)

| Case | Photo | Audio | Verdict | Mode | Outcome (n) | Steps | Photo note | Audio flags | Result |
|---|---|---|---|---|---|---|---|---|---|
| clear photo + healthy hum | 01_clear_detail.jpg | 01_normal_hum.wav | SAFE_TO_TRY | template | similar_cases (20) | 6 | no safety-relevant features detected | — | ✅ |
| blurry photo + grinding audio | 02_blurry.jpg | 02_grinding.wav | CHECK_FIRST | template | model (20) | 6 | image_blurry | — | ✅ |
| dark photo + buzzing audio | 03_dark.jpg | 03_buzzing.wav | CHECK_FIRST | template | model (20) | 6 | image_too_dark, image_blurry | — | ✅ |
| rattling audio only | — | 04_rattling.wav | CHECK_FIRST | template | model (20) | 6 | — | — | ✅ |
| silent audio + png label | 05_label.png | 05_silent.wav | SAFE_TO_TRY | template | model (20) | 6 | no safety-relevant features detected | — | ✅ |

## 3. Hazard escalation (deterministic safety gate)
- Injected photo flag `scorch_marks` → verdict **DO_NOT_DIY**, safe steps **0** — ✅ escalated, steps suppressed

**Overall: ✅ ALL PASS**
