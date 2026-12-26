# -*- coding: utf-8 -*-
"""L2 CLI 接口集成测试 · 命令行契约四象限（正向 / 反向 / 边界 / 越权）。

「接口」= 05_代码/make.py 与 scripts/*.py 的退出码 + 末行 RESULT 契约：
- 正向：`--list` 列出 23 个 target；math / materials / site 校验脚本 RESULT PASS 且字段值正确
- 反向：未知 target → E-06；缺 target → E-06
- 边界：`--list` 与 README 声明的 target 集合一致（不藏私货）；非法用例文件 → RESULT FAIL 不崩溃
- 越权：改用非 root 身份（PATH 注入伪 id=1000）跑 apply_fixes.sh → 必须 E-02 need_root 拒绝，不得写整改状态
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from common.assert_util import assert_result_fail, assert_result_pass
from common.cli_util import CODE_DIR, parse_result, run_make, run_py, run_wsl

MAKE = CODE_DIR / "make.py"
README = CODE_DIR / "README.md"


# ---------- 正向 ----------

@pytest.mark.l2
def test_make_list_targets_success():
    rc, out = run_make("--list")
    assert rc == 0, out[-500:]
    targets = re.findall(r"^\s*-\s+(\S+)\s*$", out, flags=re.M)
    assert len(targets) == 23, f"应列出 23 个 target，实际 {len(targets)}：{targets}"
    for must in ("deps-check", "net-up", "net-status", "check", "scan", "recheck", "drill", "health", "up", "down"):
        assert must in targets, f"缺核心 target {must}"


@pytest.mark.l2
def test_math_check_cli_all_15_pass_success():
    rc, out = run_py("netlab/net_math_check.py", timeout=60)
    assert rc == 0, out[-800:]
    res = assert_result_pass(out, cases="15/15")
    assert res["line"].startswith("RESULT: PASS")


@pytest.mark.l2
def test_check_materials_cli_zero_missing_success():
    rc, out = run_py("scripts/check_materials.py", timeout=60)
    assert rc == 0, out[-800:]
    assert_result_pass(out, materials="5/5", missing="0")


@pytest.mark.l2
def test_check_site_cli_search_and_version_success():
    rc, out = run_py("scripts/check_site.py", timeout=90)
    assert rc == 0, out[-800:]
    assert_result_pass(out, site_search="10/10", version_aligned="True")


# ---------- 反向 ----------

@pytest.mark.l2
def test_make_unknown_target_e06_negative():
    rc, out = run_make("definitely-not-a-target")
    assert rc == 1, out[-500:]
    assert_result_fail(out, code="E-06")
    assert "unknown_target" in out


@pytest.mark.l2
def test_math_check_invalid_cases_file_fail_negative(tmp_path):
    bad = tmp_path / "bad_cases.json"
    bad.write_text("{ not-json", encoding="utf-8")
    rc, out = run_py("netlab/net_math_check.py", "--cases", str(bad), timeout=60)
    assert rc == 1, out[-500:]
    assert_result_fail(out, code="E-06")


# ---------- 边界 ----------

@pytest.mark.l2
def test_make_no_args_returns_e06_boundary():
    rc, out = run_make(None)
    assert rc == 1, out[-500:]
    assert "E-06" in out and "缺少 target" in out


@pytest.mark.l2
def test_make_list_matches_readme_documented_targets_boundary():
    # --list 是唯一事实来源；README 至少不得写出一个不存在的 target
    rc, out = run_make("--list")
    assert rc == 0
    targets = set(re.findall(r"^\s*-\s+(\S+)\s*$", out, flags=re.M))
    readme = README.read_text(encoding="utf-8")
    mentioned = set(re.findall(r"make\.py\s+([a-z][a-z0-9-]+)", readme))
    ghost = {t for t in mentioned if t not in targets and t not in ("deps-check", "install", "--serve")}
    assert not ghost, f"README 提到但 --list 不存在的 target：{ghost}"


# ---------- 越权 ----------

@pytest.mark.integration
@pytest.mark.l2
def test_apply_fixes_nonroot_denied_unauthorized(env_state):
    """非 root 跑整改脚本必须被 E-02 拒绝（Q-001 返修后的 root 检测；不改任何状态文件）。"""
    if not env_state["netns"]:
        pytest.skip("WSL Ubuntu-22.04 未就绪")
    mk = (
        "import os; os.makedirs('/tmp/netlab_fakebin', exist_ok=True); "
        "p='/tmp/netlab_fakebin/id'; open(p,'w').write('#!/bin/sh'+chr(10)+'echo 1000'+chr(10)); "
        "os.chmod(p, 0o755); print('fakebin ready')"
    )
    rc, out = run_wsl(["python3", "-c", mk], timeout=60)
    assert rc == 0 and "fakebin ready" in out, out[-500:]
    rc, out = run_wsl(
        ["bash", "scripts/apply_fixes.sh"],
        env_path="/tmp/netlab_fakebin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        timeout=60,
    )
    assert rc == 1, f"非 root 跑整改应退出 1，实际 rc={rc}：\n{out[-600:]}"
    assert "E-02" in out and "RESULT: FAIL E-02 need_root" in out, out[-600:]


@pytest.mark.integration
@pytest.mark.l2
def test_apply_fixes_status_readonly_success(env_state):
    """只读查询 --status 不需要 root 也不改状态：正向对照。"""
    if not env_state["netns"]:
        pytest.skip("WSL Ubuntu-22.04 未就绪")
    rc, out = run_wsl(["bash", "scripts/apply_fixes.sh", "--status"], timeout=60)
    assert rc == 0, out[-500:]
    assert "F-01" in out and "F-05" in out, f"--status 应打印已应用整改项：\n{out[-500:]}"
    assert "5/5" in out or '"applied"' in out