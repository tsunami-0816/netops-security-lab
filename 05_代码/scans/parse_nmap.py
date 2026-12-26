#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析 Nmap XML 扫描结果（D-19 · T17）。

输入：evidence/l3_nmap_hosts.xml
输出：evidence/l3_nmap_summary.json（端口/状态/服务/产品/版本）+ 终端摘要
判据：open 端口 ≥ 1
用法：py -3.11 05_代码/scans/parse_nmap.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
EVID = CODE.parent / "evidence"
XML = EVID / "l3_nmap_hosts.xml"
OUT = EVID / "l3_nmap_summary.json"
TXT = EVID / "l3_nmap_hosts.txt"
PORTS = "2221,2222,8081,3317"
WIN_NMAP = Path(r"D:\Nmap\nmap.exe")


def run_scan() -> None:
    """在 Windows 侧执行 nmap.exe（本机 WSL 禁用 interop，/mnt/d 下 exe 不能在 WSL 内直接执行）。"""
    exe = str(WIN_NMAP) if WIN_NMAP.exists() else shutil.which("nmap")
    if not exe:
        raise FileNotFoundError("nmap 不可用（D:\\Nmap\\nmap.exe 不存在且 PATH 无 nmap）")
    cmd = [exe, "-Pn", "-n", "-sV", "--version-light", "--host-timeout", "150s",
           "-p", PORTS, "-oX", str(XML), "-oN", str(TXT), "127.0.0.1"]
    print(f"[parse_nmap] 执行扫描：{' '.join(cmd)}", flush=True)
    cp = subprocess.run(cmd, capture_output=True, timeout=240)
    out = (cp.stdout or b"").decode("utf-8", errors="replace") + "\n" + (cp.stderr or b"").decode("gbk", errors="replace")
    (EVID / "logs" / "nmap_stdout.txt").write_text(out, encoding="utf-8", errors="replace")
    print(f"[parse_nmap] nmap rc={cp.returncode}")


def main(argv: list) -> int:
    if "--scan" in argv:
        try:
            run_scan()
        except Exception as e:  # noqa: BLE001
            print(f"[parse_nmap] FAIL E-01 扫描执行失败：{e}")
            print("RESULT: FAIL E-01 missing=nmap")
            return 1
    if not XML.exists() or XML.stat().st_size == 0:
        print(f"[parse_nmap] FAIL E-04 缺少 {XML}（先跑 scans/run_nmap.sh）")
        print("RESULT: FAIL E-04 nmap_xml_missing")
        return 1
    tree = ET.parse(XML)
    root = tree.getroot()
    ports = []
    for host in root.iter("host"):
        addr = ""
        for a in host.iter("address"):
            if a.get("addrtype") == "ipv4":
                addr = a.get("addr")
        for p in host.iter("port"):
            svc = p.find("service")
            item = {
                "host": addr,
                "port": int(p.get("portid")),
                "protocol": p.get("protocol"),
                "state": (p.find("state").get("state") if p.find("state") is not None else "unknown"),
                "service": (svc.get("name") if svc is not None else ""),
                "product": (svc.get("product") if svc is not None else ""),
                "version": (svc.get("version") if svc is not None else ""),
                "extrainfo": (svc.get("extrainfo") if svc is not None else ""),
            }
            ports.append(item)
    ports.sort(key=lambda x: x["port"])
    summary = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "target": "127.0.0.1", "xml": str(XML.name), "open_count": sum(1 for p in ports if p["state"] == "open"), "ports": ports}
    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[parse_nmap] {len(ports)} ports parsed, open={summary['open_count']}")
    for p in ports:
        print(f"  {p['port']:<5}/{p['protocol']:<4} {p['state']:<7} {p['service']:<8} {p['product']} {p['version']} {p['extrainfo']}".rstrip())
    if summary["open_count"] >= 1:
        print(f"RESULT: PASS nmap_open={summary['open_count']} ports={[p['port'] for p in ports if p['state'] == 'open']}")
        return 0
    print("RESULT: FAIL E-05 nmap_open=0")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))