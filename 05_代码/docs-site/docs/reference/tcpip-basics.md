# TCP/IP 基础速查

> 配套本实训室的地址规划：VLAN 10 = 10.10.10.0/24，VLAN 20 = 10.10.20.0/24，VLAN 30 = 10.10.30.0/24，汇聚 10.10.0.0/16。

## 1. 地址与掩码

| 项 | 公式 | VLAN 10 示例（10.10.10.0/24） |
|---|---|---|
| 网络地址 | IP AND 掩码 | 10.10.10.0 |
| 广播地址 | 主机位全 1 | 10.10.10.255 |
| 可用主机数 | 2^(32-24) − 2 | 254 |
| 默认网关 | 首主机或末主机 | 10.10.10.1 |
| 地址池 | 网关 + 1 起 | 10.10.10.100 ~ 10.10.10.200 |

## 2. 常用命令（本机可跑）

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip -br addr"                 # 接口与地址
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip route show"               # 路由表
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip neigh show"               # ARP 邻居
wsl -d Ubuntu-22.04 -u root -- bash -lc "bridge fdb show | head"      # 二层转发表
wsl -d Ubuntu-22.04 -u root -- bash -lc "tcpdump -ni br-core -c 5"    # 抓包
```

## 3. 排障三问

1. **通不通**：`ping` / `curl -sI` / `nc -z`；对应 `net_check.py`。
2. **卡在哪一层**：二层 `bridge vlan show` / `bridge fdb`；三层 `ip route get`；四层 `ss -lntp` / `iptables -L -n -v`。
3. **是不是被拦**：`iptables -L FORWARD -n -v` 计数 + `tcpdump` 是否只见 SYN（见 `captures/s2_syn_retrans.pcap`）。

## 4. 本实训室数据面速记

- `br-core`：`vlan_filtering 1 vlan_default_pvid 0`；access 口 PVID 10/20/30 为 untagged；`veth-trunk` 带 tag 10/20/30。
- 跨 VLAN：走 `ns-edge` 的 FORWARD 链，链默认策略 ACCEPT + 6 条显式规则（只 DROP 访客 30 → 研发 20）；F-05 的 INPUT DROP 是宿主侧加固，和 FORWARD 无关。
- VLAN 30（guest）不访问 VLAN 20（ACL DROP）；到 VLAN 10 放行；NAT 降级，无出网口。