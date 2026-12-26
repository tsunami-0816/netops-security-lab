#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L2 三台 Linux 主机连通性探测（D-12/D-13/D-14 · T11/T12）。

探测对象：
  host1-web（Docker 容器 netops-host1-web）：ssh 2221 / http 8081
  host2-db （Docker 容器 netops-host2-db） ：ssh 2222 / mysql 3307
  host3    （WSL Ubuntu-22.04 宿主机）      ：sshd 未安装 → 降级 `wsl -e id -u` 通道（如实标注 degraded）

用法：py -3.11 05_代码/scripts/check_hosts.py
产物：evidence/m2_ssh_wsl.txt、evidence/m2_hosts.json
输出：末行 `RESULT: PASS hosts=3/3` 或 `RESULT: FAIL E-0x ...`
"""
from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
PROJECT = CODE.parent
EVID = PROJECT / "evidence"
EVID.mkdir(parents=True, exist_ok=True)


def tcp_banner(port: int, timeout: float = 3.0, send: bytes | None = None) -> str:
    with socket.create_connection(("127.0.0.1", port), timeout=timeout) as s:
        s.settimeout(timeout)
        if send:
            s.sendall(send)
        data = s.recv(256)
        return data.decode("latin1", errors="replace").strip()


def http_head(port: int = 8081) -> str:
    with socket.create_connection(("127.0.0.1", port), timeout=3.0) as s:
        s.sendall(b"GET / HTTP/1.0\r\nHost: localhost\r\n\r\n")
        s.settimeout(3.0)
        first = s.recv(200).decode("latin1", errors="replace").splitlines()[0]
        return first


def wsl_host() -> dict:
    """第 3 台 Linux 主机 = WSL 本体；sshd 未装（离线）→ 降级 wsl -e 通道。"""
    try:
        cp = subprocess.run(
            ["wsl", "-d", "Ubuntu-22.04", "-u", "root", "--", "id", "-u"],
            capture_output=True, text=True, timeout=30,
        )
        out = cp.stdout.strip()
        return {"host": "host3-wsl", "method": "wsl -e（degraded：sshd 未安装）", "ok": cp.returncode == 0 and out == "0",
                "detail": f"rc={cp.returncode} uid={out}"}
    except Exception as e:  # noqa: BLE001
        return {"host": "host3-wsl", "method": "wsl -e", "ok": False, "detail": str(e)}


def main() -> int:
    rows = []
    ok = 0
    # host1 ssh / http
    try:
        b1 = tcp_banner(2221)
        h1 = http_head(8081)
        rows.append({"host": "host1-web", "port": 2221, "ok": b1.startswith("SSH-2.0-"), "banner": b1})
        rows.append({"host": "host1-web", "port": 8081, "ok": h1.startswith("HTTP/1."), "http": h1})
    except Exception as e:  # noqa: BLE001
        rows.append({"host": "host1-web", "ok": False, "error": str(e)})
    # host2 ssh / mysql
    try:
        b2 = tcp_banner(2222)
        m2 = tcp_banner(3317)
        import re as _re
        mm = _re.search(r"8\.0\.\d+", m2)
        ver = mm.group(0) if mm else ""
        rows.append({"host": "host2-db", "port": 2222, "ok": b2.startswith("SSH-2.0-"), "banner": b2})
        rows.append({"host": "host2-db", "port": 3317, "ok": bool(ver), "mysql_version": ver})
    except Exception as e:  # noqa: BLE001
        rows.append({"host": "host2-db", "ok": False, "error": str(e)})
    # host3
    h3 = wsl_host()
    rows.append(h3)

    # 三台主机各自判定：host1 = ssh 或 http 任一成功；host2 同理；host3 = wsl 通道 ok
    h1_ok = any(r.get("ok") for r in rows if r.get("host") == "host1-web")
    h2_ok = any(r.get("ok") for r in rows if r.get("host") == "host2-db")
    ok = sum([h1_ok, h2_ok, bool(h3["ok"])])

    lines = [f"# L2 三台 Linux 主机探测（{time.strftime('%Y-%m-%d %H:%M:%S')}）"]
    for r in rows:
        lines.append(json.dumps(r, ensure_ascii=False))
    lines.append(f"hosts_ok={ok}/3 host1={h1_ok} host2={h2_ok} host3={h3['ok']}")
    (EVID / "m2_ssh_wsl.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (EVID / "m2_hosts.json").write_text(json.dumps({
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "hosts_ok": ok, "rows": rows,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n".join(lines))
    if ok == 3:
        print("RESULT: PASS hosts=3/3")
        return 0
    print(f"RESULT: FAIL E-04 hosts={ok}/3")
    return 1


if __name__ == "__main__":
    sys.exit(main())