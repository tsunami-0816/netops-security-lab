#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""netops-security-lab 主机最小协议应答器（D-12 / D-13 · T11）。

角色（环境变量 ROLE）：
  web → 监听 22（SSH banner）+ 80（HTTP 首页）
  db  → 监听 22（SSH banner）+ 3306（MySQL 握手包）

MOCK: 离线环境拿不到 openssh-server / nginx / mysql 容器（docker 只有 python:3.11-slim 等本地镜像，
      无外网无法 apk/apt 安装）。这里只回放各协议的第一个报文，供 Nmap 版本识别 / 基线核查 / 漏洞匹配使用。
      上线前替换：host1-web = nginx:1.27-alpine + openssh-server；host2-db = mysql:8 + openssh-server。
"""
import os
import socket
import struct
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
SSHD_CONFIG = HERE / "sshd_config"
WEB_ROOT = HERE / "web_root"


def sshd_version() -> str:
    """从 sshd_config 的 `# SSHD_VERSION` 注释读取版本号（整改脚本会改写这一行）。"""
    try:
        for line in SSHD_CONFIG.read_text(encoding="utf-8").splitlines():
            if line.startswith("# SSHD_VERSION"):
                return line.split(None, 2)[2].strip()
    except OSError:
        pass
    return "OpenSSH_8.9p1 Ubuntu-3ubuntu0.10"


def serve_ssh(port: int = 22) -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(16)
    while True:
        conn, _ = srv.accept()
        try:
            conn.settimeout(1.0)
            conn.sendall(("SSH-2.0-" + sshd_version() + "\r\n").encode())
            try:
                conn.recv(256)
            except OSError:
                pass
        finally:
            conn.close()


def serve_http(port: int = 80) -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(16)
    while True:
        conn, _ = srv.accept()
        try:
            conn.settimeout(1.0)
            conn.recv(1024)
            body = (WEB_ROOT / "index.html").read_text(encoding="utf-8", errors="replace")
            resp = (
                "HTTP/1.1 200 OK\r\n"
                "Server: lab-web\r\n"  # 基线检查 O-08：Server 头暴露版本 → 整改后改为 lab-web
                "Content-Type: text/html; charset=utf-8\r\n"
                f"Content-Length: {len(body.encode())}\r\n"
                "Connection: close\r\n\r\n" + body
            )
            conn.sendall(resp.encode())
        except OSError:
            pass
        finally:
            conn.close()


def serve_mysql(port: int = 3306) -> None:
    """最小 MySQL 4.1+ 握手包（protocol 10），供 Nmap 识别 product/version。"""
    payload = b"\x0a" + b"8.0.41\x00" + struct.pack("<I", 1) + b"12345678\x00"
    payload += b"\xff\xf7" + b"\x21\x02\x00\x0f\x80\x15" + b"\x00" * 10
    payload += b"mysql_native_password\x00"
    pkt = struct.pack("<I", len(payload))[:3] + b"\x00" + payload
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(16)
    while True:
        conn, _ = srv.accept()
        try:
            conn.settimeout(1.0)
            conn.sendall(pkt)
            try:
                conn.recv(256)
            except OSError:
                pass
        finally:
            conn.close()


def main() -> None:
    role = os.environ.get("ROLE", "web")
    threads = [threading.Thread(target=serve_ssh, args=(int(os.environ.get("SSH_PORT", "22")),))]
    if role == "db":
        threads.append(threading.Thread(target=serve_mysql))
    else:
        threads.append(threading.Thread(target=serve_http))
    for t in threads:
        t.daemon = True
        t.start()
    print(f"[mock_services] role={role} sshd={sshd_version()} started", flush=True)
    for t in threads:
        t.join()


if __name__ == "__main__":
    main()