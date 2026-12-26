# 演练 04 · ACL 误拦（acl-block）

| 字段 | 内容 |
|---|---|
| 演练时间 | 2026-12-25 15:25:53（5.5 返修后复测） |
| 场景 | `ns-edge` 的 FORWARD 链被误加 `-i vlan10 -o vlan20 -j DROP` |
| 现象 | 办公网 ping 研发主机 10.10.20.10 不通 |
| 根因 | FORWARD 首部误插 DROP 规则（bridge 转发走 `ns-edge` 的 FORWARD） |
| 恢复 | `fault_inject.sh --fix acl-block`（等价手工：`ip netns exec ns-edge iptables -D FORWARD -i vlan10 -o vlan20 -j DROP`） |
| 耗时（mttr_min） | 0.0（fix_seconds=0；口径 = fix 命令耗时） |
| 结果 | PASS |

## 排查路径

1. 只有「办公 → 研发」不通 → 高度怀疑 ACL；
2. `ip netns exec ns-edge iptables -L FORWARD -n -v --line-numbers` 第 1 行 DROP，pkts 计数在涨；
3. 删规则 → 复测 6/6。

> 踩过的坑：首次把 FORWARD 规则加在**根命名空间**，完全不生效（bridge 的 VLAN 间流量不进根 ns FORWARD）→ 规则必须写在 `ns-edge` 内。

## 证据

- 注入：`evidence/l6_acl-block_inject.txt`
- 恢复：`evidence/l6_acl-block_fix.txt`
- 抓包：`captures/s1_acl_drop.pcap`；记录：`data/fault_drills.json` → `case=acl-block`