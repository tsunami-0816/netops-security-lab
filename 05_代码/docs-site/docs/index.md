# NetOps 安全实训室 · 资料站（v1.0.0）

> 产品：netops-security-lab（等保 2.0 二级实训环境）｜版本：**v1.0.0**｜站点模板：MkDocs Material（三层导航：产品 → 版本 → 场景）

本资料站是 `netops-security-lab` 对外的全部操作文档：从装环境、做配置、排故障到日常巡检与演练。所有命令均可直接复制执行，命令口径以 `05_代码/` 下的脚本为准。

## 30 秒上手

```bash
# 1) 一键起环境（净依赖检查 → 网络 → 主机 → 健康检查）
py -3.11 05_代码/make.py up

# 2) 看健康状态（期望 up=6/8，core_ok=True）
py -3.11 05_代码/scripts/health_check.py

# 3) 构建并校验本资料站（检索 10/10 关键词命中）
py -3.11 05_代码/scripts/site_build.py
py -3.11 05_代码/scripts/check_site.py
```

## 三层导航怎么走

| 层 | 内容 | 入口 |
|---|---|---|
| ① 产品 | netops-security-lab 实训室本体（网络 / 主机 / 扫描 / 整改 / 演练 / 资料） | 本页 |
| ② 版本 | 当前 **v1.0.0**（见「变更记录」页，与 `data/change_log.csv` 对齐） | [变更记录](changelog.md) |
| ③ 场景 | 安装 → 配置 → 排障（8 类）→ 运维（巡检 + 4 场演练）→ 参考 | 顶部导航 |

## 环境边界（诚实声明）

- 数据面：**Linux bridge（VLAN filtering）降级实现**，不是真实交换机 / OVS（本机 WSL 无 `ovs-vsctl`）；命令对照见 `05_代码/netlab/cmd_ref/`。
- 主机：host1-web（2221/8081）与 host2-db（2222/3317）为 **Docker 容器 + Python 协议应答器（`# MOCK:`）**，SSH / HTTP / MySQL banner 为仿真；第 3 台主机以 WSL 通道（`wsl -e`）降级检查。
- 扫描：OpenVAS 未启用（回归 `cve_fallback` 本地 CVE 表）；lynis / oscap 未装，改本地只读探针 20 条（降级声明见 `evidence/l3_*_degraded.txt`）。
- 端口 3307 被占，MySQL 顺延 **3317**；资料站端口 **8123**。

## 目录速查

- 安装手册：`install/index.md`
- 配置手册：`config/index.md`
- 排障手册（8 篇）：`troubleshoot/`
- 巡检清单：`ops/inspection-checklist.md`；演练记录 4 篇：`ops/drill/`
- 参考：写作规范 / 术语表 / 信息架构 / TCP-IP 基础