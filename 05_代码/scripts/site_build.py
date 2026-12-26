#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""site_build.py — netops-security-lab 资料站静态站生成器（标准库降级实现）
为什么降级：本机离线、mkdocs-material 未安装（架构 P1-04 已登记）。
用法：
  py -3.11 05_代码/scripts/site_build.py                 # 读取 docs-site/mkdocs.yml + docs/ → docs-site/site/
  py -3.11 05_代码/scripts/site_build.py --serve 8123    # 构建后在前台起 127.0.0.1:8123 静态服务
输出：
  docs-site/site/**/*.html，docs-site/site/search_index.json，
  docs-site/site/search/search_index.json（与 mkdocs-material 路径一致），docs-site/site/style.css
  evidence/l5_site_build.txt（构建摘要）
"""
import io, os, re, sys, json, html, datetime, http.server, socketserver, functools

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SITE_DIR = os.path.join(ROOT, "05_代码", "docs-site")
DOCS = os.path.join(SITE_DIR, "docs")
OUT = os.path.join(SITE_DIR, "site")
EVID = os.path.join(ROOT, "evidence")

CSS = """
body{margin:0;font-family:'Segoe UI','Microsoft YaHei',sans-serif;color:#1f2328;background:#fff;line-height:1.65}
header{display:flex;align-items:center;gap:16px;padding:10px 20px;border-bottom:1px solid #d0d7de;background:#f6f8fa;position:sticky;top:0}
header b{white-space:nowrap} header input{flex:1;max-width:420px;padding:6px 10px;border:1px solid #d0d7de;border-radius:6px}
#results{position:absolute;top:48px;left:200px;background:#fff;border:1px solid #d0d7de;border-radius:6px;max-width:640px;z-index:9;display:none;max-height:60vh;overflow:auto}
#results a{display:block;padding:6px 10px;border-bottom:1px solid #eee;text-decoration:none;color:#0969da}
main{display:flex;min-height:calc(100vh - 50px)}
nav{width:280px;border-right:1px solid #d0d7de;padding:12px;font-size:14px;flex-shrink:0}
nav h4{margin:12px 0 4px;font-size:13px;color:#57606a} nav a{display:block;padding:2px 4px;color:#1f2328;text-decoration:none;border-radius:4px}
nav a:hover,nav a.on{background:#ddf4ff} article{padding:20px 36px;max-width:900px;flex:1}
pre{background:#f6f8fa;border:1px solid #d0d7de;border-radius:6px;padding:10px 12px;overflow:auto;font-size:13px}
code{background:#f6f8fa;padding:1px 4px;border-radius:4px;font-size:90%} pre code{background:none;padding:0}
table{border-collapse:collapse;margin:10px 0;font-size:14px} th,td{border:1px solid #d0d7de;padding:5px 9px;text-align:left}
th{background:#f6f8fa} blockquote{border-left:4px solid #d0d7de;margin:8px 0;padding:2px 12px;color:#57606a}
.foot{margin-top:40px;color:#57606a;font-size:12px;border-top:1px solid #d0d7de;padding-top:8px}
"""


def parse_nav(text):
    """从 mkdocs.yml 的 nav 段提取 [(section, title, path)]（按出现顺序）。"""
    items, section, in_nav = [], "", False
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("nav:"):
            in_nav = True; continue
        if in_nav and line and not line.startswith(" "):
            break
        if not in_nav or not line.strip():
            continue
        m = re.match(r"^  - ([^:]+):\s*$", line)
        if m:
            section = m.group(1).strip(); continue
        m = re.match(r"^      - ([^:]+):\s*(\S+)\s*$", line)
        if m:
            items.append((section, m.group(1).strip(), m.group(2).strip())); continue
        m = re.match(r"^  - ([^:]+):\s*(\S+)\s*$", line)
        if m:
            items.append((section, m.group(1).strip(), m.group(2).strip()))
    return items


def inline(t):
    t = html.escape(t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: '<a href="%s">%s</a>' % (m.group(2).replace(".md", ".html"), m.group(1)), t)
    return t


def md2html(text):
    out, lines, i = [], text.splitlines(), 0
    n = len(lines)
    while i < n:
        ln = lines[i]
        if ln.startswith("```"):
            i += 1; buf = []
            while i < n and not lines[i].startswith("```"):
                buf.append(lines[i]); i += 1
            i += 1
            out.append("<pre><code>" + html.escape("\n".join(buf)) + "</code></pre>")
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", ln)
        if m:
            lv = len(m.group(1)); out.append("<h%d>%s</h%d>" % (lv, inline(m.group(2)), lv)); i += 1; continue
        if ln.startswith(">"):
            buf = []
            while i < n and lines[i].startswith(">"):
                buf.append(lines[i].lstrip("> ").strip()); i += 1
            out.append("<blockquote>%s</blockquote>" % inline(" ".join(buf))); continue
        if ln.startswith("|"):
            rows = []
            while i < n and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            rows = [r for r in rows if not all(re.match(r"^:?-{2,}:?$", c) for c in r)]
            if rows:
                h = "<table><tr>" + "".join("<th>%s</th>" % inline(c) for c in rows[0]) + "</tr>"
                for r in rows[1:]:
                    h += "<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>"
                out.append(h + "</table>")
            continue
        if re.match(r"^\s*[-*]\s+", ln) or re.match(r"^\s*\d+\.\s+", ln):
            ordered = bool(re.match(r"^\s*\d+\.\s+", ln)); buf = []
            while i < n and (re.match(r"^\s*[-*]\s+", lines[i]) or re.match(r"^\s*\d+\.\s+", lines[i])):
                buf.append(re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", lines[i])); i += 1
            tag = "ol" if ordered else "ul"
            out.append("<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % inline(b) for b in buf), tag))
            continue
        if ln.strip() == "---":
            out.append("<hr>"); i += 1; continue
        if ln.strip():
            buf = []
            while i < n and lines[i].strip() and not re.match(r"^(#{1,4}\s|```|\||>|\s*[-*]\s|\s*\d+\.\s)", lines[i]):
                buf.append(lines[i].strip()); i += 1
            out.append("<p>%s</p>" % inline(" ".join(buf))); continue
        i += 1
    return "\n".join(out)


def plain(text):
    t = re.sub(r"```.*?```", " ", text, flags=re.S)
    t = re.sub(r"[#>*`|]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def build():
    cfg = io.open(os.path.join(SITE_DIR, "mkdocs.yml"), encoding="utf-8").read()
    site_name = re.search(r"^site_name:\s*(.+)$", cfg, re.M).group(1).strip()
    version = re.search(r"^\s*version:\s*(\S+)", cfg, re.M).group(1).strip()
    nav = parse_nav(cfg)
    os.makedirs(OUT, exist_ok=True)
    pages, index, missing, total_bytes = [], [], [], 0
    for sec, title, rel in nav:
        src = os.path.join(DOCS, rel)
        if not os.path.exists(src):
            missing.append(rel); continue
        raw = io.open(src, encoding="utf-8").read()
        body = md2html(raw)
        out_html = rel.replace(".md", ".html")
        dest = os.path.join(OUT, out_html)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        io.open(dest, "w", encoding="utf-8", newline="\n").write(
            '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>%s · %s</title><link rel="stylesheet" href="/style.css"></head><body></body></html>'
            % (title, site_name))
        txt = plain(raw)
        pages.append({"sec": sec, "title": title, "rel": rel, "out": out_html, "txt": txt, "raw": raw})
        index.append({"location": out_html, "title": title, "section": sec, "text": txt})
        total_bytes += os.path.getsize(dest)
    # 统一渲染（带侧栏导航 + 顶栏搜索框）
    for p in pages:
        navh = []
        last = None
        for q in pages:
            if q["sec"] != last:
                navh.append("<h4>%s</h4>" % html.escape(q["sec"])); last = q["sec"]
            navh.append('<a href="/%s"%s>%s</a>' % (q["out"], ' class="on"' if q["out"] == p["out"] else "", html.escape(q["title"])))
        page = (
            '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>%s · %s</title>'
            '<link rel="stylesheet" href="/style.css"></head><body>'
            '<header><b>%s</b><span>%s</span><input id="q" placeholder="搜索文档（读取 /search_index.json）" autocomplete="off">'
            '<div id="results"></div></header><main><nav>%s</nav><article>%s'
            '<div class="foot">%s · %s · 本页为离线静态站（mkdocs-material 未安装的降级构建）</div></article></main>'
            '<script>fetch("/search_index.json").then(r=>r.json()).then(D=>{const q=document.getElementById("q"),R=document.getElementById("results");'
            'q.oninput=()=>{const k=q.value.trim().toLowerCase();if(!k){R.style.display="none";return}'
            'const h=D.filter(d=>(d.title+d.text).toLowerCase().includes(k)).slice(0,20);'
            'R.innerHTML=h.map(d=>`<a href="/${d.location}"><b>${d.title}</b><br><small>${d.text.slice(Math.max(0,d.text.toLowerCase().indexOf(k)-30),0)}${d.text.slice(Math.max(0,d.text.toLowerCase().indexOf(k)),120)}</small></a>`).join("")||"无命中";'
            'R.style.display="block"}})</script></body></html>'
            % (p["title"], site_name, site_name, version, "\n".join(navh),
               md2html(p["raw"]), site_name, version)
        )
        io.open(os.path.join(OUT, p["out"]), "w", encoding="utf-8", newline="\n").write(page)
    io.open(os.path.join(OUT, "style.css"), "w", encoding="utf-8", newline="\n").write(CSS)
    for sub in ("search_index.json", os.path.join("search", "search_index.json")):
        d = os.path.join(OUT, sub); os.makedirs(os.path.dirname(d), exist_ok=True)
        io.open(d, "w", encoding="utf-8", newline="\n").write(json.dumps(index, ensure_ascii=False))
    summary = {
        "tool": "site_build.py (stdlib fallback; mkdocs-material not installed)",
        "site_name": site_name, "version": version, "nav_items": len(nav),
        "pages_built": len(pages), "missing": missing,
        "search_index_entries": len(index), "bytes": total_bytes,
        "built_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "out_dir": "05_代码/docs-site/site",
    }
    os.makedirs(EVID, exist_ok=True)
    io.open(os.path.join(EVID, "l5_site_build.txt"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    ok = (not missing) and len(pages) == len(nav)
    print("RESULT: %s site_pages=%d/%d search_index=%d missing=%d" % ("PASS" if ok else "FAIL", len(pages), len(nav), len(index), len(missing)))
    print("SITE: %s   SERVING: py -3.11 05_代码/scripts/site_build.py --serve 8123" % OUT)
    return 0 if ok else 1


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(port):
    handler = functools.partial(Handler, directory=OUT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", port), handler) as httpd:
        print("serving %s at http://127.0.0.1:%d/ (Ctrl+C 停)" % (OUT, port), flush=True)
        httpd.serve_forever()


if __name__ == "__main__":
    sys.exit(build() if "--serve" not in sys.argv else (build() or serve(int(sys.argv[sys.argv.index("--serve") + 1]))))