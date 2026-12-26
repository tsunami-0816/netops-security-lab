# 演练 02 · 路由环路（route-loop）

| 字段 | 内容 |
|---|---|
| 演练时间 | 2026-12-25（最近一次：注入/恢复时间见 `data/fault_drills.json` 的 `inject_ts` / `fix_ts`） |
| 场景 | `ns-edge` 与 `ns-dev` 路由互指（`10.10.99.0/24`），且 `ns-dev` 被误开 `ip_forward=1` → 转发包在两跳间打转 |
| 现象 | `ns-office ping 10.10.99.1` 报 `From 10.10.20.10 icmp_seq=1 Time to live exceeded` |
| 根因 | 两侧路由互相指回形成环路（`ns-edge: 10.10.99.0/24 via 10.10.20.10`；`ns-dev: 10.10.99.0/24 via 10.10.20.1`；`ns-dev ip_forward=1`） |
| 恢复 | `bash 05_代码/netlab/fault_inject.sh --fix route-loop`：删除两侧 `10.10.99.0/24` 环路路由 + 恢复 `ns-dev ip_forward=0` |
| 耗时（mttr_min） | 0.0（fix_seconds=0；口径 = `--fix` 命令耗时，不是真实人工排障 MTTR） |
| 结果 | PASS |

## 排查路径

1. 现象：`Time to live exceeded` → 典型环路口径；
2. `ip netns exec ns-edge ip route show` 看到 `10.10.99.0/24 via 10.10.20.10 dev vlan20`（指向 ns-dev）；`ip netns exec ns-dev ip route show` 看到 `10.10.99.0/24 via 10.10.20.1 dev eth0`（指回 ns-edge）；`ip netns exec ns-dev sysctl net.ipv4.ip_forward` = 1；
3. 执行 `fault_inject.sh --fix route-loop` 删掉两侧误加路由并恢复 `ip_forward=0` → 复测通过。

## 证据

- 注入：`evidence/l6_route-loop_inject.txt`
- 恢复：`evidence/l6_route-loop_fix.txt`
- 记录：`data/fault_drills.json` → `case=route-loop`