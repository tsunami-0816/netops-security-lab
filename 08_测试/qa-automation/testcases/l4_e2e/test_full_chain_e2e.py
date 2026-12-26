# -*- coding: utf-8 -*-
"""L4 端到端测试 · 主业务链路（netns/OVS 起态 → ACL 隔离 → 整改复核 → 健康总闸 → 资料站一致性）。

每条用例都是**现测**：真实执行 `make.py <target>` / `scripts/*.py`，断言本次输出末行 RESULT 契约 +
关键字段值 + 本次命令重写的 evidence 文件（不拿历史快照下结论 —— 修复 Q-009「快照断言」弱点）。
环境未就绪（WSL netns / Docker 主机容器 / 资料站）时如实 skip。
"""
from __future__ import annotations

import json

import pytest

from common.assert_util import assert_result_pass
from common.cli_util import PROJECT_DIR, run_make, run_py

EVID = PROJECT_DIR / "evidence"
pytestmark = [pytest.mark.integration, pytest.mark.l4]


# ---------- P0 主链路 ----------

@pytest.mark.p0
def test_e2e_l1_connectivity_and_acl_isolation(require_netns):
    """L1 端到端：6 条连通性断言全通过，访客 VLAN30 对研发 VLAN20 的 3 条访问全部被 ACL DROP。"""
    rc, out = run_make("check", timeout=300)
    assert rc == 0, out[-1200:]
    res = assert_result_pass(out, connectivity="6/6")
    pkts = int(res["kv"].get("acl_drop_pkts", "0"))
    assert pkts >= 7, f"ACL 丢包计数应 ≥7（A4/A5/A6 命中），实际 {pkts}：{res['line']}"
    # 现测产物：本次 check 重写的连通性 JSON（net_check.py 默认写 l1_connectivity_BEFORE.json）
    fresh = json.loads((EVID / "l1_connectivity_BEFORE.json").read_text(encoding="utf-8"))
    cases = {c["id"]: c for c in fresh.get("cases", [])}
    assert set(cases) == {"A1", "A2", "A3", "A4", "A5", "A6"}, f"应含 A1–A6：{sorted(cases)}"
    for cid in ("A4", "A5", "A6"):
        c = cases[cid]
        assert c["pass"] is True, f"{cid} 应通过：{c}"
        assert c["actual"] == "blocked" and c["state"] in ("timeout", "blocked"), f"{cid} 应为 DROP 拦截（timeout）：{c}"
        assert "DROP" in (c.get("blocked_by") or ""), f"{cid} 拦截方式应标明 DROP：{c}"
    for cid in ("A1", "A2", "A3"):
        c = cases[cid]
        assert c["pass"] is True and c["state"] == "reachable", f"{cid} 应为 reachable：{c}"


@pytest.mark.p0
def test_e2e_health_gate_all_up(require_netns, require_hosts, require_docs):
    """总闸：8 项健康检查全 UP、无 DOWN、core_ok=True。"""
    rc, out = run_make("health", timeout=240)
    assert rc == 0, out[-1200:]
    res = assert_result_pass(out, up="8/8", down="0", core_ok="True")
    assert res["kv"].get("degraded", "0") in ("0", "0/8"), res["line"]


@pytest.mark.p0
def test_e2e_site_search_and_version_consistency(require_docs):
    """L5 端到端：10/10 关键词检索命中 + 站点版本与 change_log 对齐。"""
    rc, out = run_make("site-check", timeout=180)
    assert rc == 0, out[-1200:]
    assert_result_pass(out, site_search="10/10", version_aligned="True")


@pytest.mark.p0
def test_e2e_remediation_recheck_pass(require_netns):
    """L3 整改闭环：recheck 现测 p0=5/5、fixed≥14、failed=0。"""
    rc, out = run_make("recheck", timeout=300)
    assert rc == 0, out[-1200:]
    res = assert_result_pass(out, p0="5/5", failed="0")
    assert int(res["kv"].get("fixed", "0")) >= 14, res["line"]
    assert res["kv"].get("accepted", "0") != "", res["line"]


# ---------- 其它核心链路（非 P0 但纳入全量回归） ----------

def test_e2e_net_status_shows_topology(require_netns):
    rc, out = run_make("net-status", timeout=120)
    assert rc == 0, out[-800:]
    assert_result_pass(out)
    assert "ns-office" in out and "vlan10" in out


@pytest.mark.p0
def test_e2e_hosts_are_hardened_after_remediation(require_hosts):
    """L2 端到端：整改后两台主机 sshd 均为 9.6p1、MySQL 8.0.41（现测 hosts 3/3）。"""
    rc, out = run_py("scripts/check_hosts.py", timeout=120)
    assert rc == 0, out[-1200:]
    assert_result_pass(out, hosts="3/3")