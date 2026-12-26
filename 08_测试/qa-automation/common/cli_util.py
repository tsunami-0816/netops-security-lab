# -*- coding: utf-8 -*-
"""CLI 接口层封装（非 HTTP 项目适配）。

本项目没有 HTTP 业务接口；对外「接口」是 `05_代码/make.py <target>` 与 `05_代码/scripts/*.py`
的命令行契约：**退出码 + 末行 `RESULT: PASS|FAIL <E 码> k=v ...`**。
本模块统一跑子进程、解码输出（兼容 Windows 控制台 GBK / UTF-8）、解析 RESULT 契约。
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

QA_DIR = Path(__file__).resolve().parents[1]          # 08_测试/qa-automation
PROJECT_DIR = QA_DIR.parent.parent                    # netops-security-lab
CODE_DIR = PROJECT_DIR / "05_代码"

RESULT_RE = re.compile(r"RESULT:\s*(?P<status>PASS|FAIL)\s*(?P<rest>.*)")


def decode(b: bytes) -> str:
    for enc in ("utf-8", "gbk"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode("utf-8", errors="replace")


def run(cmd, cwd=None, timeout=180, env=None):
    """跑命令 → (rc, stdout+stderr 合并文本)。"""
    cp = subprocess.run(
        cmd, cwd=str(cwd or CODE_DIR), capture_output=True, timeout=timeout, env=env,
    )
    out = decode(cp.stdout or b"")
    err = decode(cp.stderr or b"")
    return cp.returncode, (out + ("\n" + err if err.strip() else ""))


def run_py(script, *args, cwd=None, timeout=180):
    """用当前解释器跑 05_代码 下的脚本（相对 CODE_DIR 或绝对路径）。"""
    s = Path(script)
    if not s.is_absolute():
        s = CODE_DIR / s
    return run([sys.executable, "-X", "utf8", str(s), *map(str, args)], cwd=cwd or CODE_DIR, timeout=timeout)


def run_make(target=None, *args, timeout=300):
    """跑 make.py <target> [args...]。"""
    cmd = [sys.executable, "-X", "utf8", str(CODE_DIR / "make.py")]
    if target:
        cmd.append(target)
    cmd += list(map(str, args))
    return run(cmd, cwd=CODE_DIR, timeout=timeout)


def run_wsl(inner: list[str], cwd=None, timeout=120, env_path: str | None = None):
    """在 WSL Ubuntu-22.04 root 下跑命令；env_path 非空时用 `env PATH=...` 覆盖 PATH。"""
    cmd = ["wsl", "-d", "Ubuntu-22.04", "-u", "root", "--"]
    if env_path:
        cmd += ["env", f"PATH={env_path}"]
    cmd += inner
    return run(cmd, cwd=cwd or CODE_DIR, timeout=timeout)


def parse_result(text: str):
    """解析最后一个 RESULT 行 → {'status', 'kv', 'line'}；没有 RESULT 行返回 None。"""
    last = None
    for line in text.splitlines():
        if RESULT_RE.search(line):
            last = line.strip()
    if not last:
        return None
    m = RESULT_RE.search(last)
    kv = {}
    for tok in m.group("rest").split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            kv[k] = v
    return {"status": m.group("status"), "kv": kv, "line": last}


def load_config():
    """读 config/config.yaml（缺 PyYAML 时返回空 dict，用例不强依赖配置加载）。"""
    try:
        import yaml  # type: ignore
        p = QA_DIR / "config" / "config.yaml"
        return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:  # noqa: BLE001
        return {}