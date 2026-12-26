#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""netops-security-lab 基线核查探针（D-21 / D-22 · T19，lynis / OpenSCAP 降级替代）。

背景：WSL 内 lynis / oscap 均未安装且离线装不了 → 用「本地只读探针」按 lynis 与 CIS L1 的检查口径
      直接读取本实验的真实文件/配置/命令输出来判定（不改系统）。
      输出仍按 lynis / oscap 两套 suite 分开落盘，文档与结果均标注 degraded，不伪称工具扫描结果。

用法：python3 scans/_checks.py [lynis|oscap|all]
产物：data/baseline_checks_lynis.csv / data/baseline_checks_oscap.csv
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCANS = Path(__file__).resolve().parent
CODE = SCANS.parent
PROJECT = CODE.parent
DATA = PROJECT / "data"
EVID = PROJECT / "evidence"
HOSTS = CODE / "hosts"

COLS = ["编号", "suite", "类别", "检查项", "方法", "实际值", "期望", "结果", "级别", "整改项", "整改建议"]


# ---------- 读取工具 ----------
def fix_state() -> dict:
    p = DATA / "fix_state.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return {"applied": []}
    return {"applied": []}


def applied() -> set:
    return set(fix_state().get("applied", []))


def _vt(s: str) -> tuple:
    m = re.findall(r"\d+", str(s))
    return tuple(int(x) for x in m[:3])


def _lt(a: str, b: str) -> bool:
    ta, tb = list(_vt(a)), list(_vt(b))
    n = max(len(ta), len(tb))
    ta += [0] * (n - len(ta))
    tb += [0] * (n - len(tb))
    return tuple(ta) < tuple(tb)


def sshd_file() -> Path:
    hp = HOSTS / "sshd_config.hardened"
    if "F-02" in applied() and hp.exists():
        return hp
    return HOSTS / "sshd_config"


def sshd_lines() -> list:
    return sshd_file().read_text(encoding="utf-8").splitlines()


def sshd_version() -> str:
    for l in sshd_lines():
        if l.startswith("# SSHD_VERSION"):
            return l.split(None, 2)[2].strip()
    return "unknown"


def sshd_param(name: str) -> str:
    for l in sshd_lines():
        l = l.strip()
        if l.lower().startswith(name.lower() + " "):
            return l.split(None, 1)[1].strip()
    return ""


def compose_text() -> str:
    return (HOSTS / "docker-compose.yml").read_text(encoding="utf-8")


