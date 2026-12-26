# 性能测试报告（step8 · 8.5）

> 被测系统：netops-security-lab 的**唯一 HTTP 读接口** —— 只读静态资料站 `http://127.0.0.1:8123`（`make.py docs` + `scripts/site_build.py --serve 8123`，`socketserver.ThreadingTCPServer` + `http.server.SimpleHTTPRequestHandler`）。
> 压测工具：`perf_test.py`（本目录，自研多线程客户端：`threading` + `http.client`，每次请求新建连接 `Connection: close`，纯标准库）。
> 压测日期：2026-12-26（夜间自动推进轮）｜原始数据：`reports/perf_result.json`｜运行日志：`reports/perf_test.log`（`RESULT: PASS perf_cases=6`，退出码 0）。

## 一、工具选型与降级边界（8.5.2）

| 项 | 结论 |
|---|---|
| 协议 | HTTP/JSON（静态 HTML + `search_index.json`），不是私有二进制/Protobuf |
| 主压测工具 | `perf_test.py`（自研 Python 多线程客户端） |
| 第二工具交叉（JMeter，8.5.2 HTTP 首选） | **未做，如实降级**：本机 `Get-Command jmeter` 无结果（未安装 JMeter，且无 Java 压测环境/离线包）。不产出跑不起来的 `.jmx` 占位文件、不编造 JMeter 数据 |
| 未做交叉的边界 | 只有单一客户端实现的 RT/TPS 数据；未用独立工具（JMeter/wrk/hey）复核绝对值。TPS 绝对值仅作**同机相对比较**（10/20/50 三档趋势），不作跨机横向对比 |
| 客户端干扰 | 压测客户端与服务端跑在同一台机器（16GB + RTX 2050 笔记本），50 并发时客户端 50 个 Python 线程与服务端线程争 CPU/GIL，测得 RT 含客户端排队成分 —— 见 §三 口径说明 |

## 二、压测数据（并发 10 / 20 / 50，每档 10 秒；`perf_test.py` 默认参数）

### 2.1 `/index.html`（首页，5.7KB HTML）

| 并发 | 请求数 | TPS (req/s) | 平均 RT (ms) | P95 RT (ms) | 错误率 | 状态码 |
|---:|---:|---:|---:|---:|---:|---|
| 10 | 8,744 | **833.9** | 11.52 | 26.02 | 0.00% | 全部 200 |
| 20 | 8,196 | 782.0 | 24.86 | 28.67 | 0.00% | 全部 200 |
| 50 | 6,419 | 592.0 | 80.53 | 523.0 | 0.56% | 有连接失败（非 200 计数） |

### 2.2 `/search_index.json`（全文检索索引，40.2KB JSON）

| 并发 | 请求数 | TPS (req/s) | 平均 RT (ms) | P95 RT (ms) | 错误率 | 状态码 |
|---:|---:|---:|---:|---:|---:|---|
| 10 | 7,246 | **706.7** | 13.84 | 28.32 | 0.00% | 全部 200 |
| 20 | 7,358 | 703.0 | 27.62 | 29.96 | 0.01% | 全部 200（1 条失败） |
| 50 | 6,202 | 567.8 | 83.20 | 525.5 | 0.69% | 有连接失败（非 200 计数） |

> 读法：`/search_index.json` 比 `/index.html` 大 7 倍，但 TPS 只低 ~15%（c=10：706.7 vs 833.9）→ 瓶颈不在响应体传输/带宽，而在**每请求的线程创建与 Python 层 HTTP 解析开销**（见 §三）。

## 三、瓶颈分析（8.5.3 四问）

### Q1. TPS 随并发变化的拐点在哪里？
拐点在 **并发 10 → 20 之间**（峰值在 c=10：`/index.html` 833.9 req/s、`/search_index.json` 706.7 req/s）。c=20 时 TPS 已不再上升（782.0 / 703.0，略降 2%–6%），c=50 时明显下降（592.0 / 567.8，比峰值低 29% / 20%）。

### Q2. 拐点后 RT 是否线性上升但 TPS 不涨？
**是**。`/index.html`：c=10→20→50 的平均 RT 11.52 → 24.86 → 80.53 ms（并发 ×5，RT ×7），P95 26.02 → 28.67 → 523.0 ms；TPS 却 833.9 → 782.0 → 592.0。`/search_index.json` 同型（13.84 → 27.62 → 83.20 ms；P95 尾延迟 525.5 ms）。这是典型的**服务端成为饱和点后请求排队**：并发增加只把队列拉长（RT 线性/超线性上升、P95 尾巴暴涨），吞吐不再提升；c=50 时错误率跳到 0.56%–0.69% → 排队溢出到 accept 队列拒连/超时。

