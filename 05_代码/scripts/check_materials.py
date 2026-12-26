#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""等保材料齐套性校验（D-31 · T23）。

检查 data/materials/ 下 5 份材料是否存在、是否覆盖各自必备章节关键词。
输出：evidence/l4_materials_check.json
判据：0 缺项（missing=0）→ RESULT: PASS materials=5/5 missing=0
用法：py -3.11 05_代码/scripts/check_materials.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
PROJECT = CODE.parent
MAT = PROJECT / "data" / "materials"
EVID = PROJECT / "evidence"

REQUIRED = {
    "01_定级报告.md": ["定级理由", "业务信息安全", "系统服务安全", "等级保护对象", "定级结论", "审批与备案"],
    "02_安全管理制度.md": ["组织与职责", "账号", "访问控制", "变更管理", "日志与审计", "检查与考核"],
    "03_运维操作规程.md": ["每日巡检", "网络变更", "整改操作", "备份与恢复", "应急处置", "账号与密钥"],
    "04_应急预案.md": ["应急组织", "事件分级", "处置流程", "报告与复盘", "演练计划"],
    "05_整改后复核记录.md": ["复核基本信息", "整改执行情况", "复核结果", "遗留与后续", "结论"],
}


def check_materials() -> dict:
    missing = []
    detail = {}
    for name, keys in REQUIRED.items():
        p = MAT / name
        if not p.exists():
            missing.append({"file": name, "reason": "文件缺失"})
            detail[name] = {"exists": False, "chars": 0, "missing_keys": keys}
            continue
        text = p.read_text(encoding="utf-8")
        mk = [k for k in keys if k not in text]
        detail[name] = {"exists": True, "chars": len(text), "missing_keys": mk}
        if len(text) < 300:
            missing.append({"file": name, "reason": f"内容过短（{len(text)} 字 < 300）"})
        for k in mk:
            missing.append({"file": name, "reason": f"缺必备章节：{k}"})
    return {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "materials": len(REQUIRED),
            "present": sum(1 for v in detail.values() if v["exists"]), "missing": missing, "detail": detail}


def main() -> int:
    doc = check_materials()
    EVID.mkdir(parents=True, exist_ok=True)
    (EVID / "l4_materials_check.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[check_materials] present={doc['present']}/{doc['materials']} missing={len(doc['missing'])}")
    for m in doc["missing"]:
        print(f"  [MISS] {m['file']}：{m['reason']}")
    if doc["present"] == doc["materials"] and not doc["missing"]:
        print(f"RESULT: PASS materials={doc['present']}/{doc['materials']} missing=0")
        return 0
    print(f"RESULT: FAIL E-05 materials={doc['present']}/{doc['materials']} missing={len(doc['missing'])}")
    return 1


if __name__ == "__main__":
    sys.exit(main())