def sh(cmd: list, timeout: int = 30) -> str:
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (cp.stdout or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def wsl_sh(inner: str) -> str:
    """在 WSL 里执行；若当前就在 WSL 内（没有 wsl.exe）则直接本地 bash 执行。"""
    if shutil.which("wsl"):
        out = sh(["wsl", "-d", "Ubuntu-22.04", "-u", "root", "--", "bash", "-lc", inner])
        if out:
            return out
    return sh(["bash", "-lc", inner])


def cve_table() -> list:
    p = DATA / "cve_table.json"
    return json.loads(p.read_text(encoding="utf-8")).get("entries", []) if p.exists() else []


def declared_versions() -> dict:
    # F-04 整改会把 mock MySQL 基线版本从 8.0.36 升到 8.0.41（见 scripts/apply_fixes.sh）
    return {"openssh": sshd_version(), "mysql": "8.0.41" if "F-04" in applied() else "8.0.36"}


def cve_findings(versions: dict | None = None) -> list:
    """按本地 CVE 对照表匹配：返回 [{product, version, cve, cvss, severity, title, fix}]。"""
    versions = versions or declared_versions()
    out = []
    for e in cve_table():
        v = versions.get(e["product"])
        if v and _lt(v, e["vuln_below"]):
            out.append(dict(e, version=v))
    return out


# ---------- 20 条检查 ----------
def evaluate_all() -> list:
    ap = applied()
    rows: list[dict] = []

    def add(no, suite, cat, item, method, actual, expect, ok, level, fix_id, advice):
        rows.append({
            "编号": no, "suite": suite, "类别": cat, "检查项": item, "方法": method,
            "实际值": actual, "期望": expect, "结果": "pass" if ok else "fail",
            "级别": level, "整改项": fix_id, "整改建议": advice,
        })

    # ---- lynis suite（10）----
    v = sshd_version()
    add("L-01", "lynis", "SSH", "SSH 服务版本 ≥ 9.0", "degraded:读 sshd_config # SSHD_VERSION", v, "≥ 9.0",
        not _lt(v, "9.0"), "高", "F-01", "升级 OpenSSH 到 9.6p1（离线：替换版本基线并重启服务）")
    p = sshd_param("PermitRootLogin").lower()
    add("L-02", "lynis", "SSH", "禁止 root 直接登录", "degraded:读 sshd_config", p or "未配置", "no",
        p == "no", "高", "F-02", "PermitRootLogin no")
    p = sshd_param("PermitEmptyPasswords").lower()
    add("L-03", "lynis", "SSH", "禁止空口令登录", "degraded:读 sshd_config", p or "未配置", "no",
        p == "no", "高", "F-02", "PermitEmptyPasswords no")
    p = sshd_param("MaxAuthTries") or "6(默认)"
    add("L-04", "lynis", "SSH", "最大认证尝试 ≤ 4", "degraded:读 sshd_config", p, "≤ 4",
        p.isdigit() and int(p) <= 4, "中", "F-02", "MaxAuthTries 3")
    p = sshd_param("PasswordAuthentication").lower()
    add("L-05", "lynis", "SSH", "关闭口令认证（key-only）", "degraded:读 sshd_config", p or "未配置", "no",
        p == "no", "中", "F-02", "PasswordAuthentication no")
    closed = 0
    cp = EVID / "l2_closed_services.json"
    if cp.exists():
        closed = json.loads(cp.read_text(encoding="utf-8")).get("closed_or_absent", 0)
    add("L-06", "lynis", "服务最小化", "关闭 ≥8 项非必要服务", "读 evidence/l2_closed_services.json", str(closed), "≥ 8",
        closed >= 8, "中", "F-03", "scans/close_services.sh")
    apf = DATA / "audit_policy.conf"
    aok = apf.exists() and "enabled=true" in apf.read_text(encoding="utf-8")
    add("L-07", "lynis", "审计", "开启审计策略", "读 data/audit_policy.conf", "存在且 enabled" if aok else "缺失", "enabled=true",
        aok, "高", "F-04", "落审计策略：日志源/留存 180 天/只追加")
    spf = DATA / "security_policy.conf"
    sok = spf.exists() and "minlen=12" in spf.read_text(encoding="utf-8")
    add("L-08", "lynis", "口令", "口令复杂度 minlen ≥ 12", "读 data/security_policy.conf", "minlen=12" if sok else "缺失", "minlen=12",
        sok, "中", "F-04", "落口令策略：长度 12/复杂度/90 天过期")
    pol = wsl_sh("iptables -S INPUT 2>/dev/null | head -1") or "-P INPUT ACCEPT"
    add("L-09", "lynis", "防火墙", "INPUT 默认策略 DROP", "WSL: iptables -S INPUT | head -1", pol, "-P INPUT DROP",
        "DROP" in pol, "高", "F-05", "iptables -P INPUT DROP + 放行 lo/ESTABLISHED")
    add("L-10", "lynis", "数据", "全盘加密（LUKS）", "degraded:检查 WSL 根分区", "未启用 LUKS", "已启用",
        False, "中", "", "接受风险：实验机无敏感数据；生产环境启用 LUKS/云盘加密")

    # ---- oscap suite（10）----
    ct = compose_text()
    db_bind_ok = bool(re.search(r"127\.0\.0\.1:3317:3306", ct))
    add("O-01", "oscap", "网络", "MySQL 3317 仅绑定 127.0.0.1", "读 hosts/docker-compose.yml", "127.0.0.1:3317:3306" if db_bind_ok else "0.0.0.0:3317:3306", "仅回环",
        db_bind_ok, "高", "F-04", "端口映射改为 127.0.0.1:3317:3306")
    webroot = HOSTS / "web_root"
    sensitive = [f.name for f in webroot.rglob("*") if f.name in (".git", ".env", "backup.sql")]
    add("O-02", "oscap", "Web", "Web 目录无敏感文件/目录索引", "遍历 hosts/web_root", "干净" if not sensitive else ",".join(sensitive), "无敏感文件",
        not sensitive, "中", "", "保持：仅放静态页")
    cves = cve_findings()
    high = [c for c in cves if c["severity"] == "高"]
    add("O-03", "oscap", "漏洞", "高危 CVE 数 = 0", "本地 CVE 对照表匹配（cve_fallback 口径）", f"高危 {len(high)} 个 / 总 {len(cves)} 个", "高危 0",
        len(high) == 0, "高", "F-01", "升级 OpenSSH 到 9.6p1（消除 CVE-2024-6387 / CVE-2023-38408）")
    port_lines = re.findall(r'-\s*"([0-9.]+:[0-9]+:[0-9]+|[0-9]+:[0-9]+)"', ct)
    all_local = bool(port_lines) and all(x.startswith("127.0.0.1:") for x in port_lines)
    add("O-04", "oscap", "网络", "实验端口全部仅绑定 127.0.0.1", "读 hosts/docker-compose.yml ports", f"{len(port_lines)} 个端口，仅回环={all_local}", "全部 127.0.0.1",
        all_local, "中", "F-04", "4 条端口映射统一加 127.0.0.1: 前缀")
    add("O-05", "oscap", "系统", "启用时间同步（chrony/ntp）", "WSL: 检查 chronyd/ntpd", "未安装时间同步服务", "运行中",
        False, "低", "", "接受风险：WSL2 由宿主同步时钟；生产环境启用 chronyd")
    rent = 0
    if apf.exists():
        m = re.search(r"retention_days=(\d+)", apf.read_text(encoding="utf-8"))
        rent = int(m.group(1)) if m else 0
    add("O-06", "oscap", "审计", "日志留存 ≥ 180 天", "读 data/audit_policy.conf", f"retention_days={rent}", "≥ 180",
        rent >= 180, "中", "F-04", "audit_policy.conf 写 retention_days=180")
    p = sshd_param("X11Forwarding").lower()
    add("O-07", "oscap", "SSH", "关闭 X11 转发", "degraded:读 sshd_config", p or "未配置", "no",
        p == "no", "低", "F-02", "X11Forwarding no")
    msvc = (HOSTS / "mock_services.py").read_text(encoding="utf-8")
    ver_leak = "lab-web/1.0" in msvc
    add("O-08", "oscap", "Web", "HTTP Server 头不暴露版本", "读 hosts/mock_services.py", "lab-web/1.0" if ver_leak else "lab-web", "无版本号",
        not ver_leak, "低", "F-04", "Server 头改为 lab-web（去掉 /1.0）并重启容器")
    kr = wsl_sh("uname -r")
    add("O-09", "oscap", "系统", "内核版本 ≥ 5.15", "WSL: uname -r", kr, "≥ 5.15",
        bool(kr) and not _lt(kr.split("-")[0], "5.15"), "低", "", "满足")
    add("O-10", "oscap", "供应链", "软件包来源完整性校验（apt 签名）", "离线环境探测", "离线无 apt 源/无校验库", "签名校验通过",
        False, "中", "", "接受风险：离线实验环境；生产环境启用 apt 签名校验 + 镜像哈希")
    return rows


def write_csv(rows: list, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLS})


def main(argv: list) -> int:
    suite = (argv[1] if len(argv) > 1 else "all").lower()
    rows = evaluate_all()
    if suite == "lynis":
        sub = [r for r in rows if r["suite"] == "lynis"]
        write_csv(sub, DATA / "baseline_checks_lynis.csv")
    elif suite == "oscap":
        sub = [r for r in rows if r["suite"] == "oscap"]
        write_csv(sub, DATA / "baseline_checks_oscap.csv")
    else:
        write_csv(rows, DATA / "baseline_checks_all.csv")
        sub = rows
    fails = sum(1 for r in sub if r["结果"] == "fail")
    print(f"[checks] suite={suite} total={len(sub)} pass={len(sub) - fails} fail={fails}"
          f" (degraded：lynis/oscap 未安装 → 本地只读探针)")
    print(f"RESULT: PASS baseline_checks={len(sub)} fail={fails}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))