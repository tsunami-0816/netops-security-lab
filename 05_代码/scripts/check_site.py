#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""check_site.py — 资料站检索 10/10 关键词校验 + 版本对齐对照（D-39 / D-42）
用法：py -3.11 05_代码/scripts/check_site.py
前置：已跑 site_build.py（生成 docs-site/site/search_index.json）
输出：evidence/l5_search_hit.json；RESULT: PASS site_search=10/10 version_aligned=True（未全中 → rc=1 并列出未命中词）

版本对齐（version_aligned）不再只看「changelog 里有 v1.0.0 这个字符串」，而是三向对照：
  ① changelog.md 里能解析出版本号 vX.Y.Z；
  ② data/change_log.csv 的「编号」列（CHG-XX）逐条都出现在 changelog.md；
  ③ changelog.md 里 CHG-XX 的条数 == change_log.csv 的数据行数（不重不漏）。
"""
import csv
import io
import os
import re
import sys
import json
import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SITE = os.path.join(ROOT, "05_代码", "docs-site", "site")
IDX = os.path.join(SITE, "search_index.json")
EVID = os.path.join(ROOT, "evidence")
# 关键词与实现真名对齐（桥名是 br-core，不是 br0）
KEYWORDS = ["PVID 30", "vlan_filtering", "MASQUERADE", "conntrack", "tmpfs",
            "OpenSSH 9.6p1", "mttr_min", "巡检清单", "fault_inject.sh", "br-core"]


def version_check():
    """返回 (ver_ok, detail)。"""
    cl = os.path.join(ROOT, "data", "change_log.csv")
    ch = io.open(os.path.join(ROOT, "05_代码", "docs-site", "docs", "changelog.md"), encoding="utf-8").read()
    detail = {}
    if not os.path.exists(cl):
        return False, {"error": "data/change_log.csv 不存在"}
    with io.open(cl, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    csv_ids = [r["编号"].strip() for r in rows if r.get("编号", "").strip()]
    detail["csv_rows"] = len(csv_ids)
    m = re.search(r"v(\d+\.\d+\.\d+)", ch)
    ver = ("v" + m.group(1)) if m else None
    detail["changelog_version"] = ver
    ch_ids = re.findall(r"CHG-\d{2}", ch)
    detail["changelog_chg_mentions"] = len(ch_ids)
    missing_in_changelog = [c for c in csv_ids if c not in ch_ids]
    detail["missing_in_changelog"] = missing_in_changelog
    # ③ changelog 里「条目行」条数（表格行以 | 开头且含 CHG-xx 且不是版本说明行）与 csv 行数比较
    entry_lines = [l for l in ch.splitlines() if l.strip().startswith("|") and re.search(r"CHG-\d{2}", l) and "版本/编号" not in l]
    detail["changelog_entry_rows"] = len(entry_lines)
    ver_ok = bool(ver) and (not missing_in_changelog) and (len(entry_lines) == len(csv_ids)) and (len(csv_ids) > 0)
    detail["ok"] = ver_ok
    return ver_ok, detail


def main():
    if not os.path.exists(IDX):
        print("ERROR: 未找到 search_index.json，请先运行 py -3.11 05_代码/scripts/site_build.py")
        return 1
    docs = json.load(io.open(IDX, encoding="utf-8"))
    res, hit = [], 0
    for kw in KEYWORDS:
        k = kw.lower()
        hits = []
        for d in docs:
            blob = (d.get("title", "") + " " + d.get("text", "")).lower()
            if k in blob:
                pos = blob.find(k)
                hits.append({"location": d["location"], "title": d["title"],
                             "snippet": d["text"][max(0, pos - 20): pos + 60]})
        res.append({"keyword": kw, "hits": len(hits), "hit": bool(hits), "top": hits[:3]})
        hit += 1 if hits else 0
    ver_ok, vdetail = version_check()
    csv_rows = vdetail.get("csv_rows", 0)
    out = {"checked_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
           "index": "05_代码/docs-site/site/search_index.json", "docs": len(docs),
           "keywords_total": len(KEYWORDS), "hit": hit, "missed": [r["keyword"] for r in res if not r["hit"]],
           "version": vdetail.get("changelog_version"), "changelog_rows": csv_rows,
           "version_aligned": ver_ok, "version_detail": vdetail, "results": res}
    os.makedirs(EVID, exist_ok=True)
    io.open(os.path.join(EVID, "l5_search_hit.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    ok = hit == len(KEYWORDS) and ver_ok
    if not ok:
        print("MISSED: %s  version_aligned=%s detail=%s" % (out["missed"], ver_ok, vdetail))
    print("RESULT: %s site_search=%d/%d version_aligned=%s docs=%d" %
          ("PASS" if ok else "FAIL", hit, len(KEYWORDS), ver_ok, len(docs)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())