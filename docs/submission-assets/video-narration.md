# FixFirst — demo video

**File:** `docs/submission-assets/FixFirst_demo.mp4` (1920×1080, H.264 + AAC, ~2 min 56 s, 5.7 MB)
**Status:** produced and voiced. Still to do before Devpost: upload to YouTube/Vimeo and paste the public link into the submission form and `submission-checklist.md` §2.

## How it was made (honest provenance)

- **Footage:** real screenshots captured by driving the **live app** (https://web-seven-liard-92.vercel.app) through an actual end-to-end case — intake, media capture, diagnosis, the guided-repair agent (safety gate → camera step → stepped checks), the DO_NOT_DIY hard-stop, the Evidence Explorer, and the help/limits panel. No footage is AI-generated or fabricated.
- **Narration:** macOS text-to-speech (voice *Samantha*), generated locally.
- **Assembly:** frames composited with Pillow (title/eval/close cards drawn in brand colours; real numbers from `eval/results/summary.md`), encoded and muxed with ffmpeg. Build script: `scratchpad/video/build.py`.
- **Caveats shown honestly in the video:** the live free-tier runs in **template mode** (so it abstains / "can't tell yet" rather than inventing odds); the calibrated-odds and Evidence-Explorer scenes use the app's **sample report**, labelled on-screen "illustrative, not measured."

## Narration script (as voiced)

1. **Title** — This is FixFirst — a grounded repair assistant for broken household devices. Before you throw something away, it checks whether it's actually worth fixing, and whether it's safe for you to try.
2. **Landing** — It's a mobile-first web app. No account, no sign-in. It works from just a description — a photo or sound clip is optional.
3. **Device** — Let's run a real case. I pick the device type — a vacuum cleaner, one of the deep-support categories.
4. **Fault** — Then I describe the fault in plain language: the vacuum slowly lost most of its suction over two weeks, with no burning smell and no strange noise.
5. **Media** — I can add photos or record a short sound clip. These are analysed only for safety-relevant clues, and every finding is labelled unverified. They never override the safety verdict.
6. **Live result** — Here's the live result. The deterministic safety gate returns Check First: proceed with caution, only the unplugged checks are advised. On the free demo tier it runs in template mode, so when there aren't enough closely matching records, it honestly says can't tell yet, instead of guessing.
7. **Odds** — To show the full predictive experience, here's a sample case, clearly labelled illustrative. A Safe to try verdict, and a likely-outcome estimate from 128 similar real repairs — with calibrated probabilities and 95% confidence intervals.
8. **Evidence Explorer** — Every number is traceable. The Evidence Explorer shows exactly how those real repairs turned out, why the end-of-life cases couldn't be saved, and the actual case records behind the estimate.
9. **Do not DIY** — Safety is deterministic code, never the language model. A swollen lithium battery triggers a hard stop: Do not DIY, an emergency warning, and no repair steps at all. Verdicts can only ever escalate, never relax.
10. **Guided agent** — For the safe cases, there's a guided repair agent, with optional voice, that walks you through only the checks that are safe with the device unplugged.
11. **Safety gate + camera** — It opens with its own safety gate — switch off, unplug, and let it cool — then asks you to point your camera at the device to confirm you're working on the right thing.
12. **Stepped checks** — Then it leads you one step at a time, and each step carries a clear stop-if safety condition.
13. **Help & limits** — If you'd rather not do it yourself, it finds real nearby repair shops from OpenStreetMap and links to Repair Cafés. It's honest about its limits, and every repair case comes from the Open Repair Alliance under a share-alike licence.
14. **Eval** — And it's measured, not asserted. On more than 100,000 real repairs it beats the baseline on every split: 72% accuracy, well calibrated, with 100% recall on dangerous cases across the safety tests.
15. **Close** — FixFirst. Before you bin it, check if it's fixable — grounded in real repairs, and honest about what it knows.
