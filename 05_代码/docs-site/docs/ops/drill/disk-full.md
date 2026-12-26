# 演练 03 · 磁盘满（disk-full）

| 字段 | 内容 |
|---|---|
| 演练时间 | 2026-12-25 15:25:53（5.5 返修后复测） |
| 场景 | `/mnt/netlab_disk` 挂 tmpfs（size=512k）被 dd 写满 |
| 现象 | 写文件报 `No space left on device` |
| 根因 | tmpfs 容量 512k 被演练数据写满 |
| 恢复 | `fault_inject.sh --fix disk-full`：删除 `/mnt/netlab_disk/fill.bin` 并 `umount /mnt/netlab_disk` |
| 耗时（mttr_min） | 0.0（fix_seconds=0；口径 = fix 命令耗时） |
| 结果 | PASS |

## 排查路径

1. 写文件失败 → `df -h` 看 `/mnt/netlab_disk` 100%；
2. `du -sh /mnt/netlab_disk/*` → `fill.bin` 512k；
3. 删除并卸载 → 复测可写。

## 证据

- 注入：`evidence/l6_disk-full_inject.txt`
- 恢复：`evidence/l6_disk-full_fix.txt`
- 记录：`data/fault_drills.json` → `case=disk-full`