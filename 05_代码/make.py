#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""netops-security-lab 统一入口（架构 §5.2 / D-43 · 任务 T01）。

用法（首选入口；Makefile 是同一套子命令的薄封装）：
    py -3.11 05_代码/make.py <target> [--dry-run]

targets:
    deps | deps-check          装 / 查 WSL 内依赖（T02）
    net-up | net-down | net-reset | net-status   L1 网络实验环境（T03）
    check                      6 条连通/隔离断言 + reset 计时（T07）
    capture                    抓包 3 场景（T08）
    math                       15 条网络计算用例（T09）
    hosts-up | hosts-down      L2 主机容器（T11）
    scan | baseline | recheck  L3 扫描 / 基线 / 整改复核（T17–T21）
    materials                  L4 等保材料 + 校验（T23）
    drill CASE=<case> [FIX=1]  L6 故障演练（T27）
    docs                       L5 资料站构建（T25）
    health                     8 项健康检查（T29）
    test                       pytest（T30）
    index                      证据归档（T31）
    up | down                  一键起/停全部组件（T43）

统一输出契约（架构 §5.1）：最后一行 `RESULT: PASS ...` 或 `RESULT: FAIL ...`；
退出码 0=成功、1=失败、2=脚本自身错（未知 target / 参数错）。
错误码：E-01 缺依赖 · E-02 权限不足 · E-03 配置非法 · E-04 前置未起 · E-05 断言失败 ·
        E-06 输入非法 · E-07 超时/超阈 · E-08 端口占用 · E-09 外部拉取失败 · E-10 未实现/内部错
