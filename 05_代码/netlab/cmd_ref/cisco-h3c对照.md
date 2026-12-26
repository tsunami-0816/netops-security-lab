# Cisco / H3C 交换机命令对照（对照用，非真机）

> 性质：**命令语法对照参考**，页首明确标注「对照用，非真机」；本实验室没有物理交换机，全部在 WSL netns + Linux bridge 上模拟。
> 版本参照：Cisco IOS 15.x 语法；H3C Comware V7 语法。命令只做语法对照，不保证在任意型号上逐字一致。

## 1. VLAN 创建与端口划分

| 操作 | Cisco IOS | H3C Comware V7 | 本实验等价（Linux bridge） |
|---|---|---|---|
| 建 VLAN 10 | `vlan 10` / `name office` | `vlan 10` / `name office` | 无需建（vid 号直接生效） |
| access 口 | `switchport mode access` / `switchport access vlan 10` | `port link-type access` / `port access vlan 10` | `bridge vlan add dev veth-office vid 10 pvid untagged` |
| trunk 口 | `switchport mode trunk` / `switchport trunk allowed vlan 10,20,30` | `port link-type trunk` / `port trunk permit vlan 10 20 30` | `bridge vlan add dev veth-trunk vid 10`（×3） |
| 看 VLAN | `show vlan brief` | `display vlan` | `bridge vlan show` |

## 2. SVI 网关与接口地址

| 操作 | Cisco IOS | H3C |
|---|---|---|
| 网关接口 | `interface vlan 10` / `ip address 10.10.10.1 255.255.255.0` | `interface Vlan-interface10` / `ip address 10.10.10.1 24` |
| 物理口 | `interface GigabitEthernet0/1` / `no shutdown` | `interface GigabitEthernet1/0/1` / `undo shutdown` |
| 本实验等价 | `ip netns exec ns-edge ip link add link eth-trunk name vlan10 type vlan id 10` + `ip addr add 10.10.10.1/24 dev vlan10` | 同左 |

## 3. 路由

| 操作 | Cisco | H3C | 本实验 |
|---|---|---|---|
| 默认路由 | `ip route 0.0.0.0 0.0.0.0 192.168.1.1` | `ip route-static 0.0.0.0 0 192.168.1.1` | `ip route add default via ...` |
| 静态路由 | `ip route 10.10.20.0 255.255.255.0 10.10.10.10` | `ip route-static 10.10.20.0 24 10.10.10.10` | `ip route add 10.10.20.0/24 via 10.10.10.10` |
| 查看 | `show ip route` | `display ip routing-table` | `ip netns exec ns-edge ip route` |

## 4. ACL（禁访客→研发）

| 操作 | Cisco | H3C | 本实验（iptables） |
|---|---|---|---|
| 定义 ACL | `access-list 110 deny ip 10.10.30.0 0.0.0.255 10.10.20.0 0.0.0.255` | `acl advanced 3100` / `rule 5 deny ip source 10.10.30.0 0.0.0.255 destination 10.10.20.0 0.0.0.255` | `iptables -A FORWARD -i vlan30 -o vlan20 -j DROP` |
| 应用 | `interface vlan 30` / `ip access-group 110 in` | `interface Vlan-interface30` / `packet-filter 3100 inbound` | FORWARD 链（全局生效） |
| 查看命中 | `show access-lists` | `display packet-filter statistics` | `iptables -L FORWARD -v -n` |

## 5. DHCP / DNS

| 操作 | Cisco | H3C | 本实验（dnsmasq，配置已写；本机未装 dnsmasq 未实跑） |
|---|---|---|---|
| 地址池 | `ip dhcp pool vlan10` / `network 10.10.10.0 255.255.255.0` / `default-router 10.10.10.1` | `dhcp server ip-pool vlan10` / `network 10.10.10.0 mask 255.255.255.0` / `gateway-list 10.10.10.1` | `dhcp-range=10.10.10.100,10.10.10.200,255.255.255.0,12h`（netlab/dnsmasq/vlan10.conf） |
| 本地域名 | `ip host web.lab.local 10.10.20.10` | `ip host web.lab.local 10.10.20.10` | `address=/web.lab.local/10.10.20.10` |

## 6. 排障常用

| 目的 | Cisco | H3C | 本实验 |
|---|---|---|---|
| 看端口状态 | `show interfaces status` | `display interface brief` | `ip -d link show` |
| 看 MAC 学习 | `show mac address-table` | `display mac-address` | `bridge fdb show br br-core` |
| 路径跟踪 | `traceroute` | `tracert` | `ip netns exec ns-office traceroute 10.10.20.10`（未装则用 ping -t / ttl 探测） |