#!/usr/bin/env python3
"""Point the VSCode worktree task default at the worktree just created."""

from __future__ import annotations

import json
import sys

path, name = sys.argv[1], sys.argv[2]
field = "choreWorktree" if name.startswith("chore-") else "featureWorktree"
value = f".worktrees/{name}"
with open(path, encoding="utf-8") as fh:
    data = json.load(fh)
for entry in data.get("inputs", []):
    if entry.get("id") == field:
        entry["default"] = value
with open(path, "w", encoding="utf-8") as fh:
    json.dump(data, fh, indent=2, ensure_ascii=False)
    fh.write("\n")
print(f"VSCode default: {field}={value}")
