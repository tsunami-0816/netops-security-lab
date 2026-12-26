#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""风险清单生成（D-23 · T20）。

输入：data/baseline_checks.csv（20 条基线，17 fail）+ evidence/l3_cve_fallback.json（5 条 CVE 命中）
输出：data/risk_items.xlsx + data/risk_items.md（8 字段：编号/风险项/关联资产/严重级别/来源/证据/整改建议/状态）
判据：≥12 条；高/中/低 各 ≥1
用法：py -3.11 05_代码/scripts/build_risk_list.py
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

CODE = Path(__file__).resolve().parent.parent
PROJECT = CODE.parent
DATA = PROJECT / "data"
EVID = PROJECT / "evidence"

COLS = ["编号", "风险项", "关联资产", "严重级别", "来源", "证据", "整改建议", "状态"]
ASSET = {"SSH": "host1-web/host2-db (sshd 2221/2222)", "服务最小化": "WSL 宿主机", "审计": "WSL 宿主机",
         "口令": "全主机", "防火墙": "WSL 宿主机 ns-edge", "数据": "WSL 宿主机", "网络": "host2-db 3317 / host1 8081",
         "Web": "host1-web 8081", "漏洞": "host1-web/host2-db", "系统": "WSL 宿主机", "供应链": "WSL 宿主机"}


def main() -> int:
    rows = []
    with (DATA / "baseline_checks.csv").open(encoding="utf-8-sig", newline="") as f:
        base = list(csv.DictReader(f))
    n = 0
    for r in base:
        if r["结果"] != "fail":
            continue
        n += 1
        rows.append({
            "编号": f"R-{n:02d}",
            "风险项": f"{r['检查项']}（实际={r['实际值']}，期望={r['期望']}）",
            "关联资产": ASSET.get(r["类别"], "实验环境"),
            "严重级别": r["级别"],
            "来源": f"基线核查-{r['suite']}-{r['编号']}",
            "证据": f"data/baseline_checks.csv 行 {r['编号']}（{r['方法']}）",
            "整改建议": r["整改建议"],
            "状态": "待整改" if r["整改项"] else "接受风险",
        })
    cve_p = EVID / "l3_cve_fallback.json"
    if cve_p.exists():
        cve = json.loads(cve_p.read_text(encoding="utf-8"))
        for f in cve.get("findings", []):
            n += 1
            rows.append({
                "编号": f"R-{n:02d}",
                "风险项": f"{f['cve']} {f['title']}（CVSS {f['cvss']}）",
                "关联资产": "host1-web/host2-db（" + f["product"] + " " + f["version"] + "）",
                "严重级别": f["severity"],
                "来源": f"CVE-本地对照表({cve.get('mode')})",
                "证据": "evidence/l3_cve_fallback.json",
                "整改建议": f["fix"],
                "状态": "待整改",
            })

    # ---- xlsx ----
    wb = Workbook()
    ws = wb.active
    ws.title = "风险清单"
    ws.append(COLS)
    hdr = PatternFill("solid", fgColor="D9E1F2")
    lvl = {"高": "FFC7CE", "中": "FFEB9C", "低": "C6EFCE"}
    for c in range(1, len(COLS) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True)
        cell.fill = hdr
        cell.alignment = Alignment(horizontal="center")
    for r in rows:
        ws.append([r[c] for c in COLS])
        fill = PatternFill("solid", fgColor=lvl.get(r["严重级别"], "FFFFFF"))
        ws.cell(row=ws.max_row, column=4).fill = fill
    widths = [8, 46, 30, 10, 26, 40, 40, 10]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    wb.save(DATA / "risk_items.xlsx")

    # ---- md ----
    md = [f"# 风险清单（data/risk_items.md · 生成于 {time.strftime('%Y-%m-%d %H:%M')}）", "",
          f"共 {len(rows)} 条；高 {sum(1 for r in rows if r['严重级别'] == '高')} / "
          f"中 {sum(1 for r in rows if r['严重级别'] == '中')} / 低 {sum(1 for r in rows if r['严重级别'] == '低')}", "",
          "| " + " | ".join(COLS) + " |", "|" + "---|" * len(COLS)]
    for r in rows:
        md.append("| " + " | ".join(str(r[c]).replace("|", "\\|") for c in COLS) + " |")
    (DATA / "risk_items.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    hi = sum(1 for r in rows if r["严重级别"] == "高")
    mid = sum(1 for r in rows if r["严重级别"] == "中")
    lo = sum(1 for r in rows if r["严重级别"] == "低")
    print(f"[build_risk_list] items={len(rows)} 高={hi} 中={mid} 低={lo} → data/risk_items.xlsx / .md")
    if len(rows) >= 12 and hi and mid and lo:
        print(f"RESULT: PASS risk_items={len(rows)} high={hi} medium={mid} low={lo}")
        return 0
    print(f"RESULT: FAIL E-05 risk_items={len(rows)} high={hi} medium={mid} low={lo}")
    return 1


if __name__ == "__main__":
    sys.exit(main())