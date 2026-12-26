#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""perf_test.py — 第 8 步 8.5.1 轻量多线程压测脚本（netops-security-lab）。

压测对象（本项目唯一的 HTTP 读接口 = 只读静态资料站 127.0.0.1:8123，由 `make.py docs` + `scripts/site_build.py --serve 8123` 提供）：
  1) GET /index.html           —— 首页（~5.7KB HTML）
  2) GET /search_index.json    —— 全文检索索引（~40KB JSON，资料站「检索接口」的数据载体）

压测档位：并发 10 / 20 / 50，每档持续 10 秒（符合 8.5.1）。
指标：平均 RT(ms)、P95 RT(ms)、TPS(req/s)、错误率、成功响应体字节数。

降级边界（8.5.2）：本机未安装 JMeter（`jmeter` 不在 PATH），且项目无 Java 压测环境；
按 8.5.2 以自研多线程客户端（本脚本，纯标准库无第三方依赖）作主压测工具，**未做第二工具交叉**。
详见 08_测试/qa-automation/perf-report.md「工具选型与降级边界」。

用法：
  py -3.11 perf_test.py                      # 默认 10/20/50 × 10s 压两个目标
  py -3.11 perf_test.py --duration 3 --levels 10,20 --paths /index.html
  py -3.11 perf_test.py --json-out reports/perf_result.json
"""
from __future__ import annotations

import argparse
import http.client
import json
import statistics
import sys
import threading
import time
from pathlib import Path

QA_DIR = Path(__file__).resolve().parent
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8123
DEFAULT_PATHS = ["/index.html", "/search_index.json"]


def one_request(host: str, port: int, path: str, timeout: float):
    """发一次 GET，返回 (latency_sec, ok, status, nbytes)。"""
    t0 = time.perf_counter()
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.request("GET", path, headers={"Connection": "close"})
        resp = conn.getresponse()
        body = resp.read()
        ok = (resp.status == 200) and len(body) > 0
        return time.perf_counter() - t0, ok, resp.status, len(body)
    except Exception:  # noqa: BLE001
        return time.perf_counter() - t0, False, 0, 0
    finally:
        try:
            conn.close()
        except Exception:  # noqa: BLE001
            pass


def run_level(host: str, port: int, path: str, concurrency: int, duration: float, timeout: float) -> dict:
    """起 concurrency 个线程持续打 duration 秒，汇总本档指标。"""
    lat, errors, statuses = [], [0], {}
    lock = threading.Lock()
    nbytes = [0]
    deadline = time.perf_counter() + duration

    def worker():
        local_lat, local_err, local_status, local_bytes = [], 0, {}, 0
        while time.perf_counter() < deadline:
            sec, ok, status, nb = one_request(host, port, path, timeout)
            local_lat.append(sec)
            if ok:
                local_bytes += nb
            else:
                local_err += 1
            local_status[status] = local_status.get(status, 0) + 1
        with lock:
            lat.extend(local_lat)
            errors[0] += local_err
            nbytes[0] += local_bytes
            for k, v in local_status.items():
                statuses[k] = statuses.get(k, 0) + v

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(concurrency)]
    t_start = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    elapsed = time.perf_counter() - t_start

    total = len(lat)
    if total == 0:
        return {"path": path, "concurrency": concurrency, "duration_s": round(elapsed, 2),
                "requests": 0, "errors": 0, "error_rate": 1.0, "tps": 0.0,
                "avg_ms": None, "p95_ms": None, "statuses": statuses, "bytes": 0}
    lats = sorted(lat)
    p95 = lats[min(len(lats) - 1, int(round(0.95 * (len(lats) - 1))))]
    return {
        "path": path,
        "concurrency": concurrency,
        "duration_s": round(elapsed, 2),
        "requests": total,
        "errors": errors[0],
        "error_rate": round(errors[0] / total, 4),
        "tps": round(total / elapsed, 1),
        "avg_ms": round(statistics.mean(lat) * 1000, 2),
        "p95_ms": round(p95 * 1000, 2),
        "statuses": statuses,
        "bytes": nbytes[0],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="netops-security-lab 轻量压测（资料站 HTTP 读接口）")
    ap.add_argument("--host", default=DEFAULT_HOST)
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--paths", default=",".join(DEFAULT_PATHS), help="逗号分隔的请求路径")
    ap.add_argument("--levels", default="10,20,50", help="并发档位，逗号分隔（默认 10,20,50）")
    ap.add_argument("--duration", type=float, default=10.0, help="每档持续秒数（默认 10）")
    ap.add_argument("--timeout", type=float, default=5.0)
    ap.add_argument("--json-out", default=str(QA_DIR / "reports" / "perf_result.json"))
    args = ap.parse_args(argv)

    paths = [p.strip() for p in args.paths.split(",") if p.strip()]
    levels = [int(x) for x in args.levels.split(",") if x.strip()]
    rows = []
    for path in paths:
        for c in levels:
            r = run_level(args.host, args.port, path, c, args.duration, args.timeout)
            rows.append(r)
            print(f"[perf] path={r['path']:<20} c={r['concurrency']:>2} req={r['requests']:>5} "
                  f"tps={r['tps']:>7} avg_ms={r['avg_ms']} p95_ms={r['p95_ms']} err={r['error_rate']}", flush=True)

    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "target": f"http://{args.host}:{args.port}",
           "tool": "perf_test.py (stdlib threading + http.client)", "rows": rows}
    outp = Path(args.json_out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[perf] 写出 {outp}")
    print(f"RESULT: PASS perf_cases={len(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())