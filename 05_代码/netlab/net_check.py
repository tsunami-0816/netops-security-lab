#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""net_check.py — L1 连通性/隔离断言（T07 / D-07 / C01 C02）。

6 条用例（3 通 + 3 禁）：
  A1 ns-office → ns-dev    ping             期望 reachable
  A2 ns-office → ns-guest  ping             期望 reachable
  A3 ns-dev    → ns-office ping             期望 reachable
  A4 ns-guest  → ns-dev    ping             期望 blocked（无应答超时）
  A5 ns-guest  → ns-dev    TCP:80 (/dev/tcp) 期望 blocked（**必须是被 DROP 丢包的 timeout**，rc=124；连接被拒 rc=1 不算通过）
  A6 ns-guest  → ns-dev    HTTP (curl)       期望 blocked（**必须是 curl 超时 rc=28**；连接被拒 rc=7 不算通过）

为什么 A5/A6 要区分「超时」与「被拒」：ns-dev 上没有 80 端口监听；若 ACL 被误删，连接会被秒拒（rc=1 / curl 7），
只断言「不通」会把「ACL 不存在」误判为「ACL 生效」。被 DROP 丢包的特征是 SYN 无应答 → 打到 timeout。

计数快照（D-05 验收「计数器 ≥1 次命中」）：6 条用例跑完后抓一次
  `ip netns exec ns-edge iptables -L FORWARD -v -n -x` → 覆盖写 evidence/l1_acl_counters.txt
（netlab.sh up 时的全 0 快照另存 evidence/l1_acl_counters_before.txt），并断言 vlan30→vlan20 DROP 规则 pkts ≥ 1。

跨平台：Windows 下通过 `wsl -d Ubuntu-22.04 -u root -- ip netns exec ...` 进 WSL 的 netns；
WSL 内（Linux）直接 `ip netns exec ...`。
输出：末行 `RESULT: PASS connectivity=6/6 acl_drop_pkts=N` 或 `RESULT: FAIL E-05 ...`；
      JSON 写 evidence/l1_connectivity_BEFORE.json（--out 可改）。
退出码：0 全部符合预期且 DROP 计数 ≥1；1 有用例不符 / 计数为 0 / 前置未起（E-04）。
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
EVIDENCE = PROJECT / "evidence"
DISTRO = "Ubuntu-22.04"

NS_OFFICE, NS_DEV, NS_GUEST, NS_EDGE = "ns-office", "ns-dev", "ns-guest", "ns-edge"
IP_OFFICE, IP_DEV, IP_GUEST = "10.10.10.10", "10.10.20.10", "10.10.30.10"

# 期望的 6 条 ACL 规则（与 netlab.sh 的 acl 段一致）：(in, out, target)
EXPECTED_RULES = [
    ("vlan30", "vlan20", "DROP"),
    ("vlan20", "vlan30", "DROP"),
    ("vlan10", "vlan20", "ACCEPT"),
    ("vlan20", "vlan10", "ACCEPT"),
    ("vlan10", "vlan30", "ACCEPT"),
    ("vlan30", "vlan10", "ACCEPT"),
]


def ns_cmd(ns: str, *cmd: str) -> list[str]:
    """把一条命令包进指定 netns 执行。"""
    base = ["ip", "netns", "exec", ns, *cmd]
    if platform.system() == "Windows":
        return ["wsl", "-d", DISTRO, "-u", "root", "--", *base]
    return base


def _has_wsl() -> bool:
    return shutil.which("wsl") is not None


def probe_ping(src: str, dst_ip: str, timeout: int = 12) -> tuple[str, str]:
    """返回 (state, detail)；state ∈ reachable / timeout / refused / error。"""
    try:
        cp = subprocess.run(ns_cmd(src, "ping", "-c", "1", "-W", "2", dst_ip),
                            capture_output=True, text=True, timeout=timeout)
        out = (cp.stdout or cp.stderr or "").strip()
        tail = out.splitlines()[-1] if out else ""
        if cp.returncode == 0:
            return "reachable", tail
        if cp.returncode == 1:
            return "timeout", f"rc=1 {tail}"
        return "error", f"rc={cp.returncode} {tail}"
    except subprocess.TimeoutExpired:
        return "timeout", "timeout(proc)"


