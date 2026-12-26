# 场景 · VLAN 与 Trunk

## 场景说明

网桥 `br-core` 与 `ns-edge` 之间有 1 条 trunk（`veth-trunk` ↔ `eth-trunk`），承载 VLAN 10/20/30；三个 access 网段各自 PVID 打标。要求：同 VLAN 二层互通、跨 VLAN 经 `ns-edge` 三层转发并由 ACL 控制（VLAN 间默认放行，ACL 只 DROP 访客→研发）、trunk 上带 tag。

## 配置命令（以 `netlab/netlab.sh` 的 `bridge_up` 为准）

```bash
# ① 建桥（必须开 vlan_filtering，且默认 PVID 0，避免把未打标帧放进 VLAN 1）
ip link add br-core type bridge vlan_filtering 1 vlan_default_pvid 0
ip link set br-core up

# ② access 口：先 up，再删默认 vid 1，再加 PVID untagged
# （坑：端口 DOWN 时 bridge vlan add 不生效）
for dev in veth-office veth-dev veth-guest; do ip link set $dev up; bridge vlan del dev $dev vid 1; done
bridge vlan add dev veth-office vid 10 pvid untagged
bridge vlan add dev veth-dev    vid 20 pvid untagged
bridge vlan add dev veth-guest  vid 30 pvid untagged

# ③ trunk 口：逐条加（别用逗号列表！iproute2 5.15 只认第一个 vid）
ip link set veth-trunk up
bridge vlan del dev veth-trunk vid 1
for vid in 10 20 30; do bridge vlan add dev veth-trunk vid $vid; done
```

> 降级说明：`ovs-vsctl` 不可用 → Linux bridge 降级；OVS 等价命令见 `netlab/cmd_ref/ovs-netns对照.md`，Cisco/H3C 对照见 `netlab/cmd_ref/cisco-h3c对照.md`。

## 验证

```bash
bridge vlan show           # 期望：veth-office 10 PVID；veth-dev 20 PVID；veth-guest 30 PVID；veth-trunk 10/20/30
py -3.11 05_代码/netlab/net_check.py     # RESULT: PASS connectivity=6/6 acl_drop_pkts=N（N≥1）
py -3.11 05_代码/netlab/net_math_check.py # 15/15
```

抓包验证：`captures/s3_trunk_tag.pcap`（trunk 上帧带 802.1Q tag，见 `captures/SUMMARY.md`）。

## 回滚

```bash
ip link set veth-office up; bridge vlan del dev veth-office vid 10 pvid untagged
# 或整网重置：
NETLAB_DP=bridge bash 05_代码/netlab/netlab.sh reset
```