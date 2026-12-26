# 信息架构与数字化扩展方案

## 1. 三层导航树（产品 → 版本 → 场景）

```text
netops-security-lab（产品，v1.0.0）
├── 首页（index.md）
├── 安装手册 install/      安装总览 / 环境准备 / 依赖安装 / 主机搭建 / Windows Server 2019 / 硬件拆装 / 云主机接入
├── 配置手册 config/       总览 / VLAN 与 Trunk / 路由与 NAT / ACL / DHCP 与 DNS
├── 排障手册 troubleshoot/ 01 VLAN 不通 … 08 连接数打满（8 篇）
├── 运维手册 ops/          巡检清单（日/周/月） + drill/ 4 篇演练（vlan-mismatch / route-loop / disk-full / acl-block）
├── 参考 reference/        写作规范 / 术语表 / 信息架构 / TCP-IP 基础速查
└── 变更记录 changelog.md  v1.0.0 与 data/change_log.csv CHG-01~CHG-08 对齐
```

## 2. 页面清单（与 docs/ 实际文件一一对应）

| 目录 | 文件数 | 文件 |
|---|---|---|
| 根 | 2 | `index.md`、`changelog.md` |
| install | 7 | index / env-prep / deps-install / host-setup / windows-server-2019 / hardware-disassembly / cloud-host |
| config | 5 | index / vlan / routing / acl / dhcp-dns |
| troubleshoot | 8 | 01-vlan-not-connected / 02-route-loop / 03-dns-failure / 04-disk-full / 05-port-blocked / 06-time-drift / 07-cert-expired / 08-conn-exhausted |
| ops | 5 | inspection-checklist + drill/{vlan-mismatch, route-loop, disk-full, acl-block} |
| reference | 4 | style-guide / glossary / information-architecture / tcpip-basics |
| 合计 | **31** | 全部在 `mkdocs.yml` 的 `nav` 中声明 |

## 3. 检索方案

- **首选**：MkDocs Material 内置中文检索（`language: zh` + `search` 插件，`mkdocs build --strict` 产 `site/search/search_index.json`）。**本机离线未装 mkdocs-material**（P1-04 降级）。
- **降级（已落地）**：`05_代码/scripts/site_build.py`（Python 标准库）把 `docs/**/*.md` 生成静态站到 `docs-site/site/`，并输出 `site/search_index.json`（每页 `location/title/text`）。
- **检索校验**：`05_代码/scripts/check_site.py` 对 `search_index.json` 断言 10 个关键词命中，写 `evidence/l5_search_hit.json`，期望 `RESULT: PASS site_search=10/10`。
- 关键词：`PVID 30` / `vlan_filtering` / `MASQUERADE` / `conntrack` / `tmpfs` / `OpenSSH 9.6p1` / `mttr_min` / `巡检清单` / `fault_inject.sh` / `br-core`。

## 4. 版本与变更对齐

- 当前版本 **v1.0.0**：对应 `data/change_log.csv` 的 CHG-01 ~ CHG-08（拓扑/修复/容器/扫描/整改/重建/材料/台账）。
- 每次变更：先写 `change_log.csv` 新行 → 在 `changelog.md` 加一条同版本号记录 → 跑 `check_site.py`。

## 5. 数字化扩展路线

| 阶段 | 动作 | 价值 |
|---|---|---|
| P0（已做） | 静态站 + 本地检索 10/10 + 证据可追溯 | 离线可用、单站交付 |
| P1 | 装 mkdocs-material 后切 `mkdocs build --strict`（配置已按 Material 写好） | 内置中文检索、导航增强 |
| P1 | 把 `evidence/*.json` 渲染为页面内联表（构建时注入） | 文档与实测数据同一来源 |
| P2 | 接入 CI：push 后 `make.py docs && check_site.py` | 文档不过闸不合并 |
| P2 | 多版本切换（`mike` 插件：v1.0 → v2.0） | 版本层独立 |
| P3 | 演练录像/截图自动入站 + 检索问答（RAG over search_index） | 新人自助排障 |