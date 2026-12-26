# netops-security-lab · 05_代码 使用说明（README，D-46 · T32）

网络运维 + 安全基线 教学实验环境：VLAN/ACL/NAT 实验（L1）→ 三台主机（L2）→ 扫描与基线整改（L3）→ 等保材料（L4）→ 故障演练（L6）。
本项目接口形态=**非 HTTP 命令契约**（无 OpenAPI），统一入口是 `make.py`（`Makefile` 是薄封装）。

## 1. 架构一图流

```
                       ┌───────────────────────── WSL2 Ubuntu-22.04 (netns) ─────────────────────────┐
                       │  ns-office 10.10.10.10/24    ns-dev 10.10.20.10/24    ns-guest 10.10.30.10/24  │
                       │        │ veth-office(10)          │ veth-dev(20)            │ veth-guest(30)  │
                       │        └────────────┬─────────────┴───────────┬─────────────┘                 │
                       │                 [ br-core  Linux bridge, vlan_filtering ]                      │
                       │                              │ veth-trunk (vid 10,20,30)                       │
                       │                       ns-edge: vlan10/20/30 = 10.10.X.1                       │
                       │                       ip_forward=1（vlan10/20/30 网关）                    │
                       │                       NAT 降级：无对外出口口，MASQUERADE 未生效               │
                       │                       FORWARD 6 条：vlan30↔vlan20 DROP + vlan10↔20/10↔30 ACCEPT │
                       └───────────────────────────────────────────────────────────────────────────────┘
     L2 主机（Docker，Windows 侧，仅 127.0.0.1 监听）：netops-host1-web 2221(ssh)/8081(http)  netops-host2-db 2222(ssh)/3317(mysql)
     L3 扫描：D:\Nmap\nmap.exe → evidence/l3_nmap_* → cve_fallback.py（OpenVAS 不可用降级）→ baseline_checks.csv → risk_items.xlsx → apply_fixes.sh → recheck.py
     L4 等保：data/materials/01~05 → gap_analysis.xlsx → rectification.xlsx（整改建议 + 整改复核）
     L6 演练：netlab/fault_inject.sh 4 类（vlan-mismatch / route-loop / disk-full / acl-block）→ data/fault_drills.json
```

## 2. 目录

| 路径 | 内容 |
|---|---|
| `make.py` / `Makefile` | 统一入口（首选 `py -3.11 make.py <target>`） |
| `netlab/` | netlab.sh（up/down/reset/status）、ovs_detect.sh、install_deps.sh、net_check.py、net_math_check.py、math_cases.json、dnsmasq/vlan{10,20,30}.conf、cmd_ref/（两份命令对照）、fault_inject.sh |
| `hosts/` | Dockerfile.host + mock_services.py + sshd_config + sshd_config.hardened + docker-compose.yml + web_root/ |
| `scans/` | run_nmap.sh、parse_nmap.py、run_openvas.sh、run_lynis.sh、parse_lynis.py、run_openscap.sh、_checks.py、close_services.sh |
| `captures/` | run_capture.sh + SUMMARY.md + 3 个 pcap |
| `scripts/` | check_hosts.py、cloud_host.py、win_audit_readonly.ps1、cve_fallback.py、merge_baseline.py、build_risk_list.py、apply_fixes.sh、recheck.py、log_timeline.py、check_materials.py、build_gap_analysis.py、build_rectification.py、health_check.py、collect_evidence.py、site_build.py、check_site.py |
| `tests/` | pytest 31 条（isolation 7 / math 5 / materials 6 / hosts 4 / docs_cmds 4 / site 5） |
| `../data/` | cve_table.json、baseline_checks*.csv、risk_items.xlsx/.md、rectification.xlsx、gap_analysis.xlsx/.md、materials/01~05、fault_drills.json、change_log.csv、audit_policy.conf、security_policy.conf、fix_state.json |
| `../evidence/` | 全部证据（l1_*/l2_*/l3_*/l4_*/l5_*/l6_*、health.json、index.md、logs/） |
| `docs-site/` | 资料站（已建：`mkdocs.yml` + 31 篇 docs + 自写静态站 `site/`；构建 `scripts/site_build.py`、校验 `scripts/check_site.py`） |

## 3. 一键命令

