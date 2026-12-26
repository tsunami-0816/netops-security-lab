# -*- coding: utf-8 -*-
"""L2 主机校验（D-12/D-13 · T30）。

Q-009 标注：本文件读 evidence/hosts 留档快照（非现测）→ 标 `snapshot`；
现测覆盖见 08_测试/qa-automation 的 L3（真实 TCP/HTTP 连接）与 L4（check_hosts.py 现跑）。
"""
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.snapshot

CODE = Path(__file__).resolve().parent.parent
EVID = CODE.parent / "evidence"
HOSTS = CODE / "hosts"


def test_compose_ports_local_only():
    text = (HOSTS / "docker-compose.yml").read_text(encoding="utf-8")
    for p in ("127.0.0.1:2221:22", "127.0.0.1:8081:80", "127.0.0.1:2222:22", "127.0.0.1:3317:3306"):
        assert p in text, p


def test_sshd_hardened_params():
    lines = (HOSTS / "sshd_config").read_text(encoding="utf-8").splitlines()
    kv = dict(l.split(None, 1) for l in lines if l and not l.startswith("#") and " " in l)
    assert kv.get("PermitRootLogin") == "no"
    assert kv.get("PasswordAuthentication") == "no"
    assert kv.get("PermitEmptyPasswords") == "no"
    assert kv.get("MaxAuthTries") == "3"
    assert kv.get("X11Forwarding") == "no"
    assert any("9.6p1" in l for l in lines if l.startswith("# SSHD_VERSION"))


def test_hosts_probe_three_of_three():
    doc = json.loads((EVID / "m2_hosts.json").read_text(encoding="utf-8"))
    assert doc["hosts_ok"] == 3
    banners = [r.get("banner", "") for r in doc["rows"] if r.get("port") in (2221, 2222)]
    assert len(banners) == 2 and all(b.startswith("SSH-2.0-") for b in banners)


def test_recheck_zero_failed():
    doc = json.loads((EVID / "l3_cve_fallback.json").read_text(encoding="utf-8"))
    assert doc["high"] == 0, "整改后高危 CVE 应为 0"