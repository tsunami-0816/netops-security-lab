#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""整改建议表（D-29 · T23）。

把 data/gap_analysis.xlsx 的缺口行转成「整改建议」sheet，追加进 data/rectification.xlsx
（recheck.py 写的是「整改复核」sheet；本脚本写「整改建议」sheet，两个 sheet 互不覆盖）。
字段：编号/等保层面/控制点/整改建议/责任方/工作量(h)/优先级/计划完成/验收方式
用法：py -3.11 05_代码/scripts/build_rectification.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

CODE = Path(__file__).resolve().parent.parent
DATA = CODE.parent / "data"
COLS = ["编号", "等保层面", "控制点", "整改建议", "责任方", "工作量(h)", "优先级", "计划完成", "验收方式"]
EFFORT = {"低": 0.5, "中": 1.5, "高": 4.0}
VERIFY = {"第 9 步": "人工验收签字", "第 9 步前": "材料/记录复核", "上线前": "上线检查表", "5B": "docs-site 手册",
          "后续可选": "可选复测", "不适用": "说明留档", "—": "常规巡检"}


def main() -> int:
    src = DATA / "gap_analysis.xlsx"
    if not src.exists():
        print("FAIL E-04 缺 data/gap_analysis.xlsx（先跑 build_gap_analysis.py）")
        print("RESULT: FAIL E-04 gap_xlsx_missing")
        return 1
    wb_in = load_workbook(src)
    ws_in = wb_in.active
    rows = list(ws_in.iter_rows(min_row=2, values_only=True))

    out = DATA / "rectification.xlsx"
    if out.exists():
        wb = load_workbook(out)
        if "整改建议" in wb.sheetnames:
            del wb["整改建议"]
    else:
        wb = Workbook()
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]
    ws = wb.create_sheet("整改建议")
    ws.append(COLS)
    for c in range(1, len(COLS) + 1):
        ws.cell(row=1, column=c).font = Font(bold=True)
        ws.cell(row=1, column=c).fill = PatternFill("solid", fgColor="D9E1F2")
    n = 0
    for r in rows:
        gid, layer, cp, _req, _cur, _gap, advice, pri, owner, due = r[:10]
        n += 1
        ws.append([gid, layer, cp, advice, owner, EFFORT.get(pri, 1.0), pri, due, VERIFY.get(due, "复核")])
    for i, w in enumerate([8, 14, 18, 44, 12, 10, 8, 12, 18], 1):
        ws.column_dimensions[chr(64 + i)].width = w
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(out)
    print(f"[build_rectification] sheets={wb.sheetnames} advice_rows={n} → data/rectification.xlsx")
    print(f"RESULT: PASS rectification_sheets={len(wb.sheetnames)} advice_rows={n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())