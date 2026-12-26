# 排障 08 · 连接数打满

## 现象

新连接超时或 `connection refused`；`ss -s` 显示 `TIME-WAIT` 爆量；服务端日志 `Too many open files`；`dmesg` 有 `nf_conntrack: table full`。

## 定位命令

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "ss -s; ss -tan state time-wait | wc -l"
wsl -d Ubuntu-22.04 -u root -- bash -lc "ulimit -n; cat /proc/sys/net/core/somaxconn"
wsl -d Ubuntu-22.04 -u root -- bash -lc "cat /proc/sys/net/netfilter/nf_conntrack_count /proc/sys/net/netfilter/nf_conntrack_max 2>/dev/null"
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-edge iptables -L FORWARD -n -v | head -20"
```

## 根因

- 大量短连接不 keep-alive → TIME-WAIT 堆积；
- `nf_conntrack_max` 偏小被 iptables 规则打满；
- 单进程 fd 上限 `ulimit -n` 过小。

## 恢复

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "sysctl -w net.netfilter.nf_conntrack_max=131072"
wsl -d Ubuntu-22.04 -u root -- bash -lc "sysctl -w net.ipv4.tcp_tw_reuse=1"
# 收紧规则（减少每包都进 conntrack 的宽规则），改完看计数：
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-edge iptables -L -n -v"
```

## 验证

```text
ss -s → TIME-WAIT 数量回落；nf_conntrack_count / max < 70%
py -3.11 05_代码/netlab/net_check.py → RESULT: PASS connectivity=6/6
py -3.11 05_代码/scripts/health_check.py → core_ok=True
```