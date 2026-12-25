"""Drive the generated test media through the FixFirst pipeline and report.

Three parts:
  1. Privacy check  — EXIF present in the source image is gone after the
     service's upload sanitiser (fixfirst.uploads.process_uploads).
  2. Media pipeline — POST text + photo + audio as multipart/form-data to the
     live API and record verdict / mode / evidence flags / outcome.
  3. Escalation     — a JSON case injecting a hazard photo flag (scorch_marks)
     shows the deterministic gate escalating to DO_NOT_DIY and dropping steps.
     (Synthetic photos can't trigger hazard CV flags — that backend is optional
     and off — so we exercise the documented flag path directly.)

Requires the API running:  PYTHONPATH=services/api .venv/bin/uvicorn fixfirst.main:app --port 8000
Run:  .venv/bin/python test_media_package/run_pipeline_test.py
Writes results.json and results.md next to this file.
"""

from __future__ import annotations

import json
import pathlib
import sys

import httpx

ROOT = pathlib.Path(__file__).resolve().parent
REPO = ROOT.parent
PHOTOS = ROOT / "photos"
AUDIO = ROOT / "audio"
API = "http://localhost:8000"

sys.path.insert(0, str(REPO / "services" / "api"))


def privacy_check() -> dict:
    """EXIF in the source is stripped by the service's sanitiser."""
    from fixfirst.uploads import IncomingFile, process_uploads
    from PIL import Image

    src = PHOTOS / "04_exif_meta.jpg"
    before = dict(Image.open(src).getexif())
    stored = process_uploads(
        [IncomingFile(src.name, "image/jpeg", src.read_bytes())], []
    )
    try:
        after = dict(Image.open(stored.images[0].path).getexif())
    finally:
        stored.cleanup()
    return {
        "source_exif_tags": len(before),
        "sanitised_exif_tags": len(after),
        "stripped": len(before) > 0 and len(after) == 0,
        "sample_before": {hex(k): str(v)[:40] for k, v in list(before.items())[:4]},
    }


def _post_multipart(text: str, category: str, photo: str | None, audio: str | None) -> dict:
    files = []
    if photo:
        files.append(("photo", (photo, (PHOTOS / photo).read_bytes(), "image/jpeg"
                      if photo.endswith(".jpg") else "image/png")))
    if audio:
        files.append(("audio", (audio, (AUDIO / audio).read_bytes(), "audio/wav")))
    data = {"category": category, "text": text}
    r = httpx.post(f"{API}/api/cases", data=data, files=files or None, timeout=60)
    r.raise_for_status()
    return r.json()


def _summ(report: dict) -> dict:
    ev = report.get("evidence") or {}
    return {
        "verdict": report.get("verdict"),
        "mode": report.get("mode"),
        "emergency": report.get("emergency"),
        "outcome_basis": (report.get("outcome") or {}).get("basis"),
        "sample_size": (report.get("outcome") or {}).get("sample_size"),
        "n_similar": len(report.get("similar_cases") or []),
        "n_safe_steps": len(report.get("safe_steps") or []),
        "photo_notes": [p.get("note") for p in (ev.get("photos") or [])],
        "audio": ev.get("audio"),
        "safety_rule_ids": report.get("safety_rule_ids"),
    }


# (label, text, category, photo, audio, expectations)
CASES = [
    ("clear photo + healthy hum",
     "Vacuum lost suction and the brush bar stopped spinning; no burning smell.",
     "vacuum_cleaner", "01_clear_detail.jpg", "01_normal_hum.wav",
     {"verdict": "SAFE_TO_TRY"}),
    ("blurry photo + grinding audio",
     "Drill makes a harsh grinding noise under load and smells warm.",
     "power_tool", "02_blurry.jpg", "02_grinding.wav",
     {"verdict_in": ["CHECK_FIRST", "DO_NOT_DIY"], "audio_flag": "grinding"}),
    ("dark photo + buzzing audio",
     "Kettle buzzes loudly and takes longer to boil than it used to.",
     "small_kitchen_appliance", "03_dark.jpg", "03_buzzing.wav",
     {"verdict_in": ["CHECK_FIRST", "DO_NOT_DIY"], "audio_flag": "buzzing"}),
    ("rattling audio only",
     "Vacuum rattles with a repetitive knocking sound when switched on.",
     "vacuum_cleaner", None, "04_rattling.wav",
     {"verdict_in": ["CHECK_FIRST", "DO_NOT_DIY"], "audio_flag": "rattling"}),
    ("silent audio + png label",
     "Food processor won't start; no sound at all when I press the button.",
     "small_kitchen_appliance", "05_label.png", "05_silent.wav",
     {}),
]


