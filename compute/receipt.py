# SPDX-License-Identifier: GPL-3.0-only
"""Compare a downloaded Kaggle parity report with this checkout."""
from pathlib import Path
from check import verify
import json
import sys

if __name__ == "__main__":
    repo = Path(__file__).resolve().parents[1]
    report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    cpu = verify(lambda p: (repo / p).read_bytes(), use_gpu=False)
    if report.get("gpu_verified") is not True:
        raise SystemExit("GPU verification missing")
    for key in ("model_sha256", "positions", "sha256"):
        if cpu[key] != report[key]:
            raise SystemExit(f"Mismatch for {key}")
    print(f"PASS GPU and CPU matched on {cpu['positions']} positions")
