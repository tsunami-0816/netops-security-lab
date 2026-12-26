# 风险清单（data/risk_items.md · 生成于 2026-12-26 02:27）

共 22 条；高 9 / 中 10 / 低 3

| 编号 | 风险项 | 关联资产 | 严重级别 | 来源 | 证据 | 整改建议 | 状态 |
|---|---|---|---|---|---|---|---|
| R-01 | SSH 服务版本 ≥ 9.0（实际=OpenSSH_8.9p1 Ubuntu-3ubuntu0.10，期望=≥ 9.0） | host1-web/host2-db (sshd 2221/2222) | 高 | 基线核查-lynis-L-01 | data/baseline_checks.csv 行 L-01（degraded:读 sshd_config # SSHD_VERSION） | 升级 OpenSSH 到 9.6p1（离线：替换版本基线并重启服务） | 待整改 |
| R-02 | 禁止 root 直接登录（实际=yes，期望=no） | host1-web/host2-db (sshd 2221/2222) | 高 | 基线核查-lynis-L-02 | data/baseline_checks.csv 行 L-02（degraded:读 sshd_config） | PermitRootLogin no | 待整改 |
| R-03 | 禁止空口令登录（实际=yes，期望=no） | host1-web/host2-db (sshd 2221/2222) | 高 | 基线核查-lynis-L-03 | data/baseline_checks.csv 行 L-03（degraded:读 sshd_config） | PermitEmptyPasswords no | 待整改 |
| R-04 | 最大认证尝试 ≤ 4（实际=6，期望=≤ 4） | host1-web/host2-db (sshd 2221/2222) | 中 | 基线核查-lynis-L-04 | data/baseline_checks.csv 行 L-04（degraded:读 sshd_config） | MaxAuthTries 3 | 待整改 |
| R-05 | 关闭口令认证（key-only）（实际=yes，期望=no） | host1-web/host2-db (sshd 2221/2222) | 中 | 基线核查-lynis-L-05 | data/baseline_checks.csv 行 L-05（degraded:读 sshd_config） | PasswordAuthentication no | 待整改 |
| R-06 | 开启审计策略（实际=缺失，期望=enabled=true） | WSL 宿主机 | 高 | 基线核查-lynis-L-07 | data/baseline_checks.csv 行 L-07（读 data/audit_policy.conf） | 落审计策略：日志源/留存 180 天/只追加 | 待整改 |
| R-07 | 口令复杂度 minlen ≥ 12（实际=缺失，期望=minlen=12） | 全主机 | 中 | 基线核查-lynis-L-08 | data/baseline_checks.csv 行 L-08（读 data/security_policy.conf） | 落口令策略：长度 12/复杂度/90 天过期 | 待整改 |
| R-08 | INPUT 默认策略 DROP（实际=-P INPUT ACCEPT，期望=-P INPUT DROP） | WSL 宿主机 ns-edge | 高 | 基线核查-lynis-L-09 | data/baseline_checks.csv 行 L-09（WSL: iptables -S INPUT \| head -1） | iptables -P INPUT DROP + 放行 lo/ESTABLISHED | 待整改 |
| R-09 | 全盘加密（LUKS）（实际=未启用 LUKS，期望=已启用） | WSL 宿主机 | 中 | 基线核查-lynis-L-10 | data/baseline_checks.csv 行 L-10（degraded:检查 WSL 根分区） | 接受风险：实验机无敏感数据；生产环境启用 LUKS/云盘加密 | 接受风险 |
| R-10 | MySQL 3317 仅绑定 127.0.0.1（实际=0.0.0.0:3317:3306，期望=仅回环） | host2-db 3317 / host1 8081 | 高 | 基线核查-oscap-O-01 | data/baseline_checks.csv 行 O-01（读 hosts/docker-compose.yml） | 端口映射改为 127.0.0.1:3317:3306 | 待整改 |
| R-11 | 高危 CVE 数 = 0（实际=高危 2 个 / 总 5 个，期望=高危 0） | host1-web/host2-db | 高 | 基线核查-oscap-O-03 | data/baseline_checks.csv 行 O-03（本地 CVE 对照表匹配（cve_fallback 口径）） | 升级 OpenSSH 到 9.6p1（消除 CVE-2024-6387 / CVE-2023-38408） | 待整改 |
| R-12 | 实验端口全部仅绑定 127.0.0.1（实际=4 个端口，仅回环=False，期望=全部 127.0.0.1） | host2-db 3317 / host1 8081 | 中 | 基线核查-oscap-O-04 | data/baseline_checks.csv 行 O-04（读 hosts/docker-compose.yml ports） | 4 条端口映射统一加 127.0.0.1: 前缀 | 待整改 |
| R-13 | 启用时间同步（chrony/ntp）（实际=未安装时间同步服务，期望=运行中） | WSL 宿主机 | 低 | 基线核查-oscap-O-05 | data/baseline_checks.csv 行 O-05（WSL: 检查 chronyd/ntpd） | 接受风险：WSL2 由宿主同步时钟；生产环境启用 chronyd | 接受风险 |
| R-14 | 日志留存 ≥ 180 天（实际=retention_days=0，期望=≥ 180） | WSL 宿主机 | 中 | 基线核查-oscap-O-06 | data/baseline_checks.csv 行 O-06（读 data/audit_policy.conf） | audit_policy.conf 写 retention_days=180 | 待整改 |
| R-15 | 关闭 X11 转发（实际=yes，期望=no） | host1-web/host2-db (sshd 2221/2222) | 低 | 基线核查-oscap-O-07 | data/baseline_checks.csv 行 O-07（degraded:读 sshd_config） | X11Forwarding no | 待整改 |
| R-16 | HTTP Server 头不暴露版本（实际=lab-web/1.0，期望=无版本号） | host1-web 8081 | 低 | 基线核查-oscap-O-08 | data/baseline_checks.csv 行 O-08（读 hosts/mock_services.py） | Server 头改为 lab-web（去掉 /1.0）并重启容器 | 待整改 |
| R-17 | 软件包来源完整性校验（apt 签名）（实际=离线无 apt 源/无校验库，期望=签名校验通过） | WSL 宿主机 | 中 | 基线核查-oscap-O-10 | data/baseline_checks.csv 行 O-10（离线环境探测） | 接受风险：离线实验环境；生产环境启用 apt 签名校验 + 镜像哈希 | 接受风险 |
| R-18 | CVE-2024-6387 regreSSHion：sshd 信号处理器竞争 → 未认证远程 root RCE（CVSS 9.8） | host1-web/host2-db（openssh OpenSSH_8.9p1 Ubuntu-3ubuntu0.10） | 高 | CVE-本地对照表(local_cve_fallback) | evidence/l3_cve_fallback.json | 升级 OpenSSH ≥ 9.8p1，或临时 LimitLoginRate 缓解 | 待整改 |
| R-19 | CVE-2023-48795 Terrapin：前缀截断攻击可削弱 SSH 通道完整性（CVSS 5.9） | host1-web/host2-db（openssh OpenSSH_8.9p1 Ubuntu-3ubuntu0.10） | 中 | CVE-本地对照表(local_cve_fallback) | evidence/l3_cve_fallback.json | 升级 OpenSSH ≥ 9.6p1 | 待整改 |
| R-20 | CVE-2023-38408 ssh-agent PKCS#11 转发远程代码执行（CVSS 9.8） | host1-web/host2-db（openssh OpenSSH_8.9p1 Ubuntu-3ubuntu0.10） | 高 | CVE-本地对照表(local_cve_fallback) | evidence/l3_cve_fallback.json | 升级 OpenSSH ≥ 9.3p2，关闭 Agent 转发 | 待整改 |
| R-21 | CVE-2024-20961 MySQL Server 优化器组件拒绝服务（CVSS 4.9） | host1-web/host2-db（mysql 8.0.36） | 中 | CVE-本地对照表(local_cve_fallback) | evidence/l3_cve_fallback.json | 升级 MySQL ≥ 8.0.40 | 待整改 |
| R-22 | CVE-2025-21490 MySQL Server InnoDB 拒绝服务（CVSS 4.9） | host1-web/host2-db（mysql 8.0.36） | 中 | CVE-本地对照表(local_cve_fallback) | evidence/l3_cve_fallback.json | 升级 MySQL ≥ 8.0.41 并限制 3306 暴露面 | 待整改 |
