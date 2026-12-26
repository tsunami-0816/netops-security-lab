# -*- coding: utf-8 -*-
"""统一入口 / 文档 / 映射表 校验（D-43 · T30）。"""
import re
import subprocess
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
PROJECT = CODE.parent


def test_make_list_targets():
    cp = subprocess.run([sys.executable, str(CODE / "make.py"), "--list"], capture_output=True, text=True, timeout=30)
    assert cp.returncode == 0
    for t in ("up", "down", "check", "math", "scan", "health", "test", "index", "drill", "docs"):
        assert t in cp.stdout, t


def test_make_unknown_target_e06():
    cp = subprocess.run([sys.executable, str(CODE / "make.py"), "no_such_target"], capture_output=True, text=True, timeout=30)
    assert cp.returncode == 1
    assert "E-06" in cp.stdout


def test_makefile_thin_wrapper():
    text = (CODE / "Makefile").read_text(encoding="utf-8")
    assert "make.py" in text and "PY" in text


def test_mapping_table_48_rows():
    """Q-003 修复：去掉恒真 `or True`，真断言「无 ❌未实现 / 无 ⚠️未验证 + 状态列只取四值」。"""
    text = (PROJECT / "_设计实施映射表.md").read_text(encoding="utf-8")
    rows = [l for l in text.splitlines() if re.match(r"^\|\s*D-\d+\s*\|", l)]
    ids = [re.match(r"^\|\s*(D-\d+)\s*\|", l).group(1) for l in rows]
    assert len(ids) == 48, len(ids)
    allowed = {"❌未实现", "⚠️已实现未验证", "✅已实现已验证", "✂️明确砍掉"}
    statuses = [(i, l.split("|")[9].strip()) for i, l in zip(ids, rows)]
    illegal = [(i, s) for i, s in statuses if s not in allowed]
    assert not illegal, f"状态列只允许四种取值，非法行：{illegal[:5]}"
    not_verified = [(i, s) for i, s in statuses if s != "✅已实现已验证"]
    assert not not_verified, f"仍有未实现/未验证/砍掉行：{not_verified[:5]}"