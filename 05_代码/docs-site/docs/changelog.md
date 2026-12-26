# 变更记录（changelog）

> 版本号与 `data/change_log.csv` 的「编号」一一对应。当前版本：**v1.0.0**。

## v1.0.0（2026-12-25）— 首版交付

| 版本/编号 | 变更内容 | 变更人 | 关联 | 结果 |
|---|---|---|---|---|
| v1.0.0 · CHG-01 | 初始化 L1 实验拓扑：4 个 netns（ns-office/ns-dev/ns-guest/ns-edge）+ bridge `br-core`（VLAN 10/20/30）+ `ns-edge` 路由/ACL（NAT 降级未生效） | 运维组 | T03-T05 / D-01~D-05 | 成功 |
| CHG-02 | 网桥 VLAN 配置修复：`vlan_default_pvid 0`；端口先 UP 再 `del vid 1` 再设 PVID；trunk 逐 VID 添加（net_check 3/6→6/6） | 网络组 | T03 / D-03 | 成功 |
| CHG-03 | L2 主机容器上架：netops-host1-web（2221/8081）、netops-host2-db（2222/3317；3307 被占顺延） | 运维组 | T11 / D-12, D-13 | 成功 |
| CHG-04 | L3 端口扫描与基线：Nmap 4 端口；lynis/OpenSCAP 降级本地探针 20 项（fail 17） | 安全组 | T17-T19 / D-19~D-22 | 成功 |
| CHG-05 | 应用 P0 整改 F-01~F-05：OpenSSH 9.6p1、sshd 加固、关服务 10/10、策略文件/端口回环、INPUT DROP | 运维组 | T21 / D-24 | 成功 |
| CHG-06 | 整改后重建容器：banner OpenSSH 9.6p1、MySQL 8.0.41、端口仅 127.0.0.1 | 运维组 | T21 / D-24 | 成功 |
| CHG-07 | 等保 5 份材料 + 差距分析 12 项 + 整改建议 12 项 | 安全组 | T23 / D-26~D-31 | 成功 |
| CHG-08 | 运维台账建账（`data/change_log.csv`）并登记 CHG-01~CHG-08 | 运维组 | T28 / D-42 | 成功 |

### 本版本新增资料站（v1.0.0）

- `05_代码/docs-site/`：31 篇文档（安装 7 / 配置 5 / 排障 8 / 运维 5 / 参考 4 / 首页 + 变更记录）+ `mkdocs.yml`（Material，三层导航，`strict: true`）。
- `05_代码/scripts/site_build.py`（降级静态站 + `search_index.json`）、`scripts/check_site.py`（检索 10/10 校验）。
- 版本对齐校验：`data/change_log.csv` 8 行 ↔ 本页 CHG-01~CHG-08。

## 回滚

资料站为纯静态文件，回滚 = `git checkout` 或删除 `docs-site/site/` 重新构建；不影响被测环境。