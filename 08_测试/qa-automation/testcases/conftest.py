# -*- coding: utf-8 -*-
"""qa-automation / testcases 公共 fixture。

非 HTTP 项目适配：
- 「接口」= `05_代码/make.py <target>` + `05_代码/scripts/*.py` 命令行契约（退出码 + 末行 RESULT）；
- 「账号/登录」不存在 → conftest 不做注册/登录取 token，只做**环境探活**，环境不就绪的 integration 用例如实 skip（CI 无 WSL/Docker 也能 collect + 跑非集成用例）；
- 所有用例不依赖历史业务数据：每条自己跑命令、自己断言「本次新输出」的 RESULT 行（不读旧 evidence 做现测结论）。
"""
from __future__ import annotations

import socket
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

import pytest

QA_DIR = Path(__file__).resolve().parents[1]          # 08_测试/qa-automation
PROJECT_DIR = QA_DIR.parent.parent                    # netops-security-lab
CODE_DIR = PROJECT_DIR / "05_代码"
if str(QA_DIR) not in sys.path:
    sys.path.insert(0, str(QA_DIR))

WSL_BASE = ["wsl", "-d", "Ubuntu-22.04", "-u", "root", "--"]
HOST_PORTS = {"host1_web_ssh": 2221, "host1_web_http": 8081, "host2_db_ssh": 2222, "host2_db_mysql": 3317}


def _tcp_ok(port: int, timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def _http_ok(url: str, timeout: float = 3.0) -> bool:
    try:
        with urlopen(url, timeout=timeout) as r:  # noqa: S310（本机 127.0.0.1 静态站）
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


@pytest.fixture(scope="session")
def env_state():
    """会话级环境探活：netns/OVS 是否就绪、Docker 主机容器是否就绪、资料站 8123 是否就绪。"""
    st = {"netns": False, "hosts": False, "docs": False}
    try:
        cp = subprocess.run(WSL_BASE + ["ip", "netns", "list"], capture_output=True, timeout=25)
        st["netns"] = cp.returncode == 0 and b"ns-office" in (cp.stdout or b"")
    except Exception:  # noqa: BLE001
        st["netns"] = False
    st["hosts"] = all(_tcp_ok(p) for p in HOST_PORTS.values())
    st["docs"] = _http_ok("http://127.0.0.1:8123/index.html")
    return st


@pytest.fixture
def require_netns(env_state):
    if not env_state["netns"]:
        pytest.skip("WSL Ubuntu-22.04 的 netns/OVS 未就绪（先 `make.py net-up` / `net-reset`）")


@pytest.fixture
def require_hosts(env_state):
    if not env_state["hosts"]:
        pytest.skip("Docker 主机容器未就绪（先起 Docker Desktop，再 `make.py hosts-up`）")


@pytest.fixture
def require_docs(env_state):
    if not env_state["docs"]:
        pytest.skip("资料站 8123 未就绪（`make.py docs` 后 `py -3.11 scripts/site_build.py --serve 8123`）")