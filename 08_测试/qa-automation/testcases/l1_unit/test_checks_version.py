# -*- coding: utf-8 -*-
"""L1 单元测试 · 版本比较与 CVE 对照纯函数（scans/_checks.py）—— 不碰容器/不写文件。

覆盖：版本号解析正向、边界补齐、反向（相等/更高不判低）以及 CVE 匹配「整改前有 / 整改后归零」。
"""
from __future__ import annotations

import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[4] / "05_代码"
sys.path.insert(0, str(CODE / "scans"))
import _checks  # noqa: E402


# ---------- 正向 ----------

def test_version_tuple_parsing_success():
    assert _checks._vt("9.6p1") == (9, 6, 1)
    assert _checks._vt("8.0.41") == (8, 0, 41)
    assert _checks._vt("8.9p1") == (8, 9, 1)


def test_version_lt_true_for_older_versions_positive():
    assert _checks._lt("8.9p1", "9.0") is True
    assert _checks._lt("8.0.36", "8.0.41") is True
    assert _checks._lt("7.4", "8.0") is True


# ---------- 反向 ----------

def test_version_lt_false_for_equal_or_newer_negative():
    assert _checks._lt("9.6p1", "9.0") is False
    assert _checks._lt("8.0.41", "8.0.41") is False
    assert _checks._lt("10.0", "9.9") is False


# ---------- 边界 ----------

def test_version_lt_pads_short_tuple_boundary():
    assert _checks._lt("8.0", "8.0.1") is True
    assert _checks._lt("8.0.0", "8.0") is False
    assert _checks._lt("unknown", "8.0") is True   # 无数字 → (0,) 视作最低，走「保守判漏洞」分支


# ---------- CVE 本地对照 ----------

def test_cve_findings_before_fix_has_three_levels():
    findings = _checks.cve_findings({"openssh": "8.9p1", "mysql": "8.0.36"})
    assert len(findings) >= 5, f"整改前应命中 ≥5 条 CVE，实际 {len(findings)}"
    sev = {f["severity"] for f in findings}
    assert "高" in sev and "中" in sev
    for f in findings:
        assert f["cve"].startswith("CVE-")
        assert f["version"] in ("8.9p1", "8.0.36")


def test_cve_findings_after_fix_zero_negative():
    assert _checks.cve_findings({"openssh": "9.6p1", "mysql": "8.0.41"}) == []


def test_cve_findings_unknown_version_skipped_boundary():
    # 版本缺失（None）时不应命中任何条目（宁可不匹配也不瞎报）
    assert _checks.cve_findings({}) == []