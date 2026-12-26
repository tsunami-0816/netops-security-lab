# 场景 · ACL 访问控制

## 场景说明

策略（与 `netlab/netlab.sh` 的 acl 段逐条一致）：

- 访客 VLAN 30 → 研发 VLAN 20：**DROP**（正向 + 返向，双向禁止）；
- 办公 VLAN 10 ↔ 研发 VLAN 20、办公 VLAN 10 ↔ 访客 VLAN 30：显式 ACCEPT；
- FORWARD 链**默认策略保持 ACCEPT**，靠上面 6 条显式规则表达意图（不设 `-P FORWARD DROP`，否则会把 A1 办公→研发 也拦死）。

落点：`ip netns exec ns-edge iptables`——Linux bridge 的 VLAN 间流量在 `ns-edge` 的三层转发路径上查 `ns-edge` 自己的 FORWARD 链。

> **坑（实测）**：规则必须写在 `ip netns exec ns-edge` 里；写在根命名空间完全不会命中（见 `ops/drill/acl-block.md`）。

## 配置命令（幂等：先 `-C` 再 `-A`）

```bash
ip netns exec ns-edge iptables -P FORWARD ACCEPT

# ① 访客 VLAN30 → 研发 VLAN20：正向 + 返向 DROP
ip netns exec ns-edge iptables -C FORWARD -i vlan30 -o vlan20 -j DROP || ip netns exec ns-edge iptables -A FORWARD -i vlan30 -o vlan20 -j DROP
ip netns exec ns-edge iptables -C FORWARD -i vlan20 -o vlan30 -j DROP || ip netns exec ns-edge iptables -A FORWARD -i vlan20 -o vlan30 -j DROP

# ② 办公 ↔ 研发、办公 ↔ 访客：显式放行（全协议）
ip netns exec ns-edge iptables -C FORWARD -i vlan10 -o vlan20 -j ACCEPT || ip netns exec ns-edge iptables -A FORWARD -i vlan10 -o vlan20 -j ACCEPT
ip netns exec ns-edge iptables -C FORWARD -i vlan20 -o vlan10 -j ACCEPT || ip netns exec ns-edge iptables -A FORWARD -i vlan20 -o vlan10 -j ACCEPT
ip netns exec ns-edge iptables -C FORWARD -i vlan10 -o vlan30 -j ACCEPT || ip netns exec ns-edge iptables -A FORWARD -i vlan10 -o vlan30 -j ACCEPT
ip netns exec ns-edge iptables -C FORWARD -i vlan30 -o vlan10 -j ACCEPT || ip netns exec ns-edge iptables -A FORWARD -i vlan30 -o vlan10 -j ACCEPT
```

> `netlab.sh up` 会自动写入以上 6 条规则，一般不需要手工执行。

## 验证

```bash
py -3.11 05_代码/netlab/net_check.py    # 期望 RESULT: PASS connectivity=6/6 acl_drop_pkts=N（N≥1）
cat evidence/l1_acl_counters.txt         # net_check 流量后抓的快照：-i vlan30 -o vlan20 -j DROP 的 pkts ≥ 1
```

- `net_check.py` 的 A5（TCP:80）/ A6（HTTP）必须表现为**超时**（`rc=124` / `curl rc=28`）才算「被 DROP 拦」；若变成秒拒（`rc=1` / `curl rc=7`）说明 ACL 不生效。
- 流量前的全 0 快照在 `evidence/l1_acl_counters_before.txt`（`netlab.sh up` 时抓）。
- 抓包证据：`captures/s1_acl_drop.pcap`（被 DROP 的 SYN 无应答，客户端重传）。

## 回滚

```bash
ip netns exec ns-edge iptables -D FORWARD -i vlan30 -o vlan20 -j DROP
ip netns exec ns-edge iptables -D FORWARD -i vlan20 -o vlan30 -j DROP
ip netns exec ns-edge iptables -D FORWARD -i vlan10 -o vlan20 -j ACCEPT
ip netns exec ns-edge iptables -D FORWARD -i vlan20 -o vlan10 -j ACCEPT
ip netns exec ns-edge iptables -D FORWARD -i vlan10 -o vlan30 -j ACCEPT
ip netns exec ns-edge iptables -D FORWARD -i vlan30 -o vlan10 -j ACCEPT
# 或整网重建：
NETLAB_DP=bridge bash 05_代码/netlab/netlab.sh reset
```