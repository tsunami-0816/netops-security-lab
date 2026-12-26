# 整改前后复核对照（evidence/l3_recheck_before_after.md · 2026-12-26 03:31）

- 整改状态：['F-01', 'F-02', 'F-03', 'F-04', 'F-05']（ts=2026-12-26 03:29:13）
- 基线 20 项：整改前 fail 17 → 整改后 fail 3（其中接受风险 3，未通过 0）

| 编号 | 检查项 | 整改前 | 整改后 | 结论 |
|---|---|---|---|---|
| L-01 | SSH 服务版本 ≥ 9.0 | fail（OpenSSH_8.9p1 Ubuntu-3ubuntu0.10） | pass（OpenSSH_9.6p1 Ubuntu-3ubuntu13.5） | 通过（已整改） |
| L-02 | 禁止 root 直接登录 | fail（yes） | pass（no） | 通过（已整改） |
| L-03 | 禁止空口令登录 | fail（yes） | pass（no） | 通过（已整改） |
| L-04 | 最大认证尝试 ≤ 4 | fail（6） | pass（3） | 通过（已整改） |
| L-05 | 关闭口令认证（key-only） | fail（yes） | pass（no） | 通过（已整改） |
| L-06 | 关闭 ≥8 项非必要服务 | pass（10） | pass（10） | 通过（原本达标） |
| L-07 | 开启审计策略 | fail（缺失） | pass（存在且 enabled） | 通过（已整改） |
| L-08 | 口令复杂度 minlen ≥ 12 | fail（缺失） | pass（minlen=12） | 通过（已整改） |
| L-09 | INPUT 默认策略 DROP | fail（-P INPUT ACCEPT） | pass（-P INPUT DROP） | 通过（已整改） |
| L-10 | 全盘加密（LUKS） | fail（未启用 LUKS） | fail（未启用 LUKS） | 接受风险 |
| O-01 | MySQL 3317 仅绑定 127.0.0.1 | fail（0.0.0.0:3317:3306） | pass（127.0.0.1:3317:3306） | 通过（已整改） |
| O-02 | Web 目录无敏感文件/目录索引 | pass（干净） | pass（干净） | 通过（原本达标） |
| O-03 | 高危 CVE 数 = 0 | fail（高危 2 个 / 总 5 个） | pass（高危 0 个 / 总 0 个） | 通过（已整改） |
| O-04 | 实验端口全部仅绑定 127.0.0.1 | fail（4 个端口，仅回环=False） | pass（4 个端口，仅回环=True） | 通过（已整改） |
| O-05 | 启用时间同步（chrony/ntp） | fail（未安装时间同步服务） | fail（未安装时间同步服务） | 接受风险 |
| O-06 | 日志留存 ≥ 180 天 | fail（retention_days=0） | pass（retention_days=180） | 通过（已整改） |
| O-07 | 关闭 X11 转发 | fail（yes） | pass（no） | 通过（已整改） |
| O-08 | HTTP Server 头不暴露版本 | fail（lab-web/1.0） | pass（lab-web） | 通过（已整改） |
| O-09 | 内核版本 ≥ 5.15 | pass（6.18.33.2-microsoft-standard-WSL2） | pass（6.18.33.2-microsoft-standard-WSL2） | 通过（原本达标） |
| O-10 | 软件包来源完整性校验（apt 签名） | fail（离线无 apt 源/无校验库） | fail（离线无 apt 源/无校验库） | 接受风险 |
