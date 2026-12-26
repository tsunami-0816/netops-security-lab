# 排障 01 · VLAN 不通

## 现象

同 VLAN 两台主机 ping 不通；`net_check.py` 6 项中 A1/A2/A3 不通（只能通网关）；trunk 侧抓不到对应 VLAN 的帧。

## 定位命令

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip -d link show br-core | head -3"  # 看 vlan_filtering 是否=1
wsl -d Ubuntu-22.04 -u root -- bash -lc "bridge vlan show"                      # 看每个口的 PVID / tag
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip link show veth-office | head -1"   # 端口是否 UP
wsl -d Ubuntu-22.04 -u root -- bash -lc "bridge fdb show | grep -i veth"        # MAC 学没学到
```

## 根因（本实训室实测两类）

1. **建桥时没关默认 PVID**：`ip link add br-core type bridge` 默认 `vlan_default_pvid 10` 会把未打标帧丢进 VLAN 1 → 必须 `vlan_filtering 1 vlan_default_pvid 0` 并 `bridge vlan del dev <port> vid 1`。
2. **端口 DOWN 时配 VLAN 不生效**：必须先 `ip link set <port> up` 再 `bridge vlan add`；且 trunk 要 `for vid in 10 20 30` 逐条加（`vid 10,20,30` 逗号写法在 iproute2 5.15 只生效第一个，报 `Device and VLAN ID are required arguments`）。

## 恢复

```bash
NETLAB_DP=bridge bash 05_代码/netlab/netlab.sh reset      # 实测 reset_seconds=0
py -3.11 05_代码/netlab/net_check.py                        # RESULT: PASS connectivity=6/6 acl_drop_pkts=N（N≥1）
```

对比 OVS：`ovs-vsctl set port <p> tag=10`；对照表 `netlab/cmd_ref/ovs-netns对照.md`、`cisco-h3c对照.md`。

## 验证

```text
RESULT: PASS connectivity=6/6 acl_drop_pkts=N（N≥1）
bridge vlan show → veth-office 10 PVID / veth-dev 20 PVID / veth-guest 30 PVID / veth-trunk 10,20,30
```