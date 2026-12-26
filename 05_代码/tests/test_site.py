# -*- coding: utf-8 -*-
"""5B 站点用例：静态站构建 + 检索 10/10 + 版本对齐（无需网络/服务）。"""
import os, sys, json, subprocess, io

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SITE_DIR = os.path.join(ROOT, "05_代码", "docs-site")
SCRIPTS = os.path.join(ROOT, "05_代码", "scripts")


def _run(script):
    cp = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, script)],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    return cp.returncode, (cp.stdout or "") + (cp.stderr or "")


def test_nav_has_31_pages():
    import re
    cfg = io.open(os.path.join(SITE_DIR, "mkdocs.yml"), encoding="utf-8").read()
    paths = re.findall(r"^\s+- [^:]+:\s*(\S+\.md)\s*$", cfg, re.M)
    assert len(paths) == 31, paths
    for p in paths:
        assert os.path.exists(os.path.join(SITE_DIR, "docs", p)), p


def test_build_passes():
    rc, out = _run("site_build.py")
    assert rc == 0, out
    assert "site_pages=31/31" in out, out
    idx = json.load(io.open(os.path.join(SITE_DIR, "site", "search_index.json"), encoding="utf-8"))
    assert len(idx) == 31


def test_search_10_of_10():
    """Q-011 修复：不再只看『site_search=10/10 + version_aligned=True』两个汇总串，
    逐项断言 evidence 里的检索明细与版本三向对照结果（关键词 / 命中数 / 版本 / 行数对齐）。"""
    rc, out = _run("check_site.py")
    assert rc == 0, out
    assert "site_search=10/10" in out and "version_aligned=True" in out, out
    ev = json.load(io.open(os.path.join(ROOT, "evidence", "l5_search_hit.json"), encoding="utf-8"))
    assert ev["hit"] == 10 and ev["keywords_total"] == 10 and ev["missed"] == [], ev.get("missed")
    assert ev["version_aligned"] is True
    assert ev["docs"] == 31
    # 逐关键词断言：每条有命中数 ≥1、top 非空且带 location/title（不允许只靠汇总数字蒙混）
    assert len(ev["results"]) == 10
    for r in ev["results"]:
        assert r["hit"] is True and r["hits"] >= 1, r
        assert r["top"] and all(h.get("location") and h.get("title") for h in r["top"]), r
    # version_aligned 的三向对照明细必须真的成立（版本号解析成功 + CSV 每个编号都出现在 changelog + 条数对齐）
    vd = ev["version_detail"]
    assert vd["ok"] is True and vd["changelog_version"], vd
    assert vd["missing_in_changelog"] == []
    assert vd["csv_rows"] > 0 and vd["changelog_entry_rows"] == vd["csv_rows"], vd
    assert ev["version"] and ev["version"].startswith("v")


def test_changelog_version_matches_change_log():
    ch = io.open(os.path.join(SITE_DIR, "docs", "changelog.md"), encoding="utf-8").read()
    log = io.open(os.path.join(ROOT, "data", "change_log.csv"), encoding="utf-8").read()
    assert "v1.0.0" in ch
    assert "CHG-08" in log and "CHG-08" in ch


def test_docs_no_fake_claims_markers():
    """诚实边界：文档页出现降级/未装的声明（不许宣称已实测）"""
    for rel in ("install/deps-install.md", "install/windows-server-2019.md", "troubleshoot/03-dns-failure.md"):
        t = io.open(os.path.join(SITE_DIR, "docs", rel), encoding="utf-8").read()
        assert ("降级" in t) or ("文档化" in t) or ("未安装" in t) or ("未装" in t), rel