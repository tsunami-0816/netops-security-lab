#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""云主机生命周期模拟（D-16 · T14）。

说明：本实验不连接任何真实云账号（无凭据、离线）。用本地状态文件模拟一台云主机从申请到释放的
      生命周期（apply → create → status → resize → release），每一步写一行到
      evidence/m2_cloud_lifecycle.txt。

用法：
  py -3.11 05_代码/scripts/cloud_host.py apply
  ... create --flavor s6.large.2 --os Ubuntu-22.04 --zone cn-hangzhou-h
  ... status | resize --flavor s6.xlarge.4 | release
  ... lifecycle          # 一次性走完 5 步（幂等：已存在状态文件则先重置为初始态）
输出末行：RESULT: PASS cloud_host_lifecycle=<步骤数>
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
PROJECT = CODE.parent
STATE = PROJECT / "data" / "cloud_host_state.json"
LOG = PROJECT / "evidence" / "m2_cloud_lifecycle.txt"
FLAVORS = {"s6.large.2": {"vcpu": 2, "mem_gb": 4, "price_h": 0.38},
           "s6.xlarge.4": {"vcpu": 4, "mem_gb": 16, "price_h": 1.52}}


def _load() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"instance_id": None, "state": "none", "flavor": None, "os": None, "zone": None, "steps": []}


def _save(s: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")


def _log(s: dict, action: str, msg: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {action:<8} state={s['state']:<10} {msg}"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    s["steps"].append(action)
    print(line)


def run(action: str, flavor: str | None, zone: str | None, osname: str | None) -> int:
    s = _load()
    if action in ("apply", "lifecycle") and s["state"] != "none":
        s = {"instance_id": None, "state": "none", "flavor": None, "os": None, "zone": None, "steps": []}
    if action == "apply":
        _log(s, action, "提交云主机申请单（配额校验：通过）")
    elif action == "create":
        if s["state"] not in ("none", "applied"):
            _log(s, action, "ERROR E-03 状态非法：实例已存在")
            _save(s); return 1
        s.update(state="running", instance_id="i-lab-" + time.strftime("%m%d%H%M%S"),
                 flavor=flavor or "s6.large.2", os=osname or "Ubuntu-22.04", zone=zone or "cn-hangzhou-h")
        _log(s, action, f"创建成功 instance_id={s['instance_id']} flavor={s['flavor']} os={s['os']} zone={s['zone']}")
    elif action == "status":
        _log(s, action, f"instance_id={s['instance_id']} flavor={s['flavor']} os={s['os']} zone={s['zone']} "
                        f"cpu/mem={FLAVORS.get(s['flavor'] or '', {})}")
    elif action == "resize":
        if s["state"] != "running" or not flavor:
            _log(s, action, "ERROR E-06 需先 create 且给出 --flavor"); _save(s); return 1
        old = s["flavor"]; s["flavor"] = flavor
        _log(s, action, f"变配 {old} → {flavor}（需重启生效，已模拟完成）")
    elif action == "release":
        if s["state"] == "none":
            _log(s, action, "ERROR E-04 无实例可释放"); _save(s); return 1
        old = s["instance_id"]
        s.update(state="released", instance_id=None, flavor=None, os=None, zone=None)
        _log(s, action, f"已释放 {old}（数据盘随实例销毁，镜像保留）")
    else:
        print(f"未知动作 {action}")
        return 2
    _save(s)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["apply", "create", "status", "resize", "release", "lifecycle"])
    ap.add_argument("--flavor", default=None)
    ap.add_argument("--os", dest="osname", default=None)
    ap.add_argument("--zone", default=None)
    a = ap.parse_args()
    if a.action == "lifecycle":
        for act, fl in [("apply", None), ("create", "s6.large.2"), ("status", None),
                        ("resize", "s6.xlarge.4"), ("status", None), ("release", None)]:
            rc = run(act, fl, a.zone, a.osname)
            if rc != 0:
                print(f"RESULT: FAIL E-10 cloud_host step={act}")
                return rc
        s = _load()
        print(f"RESULT: PASS cloud_host_lifecycle={len(s['steps'])}")
        return 0
    rc = run(a.action, a.flavor, a.zone, a.osname)
    print(f"RESULT: {'PASS' if rc == 0 else 'FAIL E-03'} cloud_host action={a.action}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())