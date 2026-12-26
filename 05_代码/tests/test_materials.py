# -*- coding: utf-8 -*-
"""L4 等保材料 + 数据产物字段校验（D-28/D-31 · T30）。

Q-009 标注：读 data/evidence 留档快照 → 标 `snapshot`；
现测覆盖见 08_测试/qa-automation 的 L4（check_materials.py 现跑 + 逐字段校验）。
"""
import csv
import json
from pathlib import Path

import pytest
from openpyxl import load_workbook

pytestmark = pytest.mark.snapshot

DATA = Path(__file__).resolve().parent.parent.parent / "data"
EVID = Path(__file__).resolve().parent.parent.parent / "evidence"
MAT = DATA / "materials"


def test_materials_five_files_exist():
    names = ["01_定级报告.md", "02_安全管理制度.md", "03_运维操作规程.md", "04_应急预案.md", "05_整改后复核记录.md"]
    for n in names:
        assert (MAT / n).exists(), n
        assert (MAT / n).stat().st_size > 500, n


def test_materials_check_zero_missing():
    doc = json.loads((EVID / "l4_materials_check.json").read_text(encoding="utf-8"))
    assert doc["present"] == doc["materials"] == 5
    assert doc["missing"] == []


def test_gap_analysis_rows():
    wb = load_workbook(DATA / "gap_analysis.xlsx")
    ws = wb.active
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert len(rows) >= 10
    assert any(r[7] for r in rows)


def test_risk_items_fields_and_levels():
    wb = load_workbook(DATA / "risk_items.xlsx")
    ws = wb.active
    header = [c.value for c in ws[1]]
    assert header == ["编号", "风险项", "关联资产", "严重级别", "来源", "证据", "整改建议", "状态"]
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert len(rows) >= 12
    lv = {r[3] for r in rows}
    assert {"高", "中", "低"} <= lv


def test_rectification_workbook_two_sheets():
    wb = load_workbook(DATA / "rectification.xlsx")
    assert "整改复核" in wb.sheetnames and "整改建议" in wb.sheetnames
    ws = wb["整改复核"]
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert len(rows) == 20
    assert not any(r[6] == "未通过" for r in rows)
    assert sum(1 for r in rows if r[6] == "通过（已整改）") >= 14


def test_baseline_csv_counts():
    with (DATA / "baseline_checks.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 20
    assert sum(1 for r in rows if r["结果"] == "fail") >= 10  # 整改前基线确实有问题