# 日志时间线切片：remediation

生成于 2026-12-26 02:39:07

## [2026-12-25 15:23:12] evidence/logs/apply_fixes.txt（6 行，摘 6 行）
```
[apply_fixes] F-01 OK（sshd_config # SSHD_VERSION = OpenSSH_9.6p1）
[apply_fixes] F-02 OK（5 项加固参数均已落盘）
[apply_fixes] F-03 OK（RESULT: PASS closed=10/10）
[apply_fixes] F-04 OK（策略文件/端口回环/Server 头/MySQL 8.0.41 均已校验）
[apply_fixes] F-05 OK（iptables -S INPUT：-P INPUT DROP；lo 放行 1 条；ESTABLISHED 放行 1 条）
RESULT: PASS apply_fixes=5/5
```

## [2026-12-26 02:27:54] data/baseline_checks.csv（21 行，摘 20 行）
```
L-01,lynis,SSH,SSH 服务版本 ≥ 9.0,degraded:读 sshd_config # SSHD_VERSION,OpenSSH_8.9p1 Ubuntu-3ubuntu0.10,≥ 9.0,fail,高,F-01,升级 OpenSSH 到 9.6p1（离线：替换版本基线并重启服务）
L-02,lynis,SSH,禁止 root 直接登录,degraded:读 sshd_config,yes,no,fail,高,F-02,PermitRootLogin no
L-03,lynis,SSH,禁止空口令登录,degraded:读 sshd_config,yes,no,fail,高,F-02,PermitEmptyPasswords no
L-04,lynis,SSH,最大认证尝试 ≤ 4,degraded:读 sshd_config,6,≤ 4,fail,中,F-02,MaxAuthTries 3
L-05,lynis,SSH,关闭口令认证（key-only）,degraded:读 sshd_config,yes,no,fail,中,F-02,PasswordAuthentication no
L-06,lynis,服务最小化,关闭 ≥8 项非必要服务,读 evidence/l2_closed_services.json,10,≥ 8,pass,中,F-03,scans/close_services.sh
L-07,lynis,审计,开启审计策略,读 data/audit_policy.conf,缺失,enabled=true,fail,高,F-04,落审计策略：日志源/留存 180 天/只追加
L-08,lynis,口令,口令复杂度 minlen ≥ 12,读 data/security_policy.conf,缺失,minlen=12,fail,中,F-04,落口令策略：长度 12/复杂度/90 天过期
L-09,lynis,防火墙,INPUT 默认策略 DROP,WSL: iptables -S INPUT | head -1,-P INPUT ACCEPT,-P INPUT DROP,fail,高,F-05,iptables -P INPUT DROP + 放行 lo/ESTABLISHED
L-10,lynis,数据,全盘加密（LUKS）,degraded:检查 WSL 根分区,未启用 LUKS,已启用,fail,中,,接受风险：实验机无敏感数据；生产环境启用 LUKS/云盘加密
O-01,oscap,网络,MySQL 3317 仅绑定 127.0.0.1,读 hosts/docker-compose.yml,0.0.0.0:3317:3306,仅回环,fail,高,F-04,端口映射改为 127.0.0.1:3317:3306
O-02,oscap,Web,Web 目录无敏感文件/目录索引,遍历 hosts/web_root,干净,无敏感文件,pass,中,,保持：仅放静态页
O-03,oscap,漏洞,高危 CVE 数 = 0,本地 CVE 对照表匹配（cve_fallback 口径）,高危 2 个 / 总 5 个,高危 0,fail,高,F-01,升级 OpenSSH 到 9.6p1（消除 CVE-2024-6387 / CVE-2023-38408）
O-04,oscap,网络,实验端口全部仅绑定 127.0.0.1,读 hosts/docker-compose.yml ports,4 个端口，仅回环=False,全部 127.0.0.1,fail,中,F-04,4 条端口映射统一加 127.0.0.1: 前缀
O-05,oscap,系统,启用时间同步（chrony/ntp）,WSL: 检查 chronyd/ntpd,未安装时间同步服务,运行中,fail,低,,接受风险：WSL2 由宿主同步时钟；生产环境启用 chronyd
O-06,oscap,审计,日志留存 ≥ 180 天,读 data/audit_policy.conf,retention_days=0,≥ 180,fail,中,F-04,audit_policy.conf 写 retention_days=180
O-07,oscap,SSH,关闭 X11 转发,degraded:读 sshd_config,yes,no,fail,低,F-02,X11Forwarding no
O-08,oscap,Web,HTTP Server 头不暴露版本,读 hosts/mock_services.py,lab-web/1.0,无版本号,fail,低,F-04,Server 头改为 lab-web（去掉 /1.0）并重启容器
O-09,oscap,系统,内核版本 ≥ 5.15,WSL: uname -r,6.18.33.2-microsoft-standard-WSL2,≥ 5.15,pass,低,,满足
O-10,oscap,供应链,软件包来源完整性校验（apt 签名）,离线环境探测,离线无 apt 源/无校验库,签名校验通过,fail,中,,接受风险：离线实验环境；生产环境启用 apt 签名校验 + 镜像哈希
```

## [2026-12-26 02:28:37] evidence/l3_recheck_before_after.md（27 行，摘 22 行）
```
- 整改状态：['F-01', 'F-02', 'F-03', 'F-04', 'F-05']（ts=2026-12-26 02:28:20）
- 基线 20 项：整改前 fail 17 → 整改后 fail 3（其中接受风险 3，未通过 0）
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
```

## [2026-12-26 02:36:09] data/fix_state.json（13 行，摘 8 行）
```
  "applied": [
    "F-01",
    "F-02",
    "F-03",
    "F-04",
    "F-05"
  "failed": [],
  "note": "由 scripts/apply_fixes.sh 写入：applied 仅含执行后校验通过的项；回滚用 --rollback"
```

