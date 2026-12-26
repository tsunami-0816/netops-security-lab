#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lynis 基线核查入口（D-21 · T19）。

逻辑：
  1) WSL 内若装有 lynis → 实跑 `lynis audit system --quick` 落 evidence/l3_lynis_raw.txt（本机未装，走 2）；
  2) 降级：调用 scans/_checks.py 的本地只读探针 → data/baseline_checks_lynis.csv + evidence/l3_lynis_degraded.txt。
调用：wsl_bash → python3 scans/parse_lynis.py
输出：末行 RESULT: PASS ...
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import time
from pathlib import Path

SCANS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCANS))
import _checks  # noqa: E402

EVID = SCANS.parent.parent / "evidence"


def main() -> int:
    EVID.mkdir(parents=True, exist_ok=True)
    mode = "degraded"
    raw = EVID / "l3_lynis_raw.txt"
    if shutil.which("lynis"):
        mode = "real"
        cp = subprocess.run(["lynis", "audit", "system", "--quick"], capture_output=True, text=True, timeout=300)
        raw.write_text(cp.stdout + "\n" + cp.stderr, encoding="utf-8", errors="replace")
    rows = [r for r in _checks.evaluate_all() if r["suite"] == "lynis"]
    _checks.write_csv(rows, _checks.DATA / "baseline_checks_lynis.csv")
    fails = [r for r in rows if r["结果"] == "fail"]
    txt = [f"# lynis 基线核查（mode={mode}，{time.strftime('%Y-%m-%d %H:%M:%S')}）",
           "# degraded 说明：WSL 内无 lynis（离线装不了）→ 本地只读探针按 lynis 口径检查 10 项", ""]
    for r in rows:
        txt.append(f"[{r['结果'].upper():4}] {r['编号']} {r['检查项']} | 实际={r['实际值']} | 期望={r['期望']} | 整改项={r['整改项']}")
    out = "\n".join(txt)
    (EVID / "l3_lynis_degraded.txt").write_text(out + "\n", encoding="utf-8")
    print(out)
    print(f"RESULT: PASS lynis_mode={mode} checks={len(rows)} fail={len(fails)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())