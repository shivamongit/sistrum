#!/usr/bin/env bash
# Run corpus eval tests and write .sistrum/eval-report.json
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p .sistrum

python3 - <<'PY'
from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

root = Path.cwd()
report_path = root / ".sistrum" / "eval-report.json"

proc = subprocess.run(
    [sys.executable, "-m", "pytest", "tests/eval", "-q", "--tb=no"],
    cwd=root,
    capture_output=True,
    text=True,
)
out = (proc.stdout or "") + (proc.stderr or "")

passed = 0
failed = 0
for line in out.splitlines():
    m = re.search(r"(\d+)\s+passed", line)
    if m:
        passed = int(m.group(1))
    m = re.search(r"(\d+)\s+failed", line)
    if m:
        failed = int(m.group(1))

total = passed + failed
if total == 0 and proc.returncode == 0:
    # pytest -q with only passes may still print a summary line
    m = re.search(r"(\d+)\s+passed", out)
    if m:
        passed = int(m.group(1))
        total = passed

payload = {
    "version": 1,
    "created_at": datetime.now(timezone.utc).isoformat(),
    "suite": "tests/eval",
    "passed": passed,
    "failed": failed,
    "total": total,
    "exit_code": proc.returncode,
    "verdict": "pass" if proc.returncode == 0 else "fail",
}
report_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
print(out, end="")
sys.exit(proc.returncode)
PY