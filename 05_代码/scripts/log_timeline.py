#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""日志采集与时间线切片（D-25 · T22）。

把 evidence/ 下的执行日志按「事件」切片成时间线 markdown：evidence/l3_log_slices/<case>.md
  - acl_drop    ：ACL 丢包 + 连通性断言（l1_connectivity_BEFORE.json / l1_acl_counters.txt / captures）
  - nmap_scan   ：Nmap 扫描 + CVE 匹配（l3_nmap_hosts.txt / l3_nmap_summary.json / l3_cve_fallback.json）
  - remediation ：基线 → 整改 → 复核（baseline_checks.csv / fix_state / apply_fixes.txt / l3_recheck_before_after.md）
用法：py -3.11 05_代码/scripts/log_timeline.py
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
PROJECT = CODE.parent
EVID = PROJECT / "evidence"
OUT = EVID / "l3_log_slices"
TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}")


def _ts(p: Path) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime))


def slice_case(name: str, files: list[Path], filter_re: str | None, limit: int = 40) -> dict:
    lines = [f"# 日志时间线切片：{name}", "", f"生成于 {time.strftime('%Y-%m-%d %H:%M:%S')}", ""]
    events = []
    for f in files:
        if not f.exists():
            lines.append(f"- （缺）{f.relative_to(PROJECT)}")
            continue
        events.append((f.stat().st_mtime, f))
    events.sort()
    for _, f in events:
        rel = f.relative_to(PROJECT).as_posix()
        text = f.read_text(encoding="utf-8", errors="replace").splitlines()
        if filter_re:
            picked = [l for l in text if re.search(filter_re, l, re.I)][:limit]
        else:
            picked = text[:limit]
        lines.append(f"## [{_ts(f)}] {rel}（{len(text)} 行，摘 {len(picked)} 行）")
        lines += ["```", *picked, "```", ""]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"case": name, "files": len(events), "out": f"evidence/l3_log_slices/{name}.md"}


def main() -> int:
    cases = [
        ("acl_drop", [EVID / "l1_acl_counters.txt", EVID / "l1_connectivity_BEFORE.json", EVID / "l1_datapath.txt"], None),
        ("nmap_scan", [EVID / "l3_nmap_hosts.txt", EVID / "l3_nmap_summary.json", EVID / "l3_cve_fallback.json",
                       EVID / "l3_openvas_skipped.txt"], None),
        ("remediation", [EVID / "baseline_checks.csv" if False else PROJECT / "data" / "baseline_checks.csv",
                         PROJECT / "data" / "fix_state.json", EVID / "logs" / "apply_fixes.txt",
                         EVID / "l3_recheck_before_after.md"], r"fail|PASS|RESULT|applied|F-0"),
    ]
    res = [slice_case(n, fs, rx) for n, fs, rx in cases]
    (EVID / "l3_log_slice_index.json").write_text(json.dumps(
        {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "slices": res}, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in res:
        print(f"[log_timeline] {r['case']}: files={r['files']} → {r['out']}")
    print(f"RESULT: PASS log_slices={len(res)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())