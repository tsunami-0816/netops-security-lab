#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""证据归档索引（D-47 · T31）。

扫描 evidence/ 下全部文件（除 .lock），按 C01–C11 验收指标分组生成 evidence/index.md，
并列出未归档（不在指标表里）的文件。
用法：py -3.11 05_代码/scripts/collect_evidence.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
PROJECT = CODE.parent
EVID = PROJECT / "evidence"

GROUPS = {
    "C01 VLAN 拓扑与连通": ["l1_connectivity_BEFORE.json", "l1_datapath.txt", "l1_reset_timing.json", "l1_dhcp_dns.txt"],
    "C02 ACL 隔离": ["l1_acl_counters.txt", "l1_connectivity_BEFORE.json"],
    "C03 三台主机与 Windows": ["m2_hosts.json", "m2_ssh_wsl.txt", "m2_win_readonly_audit.json", "m2_win_readonly_audit.txt",
                            "m2_closed_services.json" if False else "l2_closed_services.json", "m2_services_before.txt",
                            "m2_services_after.txt", "m2_cloud_lifecycle.txt"],
    "C04 扫描与风险清单": ["l3_nmap_hosts.xml", "l3_nmap_hosts.txt", "l3_nmap_summary.json", "l3_cve_fallback.json",
                     "l3_openvas_skipped.txt"],
    "C05 基线与整改复核": ["l3_lynis_degraded.txt", "l3_oscap_degraded.txt", "l3_recheck_before_after.md", "l3_log_slice_index.json"],
    "C06 等保材料": ["l4_materials_check.json"],
    "C07 资料站（5B）": ["l5_search_hit.json", "l5_site_build.txt"],
    "C08 故障演练": ["l6_vlan-mismatch_inject.txt", "l6_vlan-mismatch_fix.txt", "l6_route-loop_inject.txt",
                 "l6_route-loop_fix.txt", "l6_disk-full_inject.txt", "l6_disk-full_fix.txt",
                 "l6_acl-block_inject.txt", "l6_acl-block_fix.txt"],
    "C09 测试": [],
    "C10 统一入口与健康检查": ["health.json"],
    "C11 数据产物": ["l3_nmap_summary.json", "l3_cve_fallback.json", "health.json"],
}


def main() -> int:
    files = sorted(p for p in EVID.rglob("*") if p.is_file() and p.name != ".lock")
    by_name = {p.name: p for p in files}
    used = set()
    out = [f"# 证据索引（evidence/index.md · 由 scripts/collect_evidence.py 生成于 {time.strftime('%Y-%m-%d %H:%M:%S')}）", "",
           f"证据文件共 {len(files)} 个（含日志与切片）。下表按验收指标 C01–C11 分组。", ""]
    for g, names in GROUPS.items():
        out.append(f"## {g}")
        out.append("")
        if not names:
            out.append("- （见 tests/ 报告 evidence/logs/test_*.log 与 data/*.xlsx）")
        for n in names:
            p = by_name.get(n)
            if p:
                used.add(n)
                out.append(f"- `evidence/{p.relative_to(EVID).as_posix()}` — {p.stat().st_size} B — {time.strftime('%H:%M:%S', time.localtime(p.stat().st_mtime))}")
            else:
                out.append(f"- `evidence/{n}` — ❌ 缺失")
        out.append("")
    others = [p for p in files if p.name not in used and p.name != "index.md"]
    out.append("## 其他证据文件（日志/切片/输入）")
    out.append("")
    for p in others:
        out.append(f"- `evidence/{p.relative_to(EVID).as_posix()}` — {p.stat().st_size} B")
    out.append("")
    (EVID / "index.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    missing = [n for names in GROUPS.values() for n in names if n not in by_name]
    print(f"[collect_evidence] files={len(files)} indexed_groups={len(GROUPS)} missing_listed={len(missing)}")
    print(f"RESULT: PASS evidence_index=evidence/index.md files={len(files)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())