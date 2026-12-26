#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 7.5 步 数据重置后的种子/中文回读断言（netops-security-lab · 无 DB，断言对象=留档数据文件）。

用法：py -3.11 07_联调/scripts/reset_seed_check.py
输出：每条一行 [PASS]/[FAIL]，末行 RESULT: PASS seed_checks=<n> / RESULT: FAIL failed=<n>
断言：
  1) risk_items.xlsx：1 sheet、表头+22 行、中文列可回读（非 ???）
  2) rectification.xlsx：2 sheet（整改复核 21 行 / 整改建议 13 行）、中文 sheet 名原样
  3) gap_analysis.xlsx：表头+12 行
  4) fault_drills.json：4 case、mttr 均非空、symptom 中文可回读
  5) fix_state.json：applied 含 F-01..F-05
  6) baseline_checks.csv：20 行检查、fail=17（整改前基线种子）
  7) change_log.csv：UTF-8 中文可回读（≥5 行）
  8) 资料站：docs-site/site/index.html 存在且 UTF-8 中文可回读
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

try:
    import openpyxl
except Exception as e:  # pragma: no cover
    print(f"[FAIL] openpyxl 不可用：{e}")
    print("RESULT: FAIL failed=1")
    sys.exit(1)

PROJ = Path(__file__).resolve().parents[2]
DATA = PROJ / "data"
CODE = PROJ / "05_代码"
fails = 0
total = 0


def chk(name: str, cond: bool, detail: str) -> None:
    global fails, total
    total += 1
    print(f"[{'PASS' if cond else 'FAIL'}] {name}: {detail}")
    if not cond:
        fails += 1


def has_cjk(s: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in s)


# 1) risk_items.xlsx
wb = openpyxl.load_workbook(DATA / "risk_items.xlsx", data_only=True)
ws = wb[wb.sheetnames[0]]
rows = list(ws.iter_rows(values_only=True))
hdr = [str(c) for c in rows[0] if c is not None]
first = " ".join(str(c) for c in rows[1] if c is not None)
chk("risk_items.xlsx 行数", len(rows) - 1 == 22, f"data_rows={len(rows) - 1}")
chk("risk_items.xlsx 表头中文回读", any(has_cjk(h) for h in hdr), f"hdr0={hdr[0]!r}")
chk("risk_items.xlsx 数据行中文非乱码", has_cjk(first) and "??" not in first and "锟" not in first, first[:60])

# 2) rectification.xlsx
wb2 = openpyxl.load_workbook(DATA / "rectification.xlsx", data_only=True)
names = wb2.sheetnames
chk("rectification.xlsx sheet 名", names == ["整改复核", "整改建议"], f"sheets={names}")
r1 = wb2["整改复核"].max_row
r2 = wb2["整改建议"].max_row
chk("rectification.xlsx 复核 21 行 / 建议 13 行", r1 == 21 and r2 == 13, f"复核={r1} 建议={r2}")
c2 = " ".join(str(c) for c in next(wb2["整改建议"].iter_rows(min_row=2, max_row=2, values_only=True)) if c is not None)
chk("整改建议 中文可回读", has_cjk(c2) and "???" not in c2, c2[:60])

# 3) gap_analysis.xlsx
wb3 = openpyxl.load_workbook(DATA / "gap_analysis.xlsx", data_only=True)
r3 = wb3[wb3.sheetnames[0]].max_row
chk("gap_analysis.xlsx 表头+12 行", r3 == 13, f"rows={r3}")

# 4) fault_drills.json
fd = json.loads((DATA / "fault_drills.json").read_text(encoding="utf-8"))
cases = [d["case"] for d in fd["drills"]]
chk("fault_drills.json 4 case", len(cases) == 4 and set(cases) == {"vlan-mismatch", "acl-block", "route-loop", "disk-full"}, f"cases={cases}")
syms = [d.get("symptom", "") for d in fd["drills"]]
chk("fault_drills symptom 中文非空", all(has_cjk(s) or "No space" in s for s in syms), " | ".join(s[:24] for s in syms))
chk("fault_drills mttr 均非空", all(d.get("mttr_min") is not None for d in fd["drills"]), f"summary={fd.get('summary')}")

# 5) fix_state.json
fs = json.loads((DATA / "fix_state.json").read_text(encoding="utf-8"))
applied = fs.get("applied") or {}
if isinstance(applied, list):
    keys = set(applied)
elif isinstance(applied, dict):
    keys = {k for k, v in applied.items() if v}
else:
    keys = set()
chk("fix_state.json applied F-01..F-05", {"F-01", "F-02", "F-03", "F-04", "F-05"} <= keys, f"applied={sorted(keys)}")

# 6) baseline_checks.csv
with (DATA / "baseline_checks.csv").open(encoding="utf-8-sig", newline="") as f:
    br = list(csv.DictReader(f))
fails_n = sum(1 for r in br if str(r.get("结果", "")).strip().lower().startswith("fail"))
chk("baseline_checks.csv 20 行 / fail=17", len(br) == 20 and fails_n == 17, f"rows={len(br)} fail={fails_n}")

# 7) change_log.csv
with (DATA / "change_log.csv").open(encoding="utf-8-sig", newline="") as f:
    cl = list(csv.reader(f))
flat = " ".join(" ".join(r) for r in cl)
chk("change_log.csv 中文可回读", len(cl) >= 6 and has_cjk(flat) and "???" not in flat, f"rows={len(cl)}")

# 8) 资料站 index.html
idx = CODE / "docs-site" / "site" / "index.html"
txt = idx.read_text(encoding="utf-8", errors="replace") if idx.exists() else ""
chk("docs-site/site/index.html 中文可回读", bool(txt) and has_cjk(txt), f"exists={idx.exists()} len={len(txt)}")

if fails:
    print(f"RESULT: FAIL failed={fails}")
    sys.exit(1)
print(f"RESULT: PASS seed_checks={total}")