def probe_tcp(src: str, dst_ip: str, port: int = 80, timeout: int = 10) -> tuple[str, str]:
    """TCP 连接探测：rc=0 通；rc=124 被 DROP 丢包超时；rc=1 被拒（RST / 无监听）。"""
    try:
        cp = subprocess.run(ns_cmd(src, "timeout", "3", "bash", "-c", f"exec 3<>/dev/tcp/{dst_ip}/{port}"),
                            capture_output=True, text=True, timeout=timeout)
        rc = cp.returncode
        if rc == 0:
            return "reachable", "rc=0"
        if rc == 124:
            return "timeout", "rc=124(timeout)"
        if rc == 1:
            return "refused", "rc=1(refused)"
        return "error", f"rc={rc}"
    except subprocess.TimeoutExpired:
        return "timeout", "timeout(proc)"


def probe_http(src: str, dst_ip: str, timeout: int = 10) -> tuple[str, str]:
    """HTTP 探测：curl rc=0 通；rc=28 超时（DROP）；rc=7 连接被拒。"""
    try:
        cp = subprocess.run(ns_cmd(src, "curl", "-s", "-o", "/dev/null", "--max-time", "3", f"http://{dst_ip}/"),
                            capture_output=True, text=True, timeout=timeout)
        rc = cp.returncode
        if rc == 0:
            return "reachable", "curl_rc=0"
        if rc == 28:
            return "timeout", "curl_rc=28(timeout)"
        if rc == 7:
            return "refused", "curl_rc=7(refused)"
        return "error", f"curl_rc={rc}"
    except subprocess.TimeoutExpired:
        return "timeout", "timeout(proc)"


CASES = [
    ("A1", "office→dev ping", NS_OFFICE, IP_DEV, "ping", True),
    ("A2", "office→guest ping", NS_OFFICE, IP_GUEST, "ping", True),
    ("A3", "dev→office ping", NS_DEV, IP_OFFICE, "ping", True),
    ("A4", "guest→dev ping（ACL 禁）", NS_GUEST, IP_DEV, "ping", False),
    ("A5", "guest→dev TCP:80（ACL 禁，须 DROP 超时）", NS_GUEST, IP_DEV, "tcp", False),
    ("A6", "guest→dev HTTP（ACL 禁，须 DROP 超时）", NS_GUEST, IP_DEV, "http", False),
]


def netns_ready() -> bool:
    try:
        cp = subprocess.run(ns_cmd(NS_OFFICE, "true"), capture_output=True, timeout=15)
        return cp.returncode == 0
    except Exception:
        return False


