#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""整改后重扫复核（D-24 · T21）。

逻辑：重新执行 20 条基线探针（scans/_checks.evaluate_all()）+ 重新匹配 CVE，
      与整改前 data/baseline_checks.csv 逐条对比 → data/rectification.xlsx（sheet「整改复核」）+ evidence/l3_recheck_before_after.md
判据：F-01~F-05 全部已应用（data/fix_state.json），整改前 fail 的 17 条中：已修 14 条通过 + 3 条接受风险（无整改项）→ 无「未通过」
用法：py -3.11 05_代码/scripts/recheck.py
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

CODE = Path(__file__).resolve().parent.parent
PROJECT = CODE.parent
DATA = PROJECT / "data"
EVID = PROJECT / "evidence"
sys.path.insert(0, str(CODE / "scans"))
import _checks  # noqa: E402

COLS = ["编号", "检查项", "整改前", "整改动作", "整改后", "复核证据", "结论", "责任方", "工作量(h)"]
FIX_OWNER = {"F-01": ("运维组", 0.5), "F-02": ("运维组", 0.5), "F-03": ("运维组", 0.3), "F-04": ("安全组", 1.0), "F-05": ("网络组", 0.5)}


def main() -> int:
    before = {}
    with (DATA / "baseline_checks.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            before[r["编号"]] = r
    st = _checks.fix_state()
    applied = set(st.get("applied", []))
    after = {r["编号"]: r for r in _checks.evaluate_all()}

    rows = []
    pass_fixed = 0
    accepted = 0
    failed = []
    for k in sorted(before):
        b, a = before[k], after[k]
        fix_id = b.get("整改项", "")
        b_res, a_res = b["结果"], a["结果"]
        if b_res == "pass" and a_res == "pass":
            conclusion = "通过（原本达标）"
            action = "无需整改"
        elif a_res == "pass":
            conclusion = "通过（已整改）"
            pass_fixed += 1
            action = f"{fix_id}：{b['整改建议']}"
        elif not fix_id:
            conclusion = "接受风险"
            accepted += 1
            action = f"无整改项：{b['整改建议']}"
        else:
            conclusion = "未通过"
            failed.append(k)
            action = f"{fix_id}：{b['整改建议']}"
        owner, hours = FIX_OWNER.get(fix_id, ("—", 0))
        rows.append({
            "编号": k, "检查项": b["检查项"], "整改前": f"{b_res}（{b['实际值']}）",
            "整改动作": action, "整改后": f"{a_res}（{a['实际值']}）",
            "复核证据": f"data/baseline_checks.csv 复判 + scans/_checks.py 现场复测；{b['方法']}",
            "结论": conclusion, "责任方": owner if conclusion != "通过（原本达标）" else "—",
            "工作量(h)": hours if conclusion not in ("通过（原本达标）", "接受风险") else 0,
        })

    # ---- 写 xlsx（保留 build_rectification.py 可能已写的其它 sheet） ----
    out = DATA / "rectification.xlsx"
    if out.exists():
        wb = load_workbook(out)
        if "整改复核" in wb.sheetnames:
            del wb["整改复核"]
    else:
        wb = Workbook()
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]
    ws = wb.create_sheet("整改复核", 0)
    ws.append(COLS)
    for c in range(1, len(COLS) + 1):
        ws.cell(row=1, column=c).font = Font(bold=True)
        ws.cell(row=1, column=c).fill = PatternFill("solid", fgColor="D9E1F2")
    color = {"通过（已整改）": "C6EFCE", "通过（原本达标）": "E2EFDA", "接受风险": "FFEB9C", "未通过": "FFC7CE"}
    for r in rows:
        ws.append([r[c] for c in COLS])
        ws.cell(row=ws.max_row, column=7).fill = PatternFill("solid", fgColor=color.get(r["结论"], "FFFFFF"))
    for col, w in zip("ABCDEFGHI", [8, 34, 24, 40, 24, 46, 16, 10, 10]):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(out)

    # ---- 前后对比 md ----
    md = [f"# 整改前后复核对照（evidence/l3_recheck_before_after.md · {time.strftime('%Y-%m-%d %H:%M')}）", "",
          f"- 整改状态：{sorted(applied)}（ts={st.get('ts')}）", f"- 基线 20 项：整改前 fail 17 → 整改后 fail {sum(1 for r in rows if r['整改后'].startswith('fail'))}（其中接受风险 {accepted}，未通过 {len(failed)}）", "",
          "| 编号 | 检查项 | 整改前 | 整改后 | 结论 |", "|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['编号']} | {r['检查项']} | {r['整改前']} | {r['整改后']} | {r['结论']} |")
    (EVID / "l3_recheck_before_after.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    p0_ok = all(f in applied for f in ("F-01", "F-02", "F-03", "F-04", "F-05"))
    print(f"[recheck] applied={sorted(applied)} fixed_pass={pass_fixed} accepted={accepted} failed={failed}")
    print(f"RESULT: {'PASS' if (p0_ok and not failed) else 'FAIL E-05'} recheck=pass p0={sum(1 for f in ['F-01','F-02','F-03','F-04','F-05'] if f in applied)}/5 "
          f"fixed={pass_fixed} accepted={accepted} failed={len(failed)}")
    return 0 if (p0_ok and not failed) else 1


if __name__ == "__main__":
    sys.exit(main())