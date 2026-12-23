#!/usr/bin/env python3
"""Stops Claude editing an approved Change Check record by hand. New records are written only by check.py approve."""
import json, os, sys

try:
    ev = json.load(sys.stdin)
except ValueError:
    sys.exit(0)
path = (ev.get("tool_input") or {}).get("file_path") or (ev.get("tool_input") or {}).get("notebook_path") or ""
if os.path.basename(path) == "change-check.md" and os.path.exists(path):
    print("change-check.md holds approved plans. Claude does not edit it: a changed plan is approved again as a new "
          "record with check.py approve, and a hand-edited record gets no verdict.", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
