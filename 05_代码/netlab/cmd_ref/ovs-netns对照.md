# OVS / Linux netns 命令对照（对照用，非真机）

> 性质：**命令语法对照参考**，不是真机录屏；本实验室实际跑的是 **Linux bridge 降级 datapath**（OVS 内核模块存在但 `ovs-vsctl` 未安装，离线装不了）。
> 对照关系：OVS 侧命令在装了 openvswitch-switch 的机器上可直接用；本实验 `netlab.sh` 用等价的 Linux bridge（`bridge vlan`）实现同一套 VLAN 语义。
> 版本参照：Open vSwitch 2.17（Ubuntu 22.04 仓库版）；iproute2 5.15。

## 1. VLAN 端口（access / trunk）

| 语义 | OVS 命令 | Linux bridge 等价（本实验实际执行） | 回显校验 |
|---|---|---|---|
| 建桥 | `ovs-vsctl add-br br-core` | `ip link add br-core type bridge vlan_filtering 1 vlan_default_pvid 0` | `ip -d link show br-core` |
| access 口 PVID=10 | `ovs-vsctl add-port br-core veth-office tag=10` | `bridge vlan add dev veth-office vid 10 pvid untagged` | `bridge vlan show` → `10 PVID Egress Untagged` |
| trunk 放行 10/20/30 | `ovs-vsctl add-port br-core veth-trunk trunks=10,20,30` | `for v in 10 20 30; do bridge vlan add dev veth-trunk vid $v; done` | `bridge vlan show` → 三行 vid |
| 清默认 VLAN 1 | （OVS 无 PVID 1 概念） | `bridge vlan del dev <port> vid 1` | 先删再加，否则 pvid 修改报忙 |

## 2. 端口/链路查看

| 目的 | OVS | Linux bridge |
|---|---|---|
| 查看桥端口 | `ovs-vsctl list-ports br-core` | `bridge link show master br-core` |
| 查看 MAC 表 | `ovs-ofctl show br-core` / `ovs-appctl fdb/show br-core` | `bridge fdb show br br-core` |
| 查看流表 | `ovs-ofctl dump-flows br-core` | `bridge -d link` + `tc`（无流表概念） |
| 查看 VLAN | `ovs-vsctl list port` | `bridge vlan show` |

## 3. ACL（访客 VLAN30 → 研发 VLAN20 禁止）

| 语义 | OVS（流表） | iptables（本实验实际执行，在 ns-edge） |
|---|---|---|
| 正向下发 DROP | `ovs-ofctl add-flow br-core "priority=200,ip,nw_src=10.10.30.0/24,nw_dst=10.10.20.0/24,actions=drop"` | `iptables -A FORWARD -i vlan30 -o vlan20 -j DROP` |
| 返向 DROP | `ovs-ofctl add-flow br-core "priority=200,ip,nw_src=10.10.20.0/24,nw_dst=10.10.30.0/24,actions=drop"` | `iptables -A FORWARD -i vlan20 -o vlan30 -j DROP` |
| 放行其他 | 默认 `NORMAL` | `-P FORWARD ACCEPT` + 上面两条 DROP |
| 计数 | `ovs-ofctl dump-flows br-core`（n_packets） | `iptables -L FORWARD -v -n --line-numbers` → `evidence/l1_acl_counters.txt` |

## 4. NAT（ns-edge 出方向 MASQUERADE）

| 语义 | OVS | iptables |
|---|---|---|
| 源地址伪装 | OVS 本身不做 NAT，需外接 `ovn-controller` 或 `iptables` | `iptables -t nat -A POSTROUTING -s 10.10.0.0/16 -o eth0 -j MASQUERADE` |

## 5. 注意（诚实边界）

- 本实验的 `netlab.sh` 的 `ovs` 分支写了 `ovs-vsctl` 命令但**未在本机实测过**（离线拿不到 `ovs-vsctl`）；实测的是 `bridge` 分支，证据见 `evidence/l1_datapath.txt`。
- OVS 端口 `tag=/trunks=` 是 OVS 自己的 VLAN 语义；`bridge vlan` 的 `pvid` 是 Linux bridge 语义，效果等价但不能互换命令。