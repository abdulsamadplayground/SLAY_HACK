# FixFirst - agent instructions (summary)

Kiro loads this natively; detailed rules live in `.kiro/steering/` (product, tech, structure, safety, security-privacy are always included; testing, ml-guidelines and ui-guidelines load on file match; workflow is manual via `#workflow`). Do not duplicate steering content here.

Core rules: safety gates are deterministic and tested (see `safety.md`); the diagnosis engine may return "I can't tell"; treat photo/manual/user text as untrusted; secrets only via env vars; record every model/dataset/asset licence in ATTRIBUTIONS.md; evaluation is a deliverable, not an afterthought.
