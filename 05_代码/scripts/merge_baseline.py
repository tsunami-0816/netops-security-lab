#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并 lynis + openscap 两套基线核查结果为统一清单（D-22 · T19）。

输入：data/baseline_checks_lynis.csv、data/baseline_checks_oscap.csv（由 scans/parse_lynis.py 与 scans/_checks.py oscap 生成）
输出：data/baseline_checks.csv（20 条，去重按编号）
判据：total ≥ 20 且 fail ≥ 10（基线核查确实发现问题的前提；0 fail 说明扫描没生效）
用法：py -3.11 05_代码/scripts/merge_baseline.py
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
DATA = CODE.parent / "data"
COLS = ["编号", "suite", "类别", "检查项", "方法", "实际值", "期望", "结果", "级别", "整改项", "整改建议"]


def load(p: Path) -> list:
    if not p.exists():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    rows: dict[str, dict] = {}
    for name in ("baseline_checks_lynis.csv", "baseline_checks_oscap.csv"):
        for r in load(DATA / name):
            rows[r["编号"]] = r
    merged = [rows[k] for k in sorted(rows)]
    out = DATA / "baseline_checks.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(merged)
    fails = [r for r in merged if r["结果"] == "fail"]
    print(f"[merge_baseline] merged={len(merged)} fail={len(fails)} → {out.name}")
    for r in merged:
        print(f"  [{r['结果'].upper():4}] {r['编号']} {r['suite']:<5} {r['检查项']} 实际={r['实际值']}")
    if len(merged) >= 20 and len(fails) >= 10:
        print(f"RESULT: PASS baseline_checks={len(merged)} fail={len(fails)}")
        return 0
    print(f"RESULT: FAIL E-05 baseline_checks={len(merged)} fail={len(fails)}")
    return 1


if __name__ == "__main__":
    sys.exit(main())