```powershell
cd D:\lg\project\工作流测试\projects\netops-security-lab\05_代码
py -3.11 make.py --list          # 列出 23 个 target
py -3.11 make.py up              # deps-check → net-up → hosts-up → health_check
py -3.11 make.py check           # L1 6 条连通/隔离断言 + ACL 计数快照 → evidence/l1_connectivity_BEFORE.json / l1_acl_counters.txt
py -3.11 make.py math            # 15 条网络计算用例
py -3.11 make.py capture         # tcpdump 3 场景抓包
py -3.11 make.py scan            # nmap → openvas(降级) → cve_fallback
py -3.11 make.py baseline        # lynis/oscap 探针 → merge_baseline → build_risk_list
py -3.11 make.py recheck         # 整改后复核 → data/rectification.xlsx
py -3.11 make.py materials       # 材料齐套 → 差距分析 → 整改建议
py -3.11 make.py drill CASE=vlan-mismatch          # 注入
py -3.11 make.py drill CASE=vlan-mismatch FIX=1    # 恢复
py -3.11 make.py docs            # 资料站构建 + 检索 10/10 + 版本对齐校验
py -3.11 make.py health          # 8 项健康检查 → evidence/health.json
py -3.11 make.py test            # pytest 31 条
py -3.11 make.py index           # 证据归档 → evidence/index.md
py -3.11 make.py down            # 停拓扑 + 停主机容器
```
> 等价 `make <target>` 需要本机有 `make`（本机实测没探测到 make → 用 `py -3.11 make.py`）。

## 4. 端口表

| 端口 | 用途 | 绑定 |
|---|---|---|
| 8123 | 资料站（5B，`scripts/site_build.py`） | 127.0.0.1 |
| 2221 / 8081 | netops-host1-web ssh / http | 127.0.0.1 |
| 2222 / 3317 | netops-host2-db ssh / mysql（3307 被本机占用 → 顺延 3317） | 127.0.0.1 |
| 9392 | OpenVAS（可选；离线无镜像 → 未启用，已降级） | — |

## 5. 诚实边界与降级说明（必须读）

| 项 | 实际状态 | 降级/替代 |
|---|---|---|
| NAT（MASQUERADE） | `ns-edge` 只有 eth-trunk + vlan10/20/30 三个直连口，无对外出口口/默认路由 | **NAT 降级**：`netlab.sh up` 打 `WARN: NAT: DEGRADED`，不写无效规则（宿主 netns 的 iptables 对 ns-edge 转发不命中）；`evidence/l1_edge_routes.txt` 只录到 3 条直连路由；「office 可出网」不在验收范围 |
| OVS datapath | `ovs-vsctl` 未安装（离线） | **Linux bridge 降级**（`NETLAB_DP=bridge`，vlan_filtering=1），`evidence/l1_datapath.txt` 记 `bridge` |
| dnsmasq DHCP/DNS | 未安装 | 配置已写（`netlab/dnsmasq/`），`health_check` 记 `dnsmasq_x3=DEGRADED` |
| host1/host2 的 sshd/nginx/mysql | 无 ubuntu 镜像、无 openssh-server 包 | `hosts/mock_services.py` 最小协议应答器（`# MOCK:` 注释）；Nmap 仍能识别 `OpenSSH 8.9p1`/`MySQL 8.0.36` |
| 第 3 台 Linux 主机 | WSL 无 sshd | `wsl -e id -u` 通道（degraded，见 `evidence/m2_ssh_wsl.txt`） |
| Windows 主机 | 本机是 Windows 11，无 Server 2019 实机 | `win_audit_readonly.ps1` 只读核查；Server 2019 装机文档归 5B |
| OpenVAS | 离线无镜像 | `scripts/cve_fallback.py`（mode=local_cve_fallback），`evidence/l3_openvas_skipped.txt` |
| lynis / OpenSCAP | 未安装 | `scans/_checks.py` 本地只读探针 20 项（degraded 标注），`data/baseline_checks.csv` |
| Nmap 扫描入口 | WSL 禁用 interop，`/mnt/d/Nmap/nmap.exe` 不能在 WSL 内直接执行（Exec format error） | 改用 Windows 侧 `py -3.11 scans/parse_nmap.py --scan`（`make.py scan` 已走此入口） |
| WSL 会话重启 | netns 句柄在 `/run/netns`（tmpfs），distro 重启后丢失（root ns 的 iptables 仍在） | 重跑 `netlab.sh reset`（实测 <1s 恢复） |
| 云主机 | 不接真实云账号 | `scripts/cloud_host.py` 本地状态机模拟 |
| 演练 MTTR 口径 | `data/fault_drills.json` 的 `mttr_min` = `--fix` 命令耗时（注入与恢复相邻 1 秒，故为 0.0） | 不是真实人工排障耗时；报告里按此口径引用 |

## 6. 第二轮/后续阶段

- 5B 已完成：`docs-site/**`（31 篇：安装 7 / 配置 5 / 排障 8 / 运维 5 / 参考 4 + 首页 + 变更记录）、`scripts/site_build.py`（自写静态站 + `search_index.json`，mkdocs-material 未装 → 降级）、`scripts/check_site.py`（检索 10/10 + 版本对齐对照）。
- 6 步联调 / 8 步测试 / 9 步验收 见 `_项目状态.md` 与 `WORKFLOW_SOP.md`。