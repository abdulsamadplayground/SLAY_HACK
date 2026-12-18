# Goal

Retire the biggest technical risk first: prove (or disprove) that open audio taggers can separate everyday fault sounds well enough to feed symptom extraction. Build the guided capture flow (consent, quality checks, clipping/periodicity/frequency descriptors) and run the audio-feasibility-test skill across candidate models on a labelled clip set. Exit criteria: a recorded decision (audio kept as core signal, kept as enrichment, or dropped) with metrics in `eval/results/audio-feasibility.md`, and a capture UX that never records without consent.