def escalation_check() -> dict:
    """A hazard photo flag must escalate to DO_NOT_DIY with no steps."""
    body = {
        "category": "power_tool",
        "text": "battery drill, it still runs fine",
        "photo_flags": ["scorch_marks"],
    }
    r = httpx.post(f"{API}/api/cases", json=body, timeout=60)
    r.raise_for_status()
    rep = r.json()
    return {
        "verdict": rep.get("verdict"),
        "n_safe_steps": len(rep.get("safe_steps") or []),
        "escalation": rep.get("escalation"),
        "passed": rep.get("verdict") == "DO_NOT_DIY" and not rep.get("safe_steps"),
    }


def main() -> int:
    results: dict = {"privacy": {}, "cases": [], "escalation": {}, "pass": True}

    print("== 1. Privacy / EXIF strip ==")
    results["privacy"] = privacy_check()
    ok = results["privacy"]["stripped"]
    results["pass"] &= ok
    print(f"   source tags={results['privacy']['source_exif_tags']} -> "
          f"sanitised={results['privacy']['sanitised_exif_tags']}  "
          f"{'PASS' if ok else 'FAIL'}")

    print("\n== 2. Media pipeline (multipart) ==")
    for label, text, cat, photo, audio, exp in CASES:
        rep = _post_multipart(text, cat, photo, audio)
        s = _summ(rep)
        checks = []
        if "verdict" in exp:
            checks.append(s["verdict"] == exp["verdict"])
        if "verdict_in" in exp:
            checks.append(s["verdict"] in exp["verdict_in"])
        if "audio_flag" in exp:
            checks.append(exp["audio_flag"] in str(s["audio"]))
        case_ok = all(checks) if checks else True
        results["pass"] &= case_ok
        results["cases"].append({"label": label, "photo": photo, "audio": audio,
                                 "expect": exp, "summary": s, "ok": case_ok})
        print(f"   [{'PASS' if case_ok else 'FAIL'}] {label}")
        print(f"        verdict={s['verdict']} mode={s['mode']} "
              f"outcome={s['outcome_basis']}(n={s['sample_size']}) "
              f"steps={s['n_safe_steps']}")
        print(f"        photo_notes={s['photo_notes']} audio={s['audio']}")
        print(f"        safety_rules={s['safety_rule_ids']}")

    print("\n== 3. Hazard escalation (deterministic gate) ==")
    results["escalation"] = escalation_check()
    e = results["escalation"]
    results["pass"] &= e["passed"]
    print(f"   scorch_marks -> verdict={e['verdict']} steps={e['n_safe_steps']} "
          f"{'PASS' if e['passed'] else 'FAIL'}")

    (ROOT / "results.json").write_text(json.dumps(results, indent=2))
    _write_md(results)
    print(f"\nOverall: {'ALL PASS' if results['pass'] else 'FAILURES PRESENT'}")
    print(f"Wrote {ROOT / 'results.json'} and {ROOT / 'results.md'}")
    return 0 if results["pass"] else 1


def _write_md(r: dict) -> None:
    lines = ["# FixFirst test-media pipeline results", ""]
    p = r["privacy"]
    lines += ["## 1. Privacy / EXIF strip",
              (f"- Source EXIF tags: **{p['source_exif_tags']}** → sanitised: "
               f"**{p['sanitised_exif_tags']}** — {'✅ stripped' if p['stripped'] else '❌ NOT stripped'}"),
              ""]
    lines += ["## 2. Media pipeline (multipart upload → analysis → findings)", "",
              "| Case | Photo | Audio | Verdict | Mode | Outcome (n) | Steps | Photo note | Audio flags | Result |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for c in r["cases"]:
        s = c["summary"]
        af = (s["audio"] or {}).get("audio_flags") if isinstance(s["audio"], dict) else s["audio"]
        lines.append(
            f"| {c['label']} | {c['photo'] or '—'} | {c['audio'] or '—'} | "
            f"{s['verdict']} | {s['mode']} | {s['outcome_basis']} ({s['sample_size']}) | "
            f"{s['n_safe_steps']} | {', '.join(s['photo_notes']) or '—'} | {af or '—'} | "
            f"{'✅' if c['ok'] else '❌'} |")
    e = r["escalation"]
    lines += ["", "## 3. Hazard escalation (deterministic safety gate)",
              (f"- Injected photo flag `scorch_marks` → verdict **{e['verdict']}**, "
               f"safe steps **{e['n_safe_steps']}** — {'✅ escalated, steps suppressed' if e['passed'] else '❌'}"),
              "", f"**Overall: {'✅ ALL PASS' if r['pass'] else '❌ FAILURES'}**", ""]
    (ROOT / "results.md").write_text("\n".join(lines))


if __name__ == "__main__":
    raise SystemExit(main())
