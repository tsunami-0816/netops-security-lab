# 演练 01 · VLAN 不匹配（vlan-mismatch）

| 字段 | 内容 |
|---|---|
| 演练时间 | 2026-12-25 15:25:51（5.5 返修后复测） |
| 场景 | guest 主机被误划到错误 VLAN（`veth-guest` 的 PVID 30 被改为 20） |
| 现象 | guest 无法 ping 通网关 10.10.30.1 |
| 根因 | `veth-guest pvid 30 → 20` |
| 恢复 | `bridge vlan add dev veth-guest vid 30 pvid untagged` 并删 20（`fault_inject.sh --fix vlan-mismatch`） |
| 耗时（mttr_min） | 0.0（fix_seconds=0；口径 = fix 命令耗时） |
| 结果 | PASS |

## 排查路径

1. `net_check.py` → guest → 网关不通，其它 5 项通；
2. `bridge vlan show` → `veth-guest 20 PVID` 应为 `30`；
3. 定位为 PVID 被改 → 恢复 PVID 30 → 复测 6/6。

## 证据

- 注入：`evidence/l6_vlan-mismatch_inject.txt`
- 恢复：`evidence/l6_vlan-mismatch_fix.txt`
- 记录：`data/fault_drills.json` → `case=vlan-mismatch`

> 判据：4 类演练平均 `mttr_min ≤ 15` 分钟。本次为本地脚本注入/恢复，mttr 为实测秒级。