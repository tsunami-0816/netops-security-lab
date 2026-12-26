# 排障 04 · 磁盘满

## 现象

写文件报 `No space left on device`；日志/审计写不进去；`recheck.py` 审计项异常。

## 定位命令

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "df -h; df -i"
wsl -d Ubuntu-22.04 -u root -- bash -lc "du -xh / --max-depth=1 2>/dev/null | sort -h | tail"
wsl -d Ubuntu-22.04 -u root -- bash -lc "find /var/log -type f -size +50M -exec ls -lh {} +"
```

## 根因

- 演练注入：`mount -t tmpfs -o size=512k tmpfs /mnt/lab_small` 人为造小盘（`fault_inject.sh disk-full`），往 `/mnt/lab_small` 写 1 MB 立即报满。
- 真实环境：日志未轮转、`journald` 无上限、临时文件堆积。

## 恢复

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "umount /mnt/lab_small"                # 撤掉演练盘
wsl -d Ubuntu-22.04 -u root -- bash -lc "find /var/log -name '*.gz' -mtime +30 -delete"   # 清旧日志（按需）
```

审计留存要求：`data/audit_policy.conf` 写 `enabled=true retention_days=180`，清理前确认不删留存期内审计日志。

## 验证

```text
df -h 使用率 < 80%；fault drill: data/fault_drills.json → disk-full mttr_min ≤ 15
py -3.11 05_代码/scripts/health_check.py → core_ok=True
```