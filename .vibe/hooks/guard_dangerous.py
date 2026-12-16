#!/usr/bin/env python3
"""pre_tool hook: deny dangerous shell commands before they run.

Reads the Vibe hook payload on stdin. Exits 0 with a JSON decision on
stdout when the command matches a dangerous pattern, empty stdout
(pass-through) otherwise.
"""
import json
import re
import sys

DANGEROUS = [
    (r"\brm\s+-[a-zA-Z]*[rf][a-zA-Z]*\s+(?:/(?:\*(?:\s|$))?(?:\s|$)|~/?(?:\s|$)|\$HOME(?:/|\s|$)|\*(?:\s|$))", "recursive force delete of a root/home/wildcard path"),
    (r"\bmkfs\b", "filesystem format"),
    (r"\bdd\b[^|]*\bof=/dev/", "raw write to a block device"),
    (r">\s*/dev/sd[a-z]", "raw write to a disk device"),
    (r"\b(DROP|TRUNCATE)\s+(TABLE|DATABASE)\b", "destructive SQL"),
    (r"\bgit\s+push\s+.*--(force|-f)\b.*\b(main|master|production|release)\b", "force push to a protected branch"),
    (r"\bgit\s+(reset\s+--hard|clean\s+-[a-zA-Z]*f)", "destructive git operation"),
    (r"\bchmod\s+-R\s+777\s+/", "world-writable permissions on a root path"),
]


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0  # fail open: malformed payload, let the approval prompt decide
    command = (payload.get("tool_input") or {}).get("command") or ""
    for pattern, why in DANGEROUS:
        if re.search(pattern, command, re.IGNORECASE):
            print(json.dumps({
                "decision": "deny",
                "reason": f"Blocked dangerous command ({why}): {command}",
            }))
            return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
