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
    except Exception:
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
                                   capture_output=True, text=True, timeout=45)
                if r.returncode != 0 and (r.stdout or r.stderr):
                    print("ruff findings in %s:\n%s" % (path, (r.stdout or r.stderr).strip()))
            except Exception:
                pass

    # Remind on safety-logic changes (see CLAUDE.md / docs/steering/safety.md)
    norm = path.replace("\\", "/")
    if "safety" in norm and (norm.endswith(".py") or norm.endswith(".yaml") or norm.endswith(".yml")):
        print("REMINDER: safety logic changed in %s — add/update deterministic tests "
              "(target 100%% recall on the dangerous set) before committing with a `safety:` prefix." % path)

    return 0


if __name__ == "__main__":
    sys.exit(main())
