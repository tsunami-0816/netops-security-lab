# -*- coding: utf-8 -*-
"""L1 网络计算用例（D-09 · T30）：math_cases.json 15 条（subnet/route/nat 各 5）+ 运行器 15/15。"""
import json
import subprocess
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
CASES = json.loads((CODE / "netlab" / "math_cases.json").read_text(encoding="utf-8"))


def test_math_cases_structure():
    assert set(CASES) >= {"subnet", "route", "nat"}
    for k in ("subnet", "route", "nat"):
        assert len(CASES[k]) == 5, f"{k} 应为 5 条，实际 {len(CASES[k])}"


def test_math_runner_all_pass():
    cp = subprocess.run([sys.executable, str(CODE / "netlab" / "net_math_check.py")],
                        capture_output=True, text=True, timeout=60)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "15/15" in cp.stdout


def test_subnet_cases_have_expect():
    for c in CASES["subnet"]:
        assert c.get("broadcast") and c.get("hosts") and c.get("id"), c


def test_route_cases_have_expect():
    for c in CASES["route"]:
        assert c.get("expect_iface") and c.get("expect_prefix") is not None and c.get("dest"), c


def test_nat_cases_have_expect():
    for c in CASES["nat"]:
        assert c.get("inside_ip") and c.get("proto") and len(c) >= 5, c