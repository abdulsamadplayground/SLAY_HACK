---
name: devpost-submission
description: Assemble the SLAY HACKS 2026 Devpost submission checklist and assets (overview, problem/solution, AI implementation details, demo link, screenshots, repo link, and a 2-4 minute video script). Use when preparing, reviewing, or finalizing the hackathon submission.
---

# devpost-submission

1. Load judging weights from `.kiro/steering/product.md` and structure the checklist around them.
2. Verify and assemble: project name/tagline, problem and solution statements (impact 20%), AI pipeline description with responsible-use notes (15%), architecture diagram, links (demo, repo, video), screenshots incl. mobile viewport captures, and the evaluation metrics table from `eval/results/`.
3. Draft the 2-4 minute video script: hook (misdiagnosed faulty device), capture flow, diagnosis with honest confidence and safety verdict, explanation visuals, technician passport, eval numbers, honest limits.
4. Check demo hygiene: seeded technician data labelled fake, test logins for all three roles, no real personal data, secrets absent from the repo.
5. Output `docs/submission-checklist.md` with per-item status; never mark an item done without evidence (link, file, or command output).
