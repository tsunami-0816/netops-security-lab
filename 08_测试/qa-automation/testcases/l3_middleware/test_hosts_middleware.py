# -*- coding: utf-8 -*-
"""L3 中间件集成测试 · Docker 主机容器（sshd / MySQL / HTTP）真实连接断言。

说明（测试金字塔 L3 适配）：本项目无 Testcontainers 式把中间件在用例内拉起（共享容器由 `make.py hosts-up`
统一起，Docker Desktop 需手动运行），故 L3 采用「已起好的真实容器 + 真实 TCP/HTTP 连接断言」，
未就绪时整层 skip。断言落到**协议回包的业务字段**（banner 版本号 / MySQL 握手版本 / Server 头），不只断端口通。
"""
from __future__ import annotations

import socket
from urllib.request import urlopen

import pytest

pytestmark = [pytest.mark.integration, pytest.mark.l3]

HOST = "127.0.0.1"


def _banner(port: int, read_bytes: int = 128, timeout: float = 2.5) -> str:
    with socket.create_connection((HOST, port), timeout=timeout) as s:
        s.settimeout(timeout)
        try:
            data = s.recv(read_bytes)
        except socket.timeout:
            data = b""
    return data.decode("latin-1", errors="replace")


# ---------- 正向 ----------

def test_host1_sshd_banner_is_hardened_9_6p1(require_hosts):
    b = _banner(2221)
    assert b.startswith("SSH-2.0-OpenSSH_"), f"非 SSH banner：{b!r}"
    assert "OpenSSH_9.6p1" in b, f"host1-web 应为整改后 9.6p1，实际：{b!r}"
    assert "8.9p1" not in b


def test_host2_mysql_greeting_is_hardened_8_0_41(require_hosts):
    g = _banner(3317, 256)
    assert "8.0.41" in g, f"host2-db MySQL 应为整改后 8.0.41，实际：{g!r}"
    assert "8.0.36" not in g


def test_host1_web_http_returns_200_with_server_header(require_hosts):
    with urlopen("http://127.0.0.1:8081/", timeout=3) as r:  # noqa: S310（本机）
        body = r.read().decode("utf-8", errors="replace")
        assert r.status == 200
        assert r.headers.get("Server", "") == "lab-web", f"Server 头应为去版本后的 lab-web：{r.headers.get('Server')!r}"
    assert len(body) > 0


# ---------- 反向 / 边界 ----------

def test_host2_sshd_banner_is_also_9_6p1_boundary(require_hosts):
    b = _banner(2222)
    assert "OpenSSH_9.6p1" in b, f"host2-db sshd 也应 9.6p1，实际：{b!r}"


def test_web_server_header_exposes_no_version_negative(require_hosts):
    # 反向断言：基线项 O-08（Server 头暴露版本）整改后 Server 头必须是固定串 lab-web，不得带 nginx/x.y.z 版本号
    with urlopen("http://127.0.0.1:8081/", timeout=3) as r:  # noqa: S310（本机）
        server = r.headers.get("Server", "")
        ctype = r.headers.get("Content-Type", "")
    assert server == "lab-web", f"Server 头不应暴露版本：{server!r}"
    assert not any(ch.isdigit() for ch in server), f"Server 头含数字（疑似版本号）：{server!r}"
    assert "text/html" in ctype and "utf-8" in ctype.lower()


def test_http_empty_request_still_gets_200_boundary(require_hosts):
    # 边界：直接发裸 TCP（不带 Host/UA）—— mock web 只回首页，不崩溃且 200
    with socket.create_connection((HOST, 8081), timeout=2.5) as s:
        s.settimeout(2.5)
        s.sendall(b"GET / HTTP/1.0\r\n\r\n")
        data = s.recv(128).decode("latin-1", errors="replace")
    assert data.startswith("HTTP/1.1 200 OK"), f"裸请求应得 200 首行：{data[:60]!r}"