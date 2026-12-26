# 巡检清单（日 / 周 / 月）

> 每项都给出**可直接复制的命令**与**判定阈值**；结论记入 `data/change_log.csv`，异常项同步 `data/risk_items.xlsx`。

## 每日（5 分钟）

| 编号 | 巡检项 | 命令 | 判定阈值 |
|---|---|---|---|
| D1 | 全网健康 | `py -3.11 05_代码/scripts/health_check.py` | `core_ok=True` 且 up ≥ 6 |
| D2 | L1 连通性 | `py -3.11 05_代码/netlab/net_check.py` | `connectivity=6/6` |
| D3 | 主机可达 | `py -3.11 05_代码/scripts/check_hosts.py` | `hosts_ok=3/3` |
| D4 | 端口暴露面 | `py -3.11 05_代码/scans/parse_nmap.py --scan` | open≤4，且仅 `127.0.0.1` 监听 |
| D5 | 磁盘 | `wsl -d Ubuntu-22.04 -u root -- df -h /` | 使用率 < 80% |
| D6 | ACL 拦截计数 | `cat evidence/l1_acl_counters.txt` | 无异常突增（> 1000 pkts/日需复核） |

## 每周

| 编号 | 巡检项 | 命令 | 判定阈值 |
|---|---|---|---|
| W1 | 基线复核 | `py -3.11 05_代码/scripts/recheck.py` | `p0=5/5 failed=0`（accepted≤3 且已登记） |
| W2 | 弱口令/SSH 配置 | `grep -E "PermitRootLogin\|PermitEmptyPasswords\|MaxAuthTries" 05_代码/hosts/sshd_config` | 全部 `no`/`≤4` |
| W3 | CVE 对照 | `py -3.11 05_代码/scripts/cve_fallback.py` | `cve_total=0` 或全部已评估 |
| W4 | 审计策略 | `cat data/audit_policy.conf` | `enabled=true`、`retention_days=180` |
| W5 | 变更台账 | 打开 `data/change_log.csv` | 8 列齐全，本周新增均有回滚方案 |
| W6 | 单测 | `py -3.11 -m pytest 05_代码/tests -q` | `31 passed` |

## 每月

| 编号 | 巡检项 | 命令 | 判定阈值 |
|---|---|---|---|
| M1 | 全量扫描 + 基线重算 | `py -3.11 05_代码/make.py scan`、`make.py baseline` | 与上月差异逐条登记 |
| M2 | 风险台账复核 | 打开 `data/risk_items.xlsx` | 高/中/低逐条有责任人与期限 |
| M3 | 演练复核 | `py -3.11 05_代码/make.py drill` | 4 类 PASS，`avg_mttr_min ≤ 15` |
| M4 | 材料版本核对 | `py -3.11 05_代码/scripts/check_materials.py` | `materials=5/5 missing=0` |
| M5 | 资料站检索 | `py -3.11 05_代码/scripts/check_site.py` | `site_search=10/10` |
| M6 | 账号与权限复核 | 对照 `data/security_policy.conf` | `minlen ≥ 12`，离岗账号已禁用 |