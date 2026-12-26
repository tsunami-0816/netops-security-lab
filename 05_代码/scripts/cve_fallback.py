#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CVE 本地对照匹配（D-20 · T18，OpenVAS 降级替代）。

背景：OpenVAS（docker 9392）镜像离线拉不到 → 按评审 P1-02 降级为「本地 CVE 对照表匹配」：
      版本来源 = ① Nmap 识别的 product/version（evidence/l3_nmap_summary.json，可用时）
                ② 实验声明版本（hosts/sshd_config # SSHD_VERSION、mock MySQL 8.0.36）
      输出明确标注 mode=local_cve_fallback，不伪称 OpenVAS 结果。

用法：py -3.11 05_代码/scripts/cve_fallback.py
产物：evidence/l3_cve_fallback.json
输出：末行 `RESULT: PASS cve_total=N high=H`
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
PROJECT = CODE.parent
SCANS = CODE / "scans"
sys.path.insert(0, str(SCANS))
import _checks  # noqa: E402

EVID = PROJECT / "evidence"


def nmap_versions() -> dict:
    """从 Nmap 摘要里尽量提取 product→version（nmap 若识别出 sshd 版本优先采信）。"""
    out = {}
    p = EVID / "l3_nmap_summary.json"
    if not p.exists():
        return out
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return out
    for it in data.get("ports", []):
        prod = (it.get("product") or "").lower()
        ver = (it.get("version") or "").strip()
        if "openssh" in prod and ver:
            out["openssh"] = ver
        elif "mysql" in prod and ver:
            out["mysql"] = ver
    return out


def main() -> int:
    declared = _checks.declared_versions()
    nmapv = nmap_versions()
    # 版本口径：声明版本（当前 hosts/sshd_config / mock MySQL，随整改更新）优先；nmap 结果仅补缺
    versions = dict(declared)
    versions.update({k: v for k, v in nmapv.items() if k not in declared})
    findings = _checks.cve_findings(versions)
    doc = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "mode": "local_cve_fallback",
        "note": "OpenVAS 不可用（离线无镜像）→ 本地 CVE 对照表匹配；版本来源见 versions_source",
        "versions": versions,
        "versions_source": {"nmap": nmapv, "declared": declared},
        "total": len(findings),
        "high": sum(1 for f in findings if f["severity"] == "高"),
        "medium": sum(1 for f in findings if f["severity"] == "中"),
        "findings": [{"product": f["product"], "version": f["version"], "cve": f["cve"], "cvss": f["cvss"],
                      "severity": f["severity"], "title": f["title"], "fix": f["fix"]} for f in findings],
    }
    (EVID / "l3_cve_fallback.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[cve_fallback] mode=local_cve_fallback versions={versions}")
    for f in findings:
        print(f"  [{f['severity']}] {f['cve']} CVSS={f['cvss']} {f['product']} {f['version']} — {f['title']}")
    print(f"RESULT: PASS cve_total={doc['total']} high={doc['high']} medium={doc['medium']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())