### Q3. 瓶颈大概率在哪？
**不在 DB 连接池 / Tomcat 线程池 / 外部调用**（本项目无 DB、无 JVM、无外部依赖），定位在**资料站 HTTP 服务端实现**，并叠加同机客户端争用：

1. **请求级线程创建**（主因）：`scripts/site_build.py:192-202` 用 `socketserver.ThreadingTCPServer` + `SimpleHTTPRequestHandler`，**每个连接新建一个 OS 线程、且每次响应 `Connection: close`（默认 HTTP/1.0 无 keep-alive）**。c=50×10s ≈ 6,000–8,000 次请求 = 等量线程创建/销毁，Windows 上线程创建 + GIL 切换成本是主要开销（对应「TPS 在 c=10 就封顶 ~800」且大小文件 TPS 差不大）。
2. **accept 队列默认只有 5**：`socketserver.TCPServer.request_queue_size = 5`（未覆盖）→ c=20/50 时瞬时并发连接超过 backlog 会被拒/重试，对应 c=50 的 0.56%–0.69% 错误与 P95 523–525ms 的尖峰。
3. **同机压测客户端争用**：50 个 Python 客户端线程与服务端线程共享同一台 16GB 笔记本的 CPU/GIL；RT 中的排队成分包含客户端侧。**未拆分客户端/服务端 CPU**，这是本报告的口径边界。
4. 非瓶颈：响应体大小（5.7KB vs 40KB TPS 仅差 ~15%）、网络（127.0.0.1 回环）、磁盘（Windows 文件缓存命中）。

### Q4. 调优建议（具体到配置项）
| 优先级 | 建议 | 落点 | 预期 |
|---|---|---|---|
| P1 | `ThreadingTCPServer.request_queue_size = 128`（子类化 `ThreadingTCPServer` 设类属性）+ `daemon_threads = True` | `05_代码/scripts/site_build.py:197-202` | 消除 c≥20 的连接拒收，错误率归零；P95 尖峰消失 |
| P1 | 协议改 HTTP/1.1 keep-alive（`Handler.protocol_version = "HTTP/1.1"` + 正确 `Content-Length`），复用连接 | 同上 `Handler` | 去掉每请求线程创建/关闭连接，同并发 TPS 预计可翻 2–4 倍（本地静态站场景收益最大） |
| P2 | 压测客户端与资料站分开测（客户端用 `--host` 指向另一台机，或客户端改 `asyncio`/`httpx` 连接池），拆分客户端排队 | `perf_test.py` | 得到干净的服务端 RT/TPS 基线 |
| P2 | 静态资源加 `Cache-Control: max-age=3600` + 预压缩 `.gz` | `site_build.py` `Handler.end_headers` | 减少重复传输与解析 |
| P3 | 正式演示/上线前换 `nginx:1.27-alpine` 托管 `docs-site/site/`（项目基线设计本就把 nginx 列为宿主机的最终形态，当前是标准库静态站降级） | `hosts/docker-compose.yml` | 生产级并发能力（本项目定位=本地演示/单机复现，**当前不做**，仅作建议） |

> 本轮**只改测试资产，不动业务代码**（第 8 步规则：只修 P0/P1；性能数据在当前规模下不构成 P0/P1 缺陷 —— 本项目是本地只读资料站，单用户/小团队查文档，c=10 下 0 错误 11–14ms 平均 RT 已远超「人查文档」需求）。调优建议留作后续迭代项。

## 四、结论

- 三档并发 × 2 个读接口 = **6 组数据全部采集成功**（`RESULT: PASS perf_cases=6`），错误率 c=10 为 0、c=50 为 0.56%–0.69%。
- **TPS 拐点在 c=10→20**，之后 RT 上升而 TPS 不涨（c=50 比峰值降 20%–29%）；瓶颈 = 资料站服务端 thread-per-connection + backlog=5 + 同机客户端争用；给出 5 条具体到配置项的调优建议。
- 工具边界：JMeter 未安装未做第二工具交叉，已如实写明；所有数字来自真实执行，未伪造。