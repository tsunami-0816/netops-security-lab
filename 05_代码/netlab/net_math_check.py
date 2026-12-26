#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""net_math_check.py — 15 条网络计算校验（T09 / D-09）。

用例（netlab/math_cases.json）：
  subnet ×5：给 ip/prefix，算网络地址、广播地址、可用主机数 —— 与期望值比对；
  route  ×5：给目的地址 + 路由表（前缀,出接口），按最长前缀匹配选出出接口 —— 与期望一致；
  nat    ×5：给 inside(ip:port) 与 public(ip:port)，验证出向 SNAT 改写 src→public、
             回包 DNAT 改写 dst→inside，两个方向都要对上。
非法输入（IP 非法 / prefix 越界 / 字段缺失）→ 该条判 FAIL 并指明行号，不崩溃（E-06）。
输出末行：RESULT: PASS cases=15/15 或 RESULT: FAIL E-05 cases=x/15 failed=...
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = HERE / "math_cases.json"


def check_subnet(c: dict) -> tuple[bool, str]:
    try:
        net = ipaddress.IPv4Network(f"{c['ip']}/{c['prefix']}", strict=False)
    except (KeyError, ValueError) as e:
        return False, f"非法输入: {e}"
    hosts = net.num_addresses - 2 if net.prefixlen < 31 else net.num_addresses
    ok = (str(net.network_address) == c["network"]
          and str(net.broadcast_address) == c["broadcast"]
          and hosts == c["hosts"])
    return ok, f"network={net.network_address} broadcast={net.broadcast_address} hosts={hosts}"


def check_route(c: dict) -> tuple[bool, str]:
    try:
        dest = ipaddress.IPv4Address(c["dest"])
        best = None
        for cidr, iface in c["routes"]:
            net = ipaddress.IPv4Network(cidr, strict=False)
            if dest in net:
                if best is None or net.prefixlen > best[1]:
                    best = (iface, net.prefixlen)
    except (KeyError, ValueError) as e:
        return False, f"非法输入: {e}"
    if best is None:
        return False, "无匹配路由"
    ok = (best[0] == c["expect_iface"] and best[1] == c["expect_prefix"])
    return ok, f"longest={best[1]} via={best[0]}"


def _snat(pkt: dict, mapping: dict) -> dict:
    """出向：src 由 inside 改写为 public（MASQUERADE 等价）。"""
    out = dict(pkt)
    if pkt["src_ip"] == mapping["inside_ip"] and pkt["src_port"] == mapping["inside_port"]:
        out["src_ip"], out["src_port"] = mapping["public_ip"], mapping["public_port"]
    return out


def _dnat_reply(pkt: dict, mapping: dict) -> dict:
    """回包：dst 由 public 改回 inside。"""
    out = dict(pkt)
    if pkt["dst_ip"] == mapping["public_ip"] and pkt["dst_port"] == mapping["public_port"]:
        out["dst_ip"], out["dst_port"] = mapping["inside_ip"], mapping["inside_port"]
    return out


def check_nat(c: dict) -> tuple[bool, str]:
    try:
        inside = {"src_ip": c["inside_ip"], "src_port": int(c["inside_port"]), "dst_ip": "198.51.100.9", "dst_port": 80}
        out = _snat(inside, c)
        ok_out = out["src_ip"] == c["public_ip"] and out["src_port"] == int(c["public_port"])
        reply = {"src_ip": c["public_ip"], "src_port": int(c["public_port"]), "dst_ip": c["public_ip"], "dst_port": int(c["public_port"])}
        back = _dnat_reply(reply, c)
        ok_back = back["dst_ip"] == c["inside_ip"] and back["dst_port"] == int(c["inside_port"])
    except (KeyError, ValueError, TypeError) as e:
        return False, f"非法输入: {e}"
    return (ok_out and ok_back), f"out={out['src_ip']}:{out['src_port']} back={back['dst_ip']}:{back['dst_port']}"


def main() -> int:
    ap = argparse.ArgumentParser(description="15 条网络计算用例校验")
    ap.add_argument("--cases", default=str(CASES))
    args = ap.parse_args()
    try:
        data = json.loads(Path(args.cases).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"RESULT: FAIL E-06 用例文件读不到或非法 JSON: {e}")
        return 1

    plan = [("subnet", check_subnet), ("route", check_route), ("nat", check_nat)]
    total = passed = 0
    failed = []
    for key, fn in plan:
        for i, case in enumerate(data.get(key, []), 1):
            total += 1
            cid = case.get("id", f"{key}-{i}") if isinstance(case, dict) else f"{key}-{i}"
            ok, detail = fn(case) if isinstance(case, dict) else (False, "用例不是对象")
            if ok:
                passed += 1
                print(f"  [PASS] {cid} ({key}) {detail}")
            else:
                failed.append(f"{cid}@{key}[{i}]")
                print(f"  [FAIL] {cid} ({key}) {detail}")

    if total == 0:
        print("RESULT: FAIL E-06 cases=0")
        return 1
    if passed == total:
        print(f"RESULT: PASS cases={passed}/{total}")
        return 0
    print(f"RESULT: FAIL E-05 cases={passed}/{total} failed={'/'.join(failed)}")
    return 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())