"""
from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = CODE_DIR.parent
EVIDENCE = PROJECT_DIR / "evidence"
LOG_DIR = EVIDENCE / "logs"
LOCK_FILE = EVIDENCE / ".lock"

WSL_DISTRO = os.environ.get("NETLAB_WSL_DISTRO", "Ubuntu-22.04")
PORTS = {"docs": 8123, "ssh_host1": 2221, "ssh_host2": 2222, "openvas": 9392}

E01, E02, E03, E04, E05 = "E-01", "E-02", "E-03", "E-04", "E-05"
E06, E07, E08, E09, E10 = "E-06", "E-07", "E-08", "E-09", "E-10"


def wsl_path(p: Path) -> str:
    """D:\\a\\b -> /mnt/d/a/b（WSL 内路径）。"""
    s = str(p.resolve())
    if len(s) >= 2 and s[1] == ":":
        return "/mnt/" + s[0].lower() + "/" + s[3:].replace("\\", "/")
    return s.replace("\\", "/")


def _log(name: str, text: str) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    (LOG_DIR / f"{name}_{stamp}.log").write_text(text, encoding="utf-8", errors="replace")


def run(cmd, timeout=None, cwd=None, label=""):
    """执行子命令并把 stdout/stderr 原样透传，返回 CompletedProcess。"""
    print(f"[make] $ {' '.join(str(c) for c in cmd)}", flush=True)
    try:
        cp = subprocess.run(cmd, cwd=cwd, timeout=timeout, shell=False)
    except FileNotFoundError:
        print(f"[make] {E01} 找不到命令：{cmd[0]}（缺依赖，请先跑 deps / install_deps.sh）", flush=True)
        return None
    except subprocess.TimeoutExpired:
        print(f"[make] {E07} 超时（>{timeout}s）：{' '.join(str(c) for c in cmd)}", flush=True)
        return None
    if label:
        _log(label, f"rc={cp.returncode} cmd={' '.join(str(c) for c in cmd)}\n")
    return cp


def wsl_bash(script_rel: str, *args: str, timeout: int = 300, label: str = ""):
    """在 WSL Ubuntu 内以 root 执行 05_代码/ 下的 bash 脚本。"""
    inner = f"cd {shlex.quote(wsl_path(CODE_DIR))} && bash {shlex.quote(script_rel)}"
    if args:
        inner += " " + " ".join(shlex.quote(a) for a in args)
    cmd = ["wsl", "-d", WSL_DISTRO, "-u", "root", "--", "bash", "-lc", inner]
    return run(cmd, timeout=timeout, label=label)


def wsl_ip(*args: str, timeout: int = 30):
    """在默认 netns 里执行一条 ip/ovs 命令（供 status / 端口检测）。"""
    inner = " ".join(shlex.quote(a) for a in args)
    return run(["wsl", "-d", WSL_DISTRO, "-u", "root", "--", "bash", "-lc", inner], timeout=timeout)


# ---------------- 锁（并发保护，§8 边界输入-并发） ----------------
class TargetLock:
    def __init__(self, target: str, ttl: int = 600):
        self.target = target
        self.ttl = ttl
        self.acquired = False

    def __enter__(self):
        EVIDENCE.mkdir(parents=True, exist_ok=True)
        if LOCK_FILE.exists():
            if time.time() - LOCK_FILE.stat().st_mtime > self.ttl:
                try:
                    LOCK_FILE.unlink()
                except OSError:
                    pass
            else:
                print(f"[make] {E08} 另一个 make 目标正在运行（锁 {LOCK_FILE} 未过期）")
                self.acquired = False
                return self
        try:
            fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(f"{self.target} {time.time():.0f}\n")
            self.acquired = True
        except FileExistsError:
            print(f"[make] {E08} 另一个 make 目标正在运行（锁已被抢）")
            self.acquired = False
        return self

    def __exit__(self, *exc):
        if self.acquired:
            try:
                LOCK_FILE.unlink()
            except OSError:
                pass
        return False


# ---------------- 子命令实现 ----------------
def cmd_deps(_args, check_only=False):
    rel = "netlab/install_deps.sh"
    cp = wsl_bash(rel, *(["--check"] if check_only else []), timeout=600)
    return 0 if cp and cp.returncode == 0 else 1


def cmd_net(action: str):
    rel = "netlab/netlab.sh"
    if action == "status":
        cp = wsl_bash(rel, "status", timeout=60)
    elif action == "up":
        cp = wsl_bash(rel, "up", timeout=120)
    elif action == "down":
        cp = wsl_bash(rel, "down", timeout=120)
    else:  # reset
        cp = wsl_bash(rel, "reset", timeout=180)
    return 0 if cp and cp.returncode == 0 else 1


def cmd_check(_args):
    cp = run([sys.executable, str(CODE_DIR / "netlab" / "net_check.py")], timeout=180, label="check")
    return 0 if cp and cp.returncode == 0 else 1


def cmd_math(_args):
    cp = run([sys.executable, str(CODE_DIR / "netlab" / "net_math_check.py")], timeout=60)
    return 0 if cp and cp.returncode == 0 else 1


def cmd_capture(_args):
    cp = wsl_bash("captures/run_capture.sh", "all", timeout=120)
    return 0 if cp and cp.returncode == 0 else 1


def cmd_hosts(action: str):
    compose = CODE_DIR / "hosts" / "docker-compose.yml"
    if not compose.exists():
        print(f"[make] {E10} T11 尚未实现：{compose} 不存在")
        return 1
    sub = "up" if action == "up" else "down"
    cmd = ["docker", "compose", "-f", str(compose), sub]
    if sub == "up":
        cmd.append("-d")
    cp = run(cmd, timeout=300, label=f"hosts-{sub}")
    return 0 if cp and cp.returncode == 0 else 1


def _delegate_py(script_rel: str, *extra: str, timeout: int = 300, label: str = ""):
    script = CODE_DIR / script_rel
    if not script.exists():
        print(f"[make] {E10} 尚未实现：{script_rel} 不存在（对应任务未完成）")
        return 1
    cp = run([sys.executable, str(script), *extra], timeout=timeout, label=label)
    return 0 if cp and cp.returncode == 0 else 1


def _delegate_bash(script_rel: str, *extra: str, timeout: int = 600, label: str = ""):
    script = CODE_DIR / script_rel
    if not script.exists():
        print(f"[make] {E10} 尚未实现：{script_rel} 不存在（对应任务未完成）")
        return 1
    cp = wsl_bash(script_rel, *extra, timeout=timeout)
    return 0 if cp and cp.returncode == 0 else 1


def cmd_scan(_args):
    """L3 扫描链：Nmap（Windows 侧）→ OpenVAS 尝试/降级记录 → CVE 本地对照匹配。"""
    rcs = [
        _delegate_py("scans/parse_nmap.py", "--scan", timeout=300, label="scan"),
        _delegate_bash("scans/run_openvas.sh", timeout=120, label="openvas"),
        _delegate_py("scripts/cve_fallback.py", label="cve"),
    ]
    ok = all(r == 0 for r in rcs)
    print(f"[make] RESULT: {'PASS' if ok else 'FAIL'} scan")
    return 0 if ok else 1


def cmd_baseline(_args):
    """L3 基线链：lynis 探针 → OpenSCAP 探针 → 合并 → 风险清单 xlsx。"""
    rcs = [
        _delegate_bash("scans/run_lynis.sh", timeout=120, label="lynis"),
        _delegate_bash("scans/run_openscap.sh", timeout=120, label="oscap"),
        _delegate_py("scripts/merge_baseline.py", label="merge"),
        _delegate_py("scripts/build_risk_list.py", label="risk"),
    ]
    ok = all(r == 0 for r in rcs)
    print(f"[make] RESULT: {'PASS' if ok else 'FAIL'} baseline")
    return 0 if ok else 1


def cmd_materials(_args):
    """L4 材料链：齐套校验 → 差距分析 → 整改建议。"""
    rcs = [
        _delegate_py("scripts/check_materials.py", label="materials"),
        _delegate_py("scripts/build_gap_analysis.py", label="gap"),
        _delegate_py("scripts/build_rectification.py", label="rect"),
    ]
    ok = all(r == 0 for r in rcs)
    print(f"[make] RESULT: {'PASS' if ok else 'FAIL'} materials")
    return 0 if ok else 1


def cmd_drill(_args):
    """L6 故障演练：CASE=<case> [FIX=1]（make.py 会把 KEY=VALUE 透传进环境变量）。"""
    case = os.environ.get("CASE", "vlan-mismatch")
    if os.environ.get("FIX") == "1":
        cp = wsl_bash("netlab/fault_inject.sh", "--fix", case, timeout=120, label=f"drill-{case}-fix")
    else:
        cp = wsl_bash("netlab/fault_inject.sh", case, timeout=120, label=f"drill-{case}")
    return 0 if cp and cp.returncode == 0 else 1


def cmd_up(_args):
    """一键起全部组件：deps-check → net-up → hosts-up → docs(可选) → health。"""
    steps = [
        ("deps-check", lambda: cmd_deps(None, check_only=True)),
        ("net-up", lambda: cmd_net("up")),
        ("hosts-up", lambda: cmd_hosts("up")),
    ]
    for name, fn in steps:
        rc = fn()
        if rc != 0:
            print(f"[make] {E05} up 在步骤「{name}」失败 → RESULT: FAIL make_up step={name}")
            return 1
    rc = _delegate_py("scripts/health_check.py", label="health")
    if rc != 0:
        print("[make] RESULT: FAIL make_up step=health")
        return 1
    print("[make] RESULT: PASS make_up")
    return 0


def cmd_down(_args):
    cmd_net("down")
    cmd_hosts("down")
    print("[make] RESULT: PASS down")
    return 0


def cmd_test(_args):
    cp = run([sys.executable, "-m", "pytest", "-q", str(CODE_DIR / "tests")], timeout=900, label="test")
    return 0 if cp and cp.returncode == 0 else 1


def cmd_docs(_args):
    """5B 资料站：site_build.py 构建静态站 + search_index.json → check_site.py 检索 10/10 校验。"""
    rc = _delegate_py("scripts/site_build.py", label="docs")
    if rc != 0:
        print("[make] RESULT: FAIL docs step=site_build")
        return 1
    rc = _delegate_py("scripts/check_site.py", label="docs")
    print("[make] %s docs" % ("RESULT: PASS" if rc == 0 else "RESULT: FAIL docs step=check_site"))
    return 0 if rc == 0 else 1


TARGETS = {
    "deps": lambda a: cmd_deps(a, False),
    "deps-check": lambda a: cmd_deps(a, True),
    "net-up": lambda a: cmd_net("up"),
    "net-down": lambda a: cmd_net("down"),
    "net-reset": lambda a: cmd_net("reset"),
    "net-status": lambda a: cmd_net("status"),
    "check": cmd_check,
    "math": cmd_math,
    "capture": cmd_capture,
    "hosts-up": lambda a: cmd_hosts("up"),
    "hosts-down": lambda a: cmd_hosts("down"),
    "scan": cmd_scan,
    "baseline": cmd_baseline,
    "recheck": lambda a: _delegate_py("scripts/recheck.py", label="recheck"),
    "materials": cmd_materials,
    "drill": cmd_drill,
    "docs": cmd_docs,
    "site-check": lambda a: _delegate_py("scripts/check_site.py", label="site-check"),
    "health": lambda a: _delegate_py("scripts/health_check.py", label="health"),
    "test": cmd_test,
    "index": lambda a: _delegate_py("scripts/collect_evidence.py", label="index"),
    "up": cmd_up,
    "down": cmd_down,
}

NEEDS_LOCK = {"up", "down", "net-up", "net-reset", "hosts-up", "deps"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="make.py",
        description="netops-security-lab 统一入口（首选入口；Makefile 为薄封装）",
    )
    ap.add_argument("target", nargs="?", help="子命令（见 --help 顶部说明）")
    ap.add_argument("cwd_extra", nargs="*", help="透传参数（如 drill CASE=vlan-mismatch）")
    ap.add_argument("--list", action="store_true", help="列出全部 target")
    args = ap.parse_args(argv)

    if args.list or not args.target:
        print("可用 target：")
        for t in TARGETS:
            print("  -", t)
        if args.list:
            return 0
        if not args.target:
            print("RESULT: FAIL E-06 缺少 target（用法：py -3.11 05_代码/make.py <target>）")
            return 1

    t = args.target
    if t not in TARGETS:
        print(f"[make] {E06} 未知 target：{t}（合法值见 --list）")
        print(f"RESULT: FAIL E-06 unknown_target={t}")
        return 1

    # 透传环境变量式参数（KEY=VALUE）
    for kv in args.cwd_extra:
        if "=" in kv:
            k, v = kv.split("=", 1)
            os.environ[k] = v

    if t in NEEDS_LOCK:
        with TargetLock(t) as lk:
            if not lk.acquired:
                return 0  # 幂等：已有同一目标在跑，直接返回
            rc = TARGETS[t](args)
    else:
        rc = TARGETS[t](args)

    print(f"[make] target={t} exit={rc}")
    return rc


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())