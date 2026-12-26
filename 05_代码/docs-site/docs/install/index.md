# 安装总览（五段结构：前置检查 → 步骤 → 验证 → 常见错误 → 回滚）

## 1. 前置检查

| 项 | 要求 | 检查命令 |
|---|---|---|
| 操作系统 | Windows 10/11 + WSL2 Ubuntu-22.04（root 通道） | `wsl -d Ubuntu-22.04 -u root -- uname -a` |
| Python | 3.11（`py -3.11`） | `py -3.11 --version` |
| Docker | Docker Desktop 可用（`docker compose version`） | `docker compose version` |
| Nmap | `D:\Nmap\nmap.exe` 存在（Windows 侧调用） | `Test-Path D:\Nmap\nmap.exe` |
| 端口占用 | 8123 / 2221 / 2222 / 8081 / 3317 / 9392 | `py -3.11 scripts/env_preflight.py --ports 8123,2221,2222,8081,3317,9392` |

> 3307 已被本机占用，MySQL 映射端口用 **3317**（输入卡已同步）。

## 2. 步骤

```bash
py -3.11 05_代码/make.py up        # 依次：净依赖检查 → net-up → hosts-up → health_check
```

或分步：

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "NETLAB_DP=bridge bash /mnt/d/lg/project/工作流测试/projects/netops-security-lab/05_代码/netlab/netlab.sh up"
cd 05_代码/hosts && docker compose up -d --build
py -3.11 05_代码/scripts/health_check.py
```

## 3. 验证

```text
RESULT: PASS health up=6/8 degraded=1 down=1 core_ok=True
```

- up：netlab（bridge `br-core` + 4 个 netns：ns-office / ns-dev / ns-guest / ns-edge）、host1-web、host2-db、本地扫描/基线数据、证据目录等 6 项
- degraded=1：dnsmasq（未安装，仅配置文件就绪）
- down=1：docs 8123（5B 阶段起：`site_build.py --serve` 后转 up）

## 4. 常见错误

| 现象 | 原因 | 处置 |
|---|---|---|
| 3317 端口被占 | 本机已有 MySQL | 改 `hosts/docker-compose.yml` 端口与 `input_card.yaml`，重跑 compose |
| `Exec format error` | WSL 禁用 Windows interop | Nmap 改在 Windows 侧跑 `parse_nmap.py --scan`；不要在 WSL 内调 `.exe` |
| `ip netns list` 为空 | WSL 重启丢 netns | `NETLAB_DP=bridge bash netlab/netlab.sh reset`（实测 reset_seconds=0） |
| docker build 拉不到基础镜像 | 离线 | 用本机已有 `python:3.11-slim` |

## 5. 回滚

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "NETLAB_DP=bridge bash 05_代码/netlab/netlab.sh down"
cd 05_代码/hosts && docker compose down
bash 05_代码/scripts/apply_fixes.sh --rollback   # 撤回加固/配置，恢复 data/fix_backup/*.orig
```

回滚后复核：`net_check.py`、`check_hosts.py` 应回到基线态；`recheck.py` 会如实显示未通过（属预期）。