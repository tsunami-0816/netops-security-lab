# 配置手册 · 总览

本手册按场景分 4 页，每条配置命令后必带「验证」与「回滚」两段；命令口径以 `05_代码/netlab/netlab.sh` 为准（文档与脚本不一致时以脚本为准）。

| 场景 | 页面 | 关键对象 |
|---|---|---|
| VLAN 与 Trunk | [vlan.md](vlan.md) | 三个 access 网段（office 10 / dev 20 / guest 30）+ 1 条 trunk（10,20,30），网桥 `br-core` |
| 路由与 NAT | [routing.md](routing.md) | `ns-edge` 的 `ip_forward` + 3 个 VLAN 网关地址；NAT 明确降级（ns-edge 无对外出口口，MASQUERADE 未生效） |
| ACL 访问控制 | [acl.md](acl.md) | `ns-edge` FORWARD 链 6 条显式规则（链默认策略 ACCEPT） |
| DHCP 与 DNS | [dhcp-dns.md](dhcp-dns.md) | dnsmasq 三份 vlan10/20/30 配置（dnsmasq 未装，仅配置就绪） |

## 拓扑速查（与 `netlab/netlab.sh` 的 `up()` 一致）

```text
ns-office (10.10.10.10/24) ── veth-office (PVID 10) ──┐
ns-dev    (10.10.20.10/24) ── veth-dev    (PVID 20) ──┼── br-core（Linux bridge, vlan_filtering=1, vlan_default_pvid=0）
ns-guest  (10.10.30.10/24) ── veth-guest  (PVID 30) ──┘        │ veth-trunk（trunk 口，VLAN 10/20/30 带 tag）
                                                 ns-edge：eth-trunk + vlan10/vlan20/vlan30 子接口
                                                          网关 10.10.10.1 / 10.10.20.1 / 10.10.30.1；ip_forward=1
                                                          FORWARD 6 条 ACL；NAT 降级（无对外出口口，不写无效规则）
```

- 命名空间共 4 个：`ns-office`、`ns-dev`、`ns-guest`、`ns-edge`（没有 `ns-core`）。
- 网桥名 `br-core`（不是 `br0` / `br-lab`）。

> 拓扑重建：`NETLAB_DP=bridge bash 05_代码/netlab/netlab.sh reset`（命令幂等，实测 0 秒）。

## 一条命令验证全网

```bash
py -3.11 05_代码/netlab/net_check.py       # 期望 RESULT: PASS connectivity=6/6 acl_drop_pkts=N（N≥1）
py -3.11 05_代码/netlab/net_math_check.py  # 期望 15/15
```