# 排障 06 · 时间漂移

## 现象

`date` 与标准时间差数分钟以上；日志时间戳对不上；证书校验/审计比对异常；单点登录失败。

## 定位命令

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "date -u; timedatectl 2>/dev/null || true"
wsl -d Ubuntu-22.04 -u root -- bash -lc "which chronyc || echo chrony-absent"
wsl -d Ubuntu-22.04 -u root -- bash -lc "cat /etc/systemd/timesyncd.conf 2>/dev/null | grep -i '^NTP' || echo timesyncd-not-configured"
```

## 根因

- 本机 WSL：无 chrony（基线项 O-05 记为**接受风险**：`accepted=3` 之一），时间由 Windows 宿主同步，WSL 重启后可能短暂漂移。
- 真实环境：未配 NTP 源、防火墙拦 UDP 123、虚机挂起恢复后未同步。

## 恢复

```bash
# 真机（已装 chrony）：
chronyc makestep && chronyc tracking
# WSL/Windows 侧：
w32tm /resync
```

## 验证

```text
date -u 与标准时间偏差 ≤ 1s
py -3.11 05_代码/scripts/recheck.py → RESULT: PASS recheck=pass p0=5/5 fixed=14 accepted=3 failed=0
```