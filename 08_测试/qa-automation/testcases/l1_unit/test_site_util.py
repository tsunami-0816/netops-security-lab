# -*- coding: utf-8 -*-
"""L1 单元测试 · 资料站构建纯函数（scripts/site_build.py：parse_nav / md2html / plain）。

覆盖：导航解析（正向 + 缩进层级边界）、Markdown→HTML（标题 / 代码块 / 表格 / 行内 code 转义）、
plain() 去标记（边界：空串）。
"""
from __future__ import annotations

import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[4] / "05_代码"
sys.path.insert(0, str(CODE / "scripts"))
import site_build  # noqa: E402


def test_parse_nav_sections_and_pages_success():
    text = (
        "site_name: X\n"
        "nav:\n"
        "  - 首页: index.md\n"
        "  - 安装手册:\n"
        "      - 安装总览: install/00_overview.md\n"
        "      - 回滚: install/09_rollback.md\n"
        "theme: material\n"
    )
    items = site_build.parse_nav(text)
    assert ("", "首页", "index.md") in items
    assert ("安装手册", "安装总览", "install/00_overview.md") in items
    assert ("安装手册", "回滚", "install/09_rollback.md") in items
    assert all(len(it) == 3 for it in items)


def test_parse_nav_stops_at_non_nav_top_level_boundary():
    text = "nav:\n  - 首页: index.md\ntheme: material\n  - 假页: fake.md\n"
    items = site_build.parse_nav(text)
    assert ("", "首页", "index.md") in items
    assert all(p != "fake.md" for _, _, p in items)


def test_parse_nav_no_nav_empty_boundary():
    assert site_build.parse_nav("site_name: X\n") == []


def test_md2html_heading_and_code_block_success():
    h = site_build.md2html("# 一级标题\n\n正文段落\n\n```\nRESULT: PASS\n```\n")
    assert "<h1>一级标题</h1>" in h
    assert "<p>正文段落</p>" in h
    assert "<pre><code>RESULT: PASS</code></pre>" in h


def test_md2html_table_success():
    h = site_build.md2html("| 列 A | 列 B |\n|---|---|\n| v1 | v2 |\n")
    assert "<table>" in h and "<th>列 A</th>" in h and "<td>v1</td>" in h


def test_md2html_escapes_raw_html_negative():
    # 原文里的 HTML 必须被转义，不得原样落进页面（防注入）
    h = site_build.md2html("正文 <script>alert(1)</script>\n")
    assert "<script>" not in h
    assert "&lt;script&gt;" in h


def test_plain_strips_markdown_markers_success():
    t = site_build.plain("## 标题 **加粗** `code`\n\n```\nRESULT: PASS\n```\n")
    assert "#" not in t and "*" not in t and "`" not in t
    assert "标题" in t and "加粗" in t
    assert "RESULT: PASS" not in t   # 代码块内容不进检索正文


def test_plain_empty_boundary():
    assert site_build.plain("") == ""