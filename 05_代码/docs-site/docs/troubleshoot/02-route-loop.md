# 排障 02 · 路由环路

## 现象

`ping` 某个目标不通，输出里报 `Time to live exceeded`（TTL 耗尽，包在两跳之间打转）；`traceroute` 在两跳之间来回；两跳的转发计数快速上涨。

（本实验演练的实测实例：`ns-office ping 10.10.99.1` 报 `From 10.10.20.10 icmp_seq=1 Time to live exceeded`，见 `ops/drill/route-loop.md` 与 `evidence/l6_route-loop_inject.txt`。）

## 定位命令

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-edge ip route show"        # 看有没有 10.10.99.0/24 via 10.10.20.10
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-dev ip route show"        # 看有没有 10.10.99.0/24 via 10.10.20.1
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-dev sysctl net.ipv4.ip_forward"   # 预期 0；被误开成 1 才会成环
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-office ping -c 1 -W 2 10.10.99.1" # 看是否 Time to live exceeded
```

## 根因

`ns-edge` 与 `ns-dev` 上被写入了**互指**的 `10.10.99.0/24` 路由：`ns-edge → via 10.10.20.10`（ns-dev），`ns-dev → via 10.10.20.1`（ns-edge）；同时 `ns-dev` 被误开了 `ip_forward=1`（主机本不该转发）→ 包在两跳之间来回直到 TTL 耗尽。演练脚本 `netlab/fault_inject.sh route-loop` 注入的正是这两条路由 + `ns-dev ip_forward=1`。

> 只写互指路由但另一跳 `ip_forward=0`（例如写到 `ns-office` 上）时**不会真的成环**：包在第一跳就被丢掉，ping 只报 100% 丢包 / `Redirect Host`，没有 `Time to live exceeded`——所以判定必须要求「不通 且 含 Time to live exceeded」。

## 恢复

```bash
# 方式 A：用演练脚本的恢复分支（删两侧 10.10.99.0/24 路由 + 恢复 ns-dev ip_forward=0 + 复测）
wsl -d Ubuntu-22.04 -u root -- bash -lc "cd /mnt/d/lg/project/工作流测试/projects/netops-security-lab/05_代码 && bash netlab/fault_inject.sh --fix route-loop"
# 方式 B：手工恢复
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-edge ip route del 10.10.99.0/24"
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-dev ip route del 10.10.99.0/24"
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-dev sysctl -w net.ipv4.ip_forward=0"
# 方式 C：直接重建（推荐）
NETLAB_DP=bridge bash 05_代码/netlab/netlab.sh reset
```

## 验证

```text
py -3.11 05_代码/netlab/net_check.py → RESULT: PASS connectivity=6/6 acl_drop_pkts=N（N≥1）
ip netns exec ns-edge ip route show | grep 10.10.99 → 空；ns-dev ip_forward=0
data/fault_drills.json → route-loop fix_ok=true（mttr_min 为 --fix 命令耗时口径，见 README §5）
```