def snapshot_acl_counters() -> dict:
    """流量后抓一次 ns-edge FORWARD 计数快照 → evidence/l1_acl_counters.txt，并解析出每条规则 pkts。"""
    info = {"file": "evidence/l1_acl_counters.txt", "at": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "rules": [], "drop_vlan30_to_vlan20_pkts": 0, "hit": False, "rules_complete": False, "error": None}
    try:
        cp = subprocess.run(ns_cmd(NS_EDGE, "iptables", "-L", "FORWARD", "-v", "-n", "-x"),
                            capture_output=True, text=True, timeout=30)
        text = (cp.stdout or "") + (cp.stderr or "")
        if cp.returncode != 0:
            info["error"] = f"iptables rc={cp.returncode}: {text.strip()[:200]}"
        EVIDENCE.mkdir(parents=True, exist_ok=True)
        (EVIDENCE / "l1_acl_counters.txt").write_text(text, encoding="utf-8")
        rules = []
        for line in text.splitlines():
            parts = line.split()
            if len(parts) >= 9 and parts[0].isdigit() and parts[1].isdigit() and parts[2] in ("DROP", "ACCEPT"):
                try:
                    pkts, bts = int(parts[0]), int(parts[1])
                except ValueError:
                    continue
                r = {"pkts": pkts, "bytes": bts, "target": parts[2], "proto": parts[3],
                     "in": parts[5], "out": parts[6]}
                rules.append(r)
        info["rules"] = rules
        found = {(r["in"], r["out"], r["target"]) for r in rules}
        info["rules_complete"] = all(t in found for t in EXPECTED_RULES)
        drop = [r for r in rules if r["in"] == "vlan30" and r["out"] == "vlan20" and r["target"] == "DROP"]
        info["drop_vlan30_to_vlan20_pkts"] = sum(r["pkts"] for r in drop)
        info["hit"] = info["drop_vlan30_to_vlan20_pkts"] >= 1
    except Exception as exc:  # noqa: BLE001
        info["error"] = f"{type(exc).__name__}: {exc}"
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description="L1 连通性/隔离断言（6 条）+ ACL 计数取证")
    ap.add_argument("--out", default=str(EVIDENCE / "l1_connectivity_BEFORE.json"))
    ap.add_argument("--json", action="store_true", help="只输出 JSON 行（供 pytest 读取）")
    args = ap.parse_args()

    if platform.system() == "Windows" and not _has_wsl():
        print("RESULT: FAIL E-01 缺 wsl（Windows 需 WSL2 Ubuntu-22.04）")
        return 1
    if not netns_ready():
        print("RESULT: FAIL E-04 网络命名空间未就绪（先跑 py -3.11 make.py net-up）")
        return 1

    results = []
    ok = 0
    for cid, name, src, dst, kind, expect_reachable in CASES:
        if kind == "ping":
            state, detail = probe_ping(src, dst)
        elif kind == "tcp":
            state, detail = probe_tcp(src, dst, 80)
        else:
            state, detail = probe_http(src, dst)
        actual = "reachable" if state == "reachable" else "blocked"
        if expect_reachable:
            passed = (state == "reachable")
            blocked_by = None
        else:
            # 禁止类：必须是 DROP 丢包导致的超时（ping 无应答 / TCP rc=124 / curl rc=28）；被拒不等于被 ACL 拦
            passed = (state == "timeout")
            blocked_by = "timeout(DROP)" if state == "timeout" else f"{state}(非超时，判别不足)"
        ok += int(passed)
        results.append({
            "id": cid, "name": name, "from": src, "to": dst, "probe": kind,
            "expect": "reachable" if expect_reachable else "blocked",
            "actual": actual, "state": state, "blocked_by": blocked_by,
            "pass": passed, "detail": detail[:120],
        })
        if not args.json:
            extra = f" [{blocked_by}]" if blocked_by else ""
            print(f"  [{'PASS' if passed else 'FAIL'}] {cid} {name}: expect={'通' if expect_reachable else '不通'} "
                  f"actual={'通' if actual == 'reachable' else '不通'} ({detail[:60]}){extra}")

    counters = snapshot_acl_counters()
    if not args.json:
        print(f"  [ACL 计数] rules={len(counters['rules'])} complete={counters['rules_complete']} "
              f"drop(vlan30→vlan20) pkts={counters['drop_vlan30_to_vlan20_pkts']} hit={counters['hit']} "
              f"→ {counters['file']}")

    out = {
        "at": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "cases": results,
        "connectivity": f"{ok}/{len(CASES)}",
        "acl_counters": counters,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.json:
        print(json.dumps(out, ensure_ascii=False))

    problems = []
    if ok != len(CASES):
        failed = [r["id"] for r in results if not r["pass"]]
        problems.append(f"failed={'/'.join(failed)}")
    if not counters["hit"]:
        problems.append(f"acl_drop_counters={counters['drop_vlan30_to_vlan20_pkts']}(<1)")
    if counters["error"]:
        problems.append(f"counters_error={counters['error']}")
    if not problems:
        print(f"RESULT: PASS connectivity={ok}/{len(CASES)} acl_drop_pkts={counters['drop_vlan30_to_vlan20_pkts']}")
        return 0
    print(f"RESULT: FAIL E-05 connectivity={ok}/{len(CASES)} {' '.join(problems)}")
    return 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())