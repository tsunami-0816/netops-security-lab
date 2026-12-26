# 场景 · 路由与 NAT

## 场景说明

`ns-edge` 承担三条 VLAN 的三层网关（`vlan10/vlan20/vlan30` 子接口地址 `10.10.10.1 / 10.10.20.1 / 10.10.30.1`），开 `ip_forward=1` 在 VLAN 间转发；**NAT 明确降级**：`ns-edge` 只有 `eth-trunk + vlan10/20/30` 三个直连口，没有对外出口口 / 默认路由，`MASQUERADE` 做不了，`netlab.sh` 不写无效规则并打 `NAT: DEGRADED`（不阻断 L1，见 README §5 诚实边界 / 映射表 D-04）。

> 规则必须写在 `ip netns exec ns-edge` 里——转发流量只查 `ns-edge` 自己的 nat/filter 表；写在宿主默认 netns 不会被命中。

## 配置命令（以 `netlab/netlab.sh` 的 up 段为准）

```bash
# ① 开 IPv4 转发（ns-edge 内）
ip netns exec ns-edge sysctl -w net.ipv4.ip_forward=1

# ② 网关地址（三个 VLAN 子接口，netlab.sh up 时自动配）
ip netns exec ns-edge ip addr show vlan10   # 10.10.10.1/24
ip netns exec ns-edge ip addr show vlan20   # 10.10.20.1/24
ip netns exec ns-edge ip addr show vlan30   # 10.10.30.1/24

# ③ NAT（仅当 ns-edge 真有默认路由/出口口时才加；本机没有 → 跳过并 WARN，这就是 netlab.sh 的逻辑）
ip netns exec ns-edge ip route show default            # 本机实测：空（无默认路由）
# 有出口口时才会执行：
# ip netns exec ns-edge iptables -t nat -A POSTROUTING -s 10.10.0.0/16 -o <出口口> -j MASQUERADE
```

本机实测口径：`netlab.sh up` 输出 `WARN: NAT: DEGRADED —— ns-edge 无默认路由/对外出口口…MASQUERADE 未生效`；`ns-edge` 的路由表只有 3 条直连网段，落盘在 `evidence/l1_edge_routes.txt`。因此「office 可出网」**不在本项目验收范围**（无外网出口）。

## 验证

```bash
cat evidence/l1_edge_routes.txt                              # ns-edge 只有 10.10.10.0/24、10.10.20.0/24、10.10.30.0/24 三条直连路由
ip netns exec ns-edge ip route show default                  # 预期为空（NAT 降级）
py -3.11 05_代码/netlab/net_check.py                         # 期望 RESULT: PASS connectivity=6/6 acl_drop_pkts=N（N≥1）
```

## 常见错误

- 同网段通、跨网段不通：检查转发是否开启 `sysctl net.ipv4.ip_forward`。
- 路由环路：`ns-edge` 与 `ns-dev` 被注入互指的 `10.10.99.0/24` 路由（且 `ns-dev` 误开 `ip_forward=1`）→ 见 `troubleshoot/02-route-loop.md`。

## 回滚

```bash
ip netns exec ns-edge sysctl -w net.ipv4.ip_forward=0
NETLAB_DP=bridge bash 05_代码/netlab/netlab.sh reset
```