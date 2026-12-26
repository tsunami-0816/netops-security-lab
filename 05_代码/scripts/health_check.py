#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""8 项健康检查（D-44 · T29）。

指标（8 项）：netns4 / datapath / dnsmasq×3 / sshd 2221 / sshd 2222 / docs 8123 / nmap / docker
状态：UP / DOWN / DEGRADED（降级但已登记：如 dnsmasq 未装、5B 资料站未建）
判据：核心 4 项（netns4 / datapath / sshd2221 / sshd2222）必须 UP，且 UP ≥ 6
输出：evidence/health.json + 终端表
用法：py -3.11 05_代码/scripts/health_check.py
"""
from __future__ import annotations

import json
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
PROJECT = CODE.parent
EVID = PROJECT / "evidence"
WSL = ["wsl", "-d", "Ubuntu-22.04", "-u", "root", "--"]


def wsl_out(*cmd: str, timeout: int = 20) -> str:
    try:
        cp = subprocess.run(WSL + list(cmd), capture_output=True, text=True, timeout=timeout)
        return (cp.stdout or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def tcp(port: int, timeout: float = 2.0) -> str:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout) as s:
            s.settimeout(timeout)
            return s.recv(128).decode("latin1", errors="replace").strip()
    except Exception as e:  # noqa: BLE001
        return "ERR:" + str(e)


def main() -> int:
    items = []

    def add(name, ok_status, detail):
        items.append({"name": name, "status": ok_status, "detail": detail})

    # 1 netns4
    ns = wsl_out("ip", "netns", "list").split()
    have = [n for n in ("ns-office", "ns-dev", "ns-guest", "ns-edge") if n in ns]
    add("netns4", "UP" if len(have) == 4 else "DOWN", f"{len(have)}/4 {have}")
    # 2 datapath
    dp = EVID / "l1_datapath.txt"
    dp_val = dp.read_text(encoding="utf-8", errors="replace").strip().splitlines()[0] if dp.exists() else ""
    link = wsl_out("ip", "-d", "link", "show", "br-core")
    # 2026-12-26 第 6 步冒烟修复：OVS kernel datapath 的 br-core 在 `ip -d link` 里是 `openvswitch` 类型
    #（旧判据只认 "bridge" / "ovs-system"，OVS 装上后 datapath 被误报 DOWN）。
    if "bridge" in link or "ovs-system" in link or "openvswitch" in link:
        kind = "bridge" if "bridge" in link else "ovs"
        add("datapath", "UP", f"datapath={dp_val or 'unknown'} ({kind})")
    else:
        add("datapath", "DOWN", f"bridge br-core 不存在（datapath={dp_val or 'unknown'}）")
    # 3 dnsmasq x3
    ps = wsl_out("pgrep", "-a", "dnsmasq")
    if "dnsmasq" in ps:
        add("dnsmasq_x3", "UP", f"running: {len([l for l in ps.splitlines() if 'dnsmasq' in l])} 进程")
    elif shutil.which("dnsmasq") or "dnsmasq" in wsl_out("which", "dnsmasq"):
        add("dnsmasq_x3", "DOWN", "已安装但未运行（netlab.sh up 会起 3 个实例）")
    else:
        add("dnsmasq_x3", "DEGRADED", "WSL 未安装 dnsmasq（离线 E-01 级降级；配置已备 netlab/dnsmasq/vlan10-30.conf）")
    # 4/5 sshd
    b1 = tcp(2221)
    add("sshd_2221", "UP" if b1.startswith("SSH-2.0-") else "DOWN", b1[:60])
    b2 = tcp(2222)
    add("sshd_2222", "UP" if b2.startswith("SSH-2.0-") else "DOWN", b2[:60])
    # 6 docs 8123
    try:
        with socket.create_connection(("127.0.0.1", 8123), timeout=1.5) as s:
            s.sendall(b"GET / HTTP/1.0\r\nHost: localhost\r\n\r\n")
            head = s.recv(64).decode("latin1", errors="replace").splitlines()[0]
        add("docs_8123", "UP" if "200" in head else "DOWN", head)
    except Exception:  # noqa: BLE001
        add("docs_8123", "DOWN", "未监听（先 make.py docs 构建，再 py -3.11 05_代码/scripts/site_build.py --serve 8123）")
    # 7 nmap
    nm = Path(r"D:\Nmap\nmap.exe")
    add("nmap", "UP" if nm.exists() else "DOWN", str(nm) if nm.exists() else "D:\\Nmap\\nmap.exe 不存在")
    # 8 docker hosts
    try:
        cp = subprocess.run(["docker", "ps", "--filter", "name=netops-host", "--format", "{{.Names}}"],
                            capture_output=True, text=True, timeout=20)
        names = [x for x in cp.stdout.split() if x]
        add("docker_hosts", "UP" if len(names) >= 2 else "DOWN", ",".join(names) or "无 netops-host 容器")
    except Exception as e:  # noqa: BLE001
        add("docker_hosts", "DOWN", str(e))

    core = {"netns4", "datapath", "sshd_2221", "sshd_2222"}
    up = sum(1 for i in items if i["status"] == "UP")
    down = sum(1 for i in items if i["status"] == "DOWN")
    core_ok = all(i["status"] == "UP" for i in items if i["name"] in core)
    doc = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "items": len(items), "up": up, "down": down,
           "degraded": len(items) - up - down, "core_ok": core_ok, "checks": items}
    EVID.mkdir(parents=True, exist_ok=True)
    (EVID / "health.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    for i in items:
        print(f"  [{i['status']:<8}] {i['name']:<12} {i['detail']}")
    ok = core_ok and up >= 6
    print(f"RESULT: {'PASS' if ok else 'FAIL E-04'} health up={up}/8 degraded={doc['degraded']} down={down} core_ok={core_ok}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())