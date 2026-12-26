# 排障 05 · 端口被拦

## 现象

`telnet`/`curl` 目标端口超时（不是 refused）；抓包只见 SYN 不见 SYN-ACK，客户端重传（`captures/s2_syn_retrans.pcap`）。

## 定位命令

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-edge iptables -L FORWARD -n -v --line-numbers"
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-edge iptables -L INPUT -n -v --line-numbers"
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-edge tcpdump -ni any 'tcp and port 8081' -c 5"
```

## 根因

1. `apply_fixes.sh` 的 F-05 把 `ns-edge` `INPUT`/`FORWARD` 默认策略设为 `DROP`，只放行 `lo` 与 `ESTABLISHED,RELATED` → 新增服务端口未放行即被拦。
2. ACL 规则错写在根命名空间（bridge 转发走 `ns-edge` 的 FORWARD，不进根 ns）。

## 恢复

```bash
# 放行指定端口（示例 8081）
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-edge iptables -I FORWARD 1 -p tcp --dport 8081 -j ACCEPT"
# 或撤掉误拦规则
wsl -d Ubuntu-22.04 -u root -- bash -lc "ip netns exec ns-edge iptables -D FORWARD -i vlan30 -o vlan20 -j DROP"
```

## 验证

```text
py -3.11 05_代码/netlab/net_check.py → RESULT: PASS connectivity=6/6
evidence/l1_acl_counters.txt 中对应规则 pkts 不再增长
```