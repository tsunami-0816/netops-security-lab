# 依赖安装（五段结构）

## 1. 前置检查

| 依赖 | 侧 | 是否可离线 | 说明 |
|---|---|---|---|
| Python 3.11 + openpyxl 3.1.5 + pytest 8.3.3 | Windows | 是 | 本机已装 |
| Docker 镜像 `python:3.11-slim`、`netops-lab-host:1.0` | Windows/Docker | 是 | 本机已有 |
| iproute2 / iptables / tcpdump / bridge-utils(或 ip) | WSL | 是 | Ubuntu-22.04 自带 |
| Nmap | Windows | 是 | `D:\Nmap\nmap.exe` |
| mkdocs-material | — | **否**（离线） | 未装 → 降级自写 `site_build.py` |
| lynis / oscap / OpenVAS / dnsmasq / ovs-vsctl | WSL | **否** | 均未装 → 降级（见下） |

## 2. 步骤

```bash
py -3.11 05_代码/make.py deps        # 列出依赖状态（只读）
wsl -d Ubuntu-22.04 -u root -- bash -lc "bash 05_代码/netlab/install_deps.sh"   # 缺啥列啥，不联网
```

## 3. 验证

- Python 包：`py -3.11 -c "import openpyxl,pytest;print(openpyxl.__version__,pytest.__version__)"` → `3.1.5 8.3.3`
- 单测：`py -3.11 -m pytest 05_代码/tests -q` → `31 passed`

## 4. 常见错误与降级登记

| 缺口 | 降级 | 证据文件 |
|---|---|---|
| mkdocs-material 未装 | `site_build.py` 标准库静态站 + `search_index.json` | `evidence/l5_site_build.txt` |
| OpenVAS 无镜像 | `cve_fallback.py` 本地 CVE 表（mode=local_cve_fallback） | `evidence/l3_openvas_skipped.txt` |
| lynis 未装 | `scans/_checks.py` 本地只读探针 L-01~L-10 | `evidence/l3_lynis_degraded.txt` |
| oscap 未装 | 同上，O-01~O-10 口径 | `evidence/l3_oscap_degraded.txt` |
| dnsmasq 未装 | 只落配置文件，不对抗 | `evidence/health.json`（degraded=1） |
| nmap 不在 WSL | Windows 侧 `parse_nmap.py --scan` | `evidence/l3_nmap_summary.json` |

## 5. 回滚

```bash
bash 05_代码/netlab/install_deps.sh --undo   # 无写入操作时为 no-op
```

不联网安装任何包；`install_deps.sh` 只报告，不改系统包状态。