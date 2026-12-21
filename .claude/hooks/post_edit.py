#!/usr/bin/env python3
"""PostToolUse hook: after Claude writes/edits a file, lint Python and flag safety changes.

Reads the tool event JSON on stdin. Non-blocking: always exits 0, only prints notes.
Keeps FixFirst's rules close to the edit: ruff on .py, and a reminder when a
safety-path file changes (safety logic must ship with tests).
"""
import json
import os
import shutil
import subprocess
import sys


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except Exception:  # noqa: BLE001 - hook is non-blocking; never fail an edit
        return 0

    ti = event.get("tool_input") or {}
    path = ti.get("file_path") or ti.get("path") or ""
    if not path or not os.path.isfile(path):
        return 0

    # Lint edited Python files
    if path.endswith(".py"):
        ruff = shutil.which("ruff") or (".venv/bin/ruff" if os.path.exists(".venv/bin/ruff") else None)
        if ruff:
            try:
                r = subprocess.run([ruff, "check", "--quiet", path],
                                   capture_output=True, text=True, timeout=45, check=False)
                if r.returncode != 0 and (r.stdout or r.stderr):
                    findings = (r.stdout or r.stderr).strip()
                    print(f"ruff findings in {path}:\n{findings}")
            except Exception:  # noqa: BLE001, S110 - hook is non-blocking; ruff is best-effort
                pass

    # Remind on safety-logic changes (see CLAUDE.md / docs/steering/safety.md)
    norm = path.replace("\\", "/")
    if "safety" in norm and norm.endswith((".py", ".yaml", ".yml")):
        print(f"REMINDER: safety logic changed in {path} — add/update deterministic tests "
              "(target 100% recall on the dangerous set) before committing with a `safety:` prefix.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
