# 日志时间线切片：acl_drop

生成于 2026-12-26 02:39:07

## [2026-12-26 02:24:18] evidence/l1_datapath.txt（1 行，摘 1 行）
```
datapath=kernel
```

## [2026-12-26 02:38:55] evidence/l1_acl_counters.txt（8 行，摘 8 行）
```
Chain FORWARD (policy ACCEPT 0 packets, 0 bytes)
    pkts      bytes target     prot opt in     out     source               destination         
      21     1332 DROP       all  --  vlan30 vlan20  0.0.0.0/0            0.0.0.0/0           
       0        0 DROP       all  --  vlan20 vlan30  0.0.0.0/0            0.0.0.0/0           
       8      672 ACCEPT     all  --  vlan10 vlan20  0.0.0.0/0            0.0.0.0/0           
       8      700 ACCEPT     all  --  vlan20 vlan10  0.0.0.0/0            0.0.0.0/0           
       3      252 ACCEPT     all  --  vlan10 vlan30  0.0.0.0/0            0.0.0.0/0           
       3      252 ACCEPT     all  --  vlan30 vlan10  0.0.0.0/0            0.0.0.0/0           
```

## [2026-12-26 02:38:55] evidence/l1_connectivity_BEFORE.json（142 行，摘 40 行）
```
{
  "at": "2026-12-26 02:38:55",
  "cases": [
    {
      "id": "A1",
      "name": "office→dev ping",
      "from": "ns-office",
      "to": "10.10.20.10",
      "probe": "ping",
      "expect": "reachable",
      "actual": "reachable",
      "state": "reachable",
      "blocked_by": null,
      "pass": true,
      "detail": "rtt min/avg/max/mdev = 1.983/1.983/1.983/0.000 ms"
    },
    {
      "id": "A2",
      "name": "office→guest ping",
      "from": "ns-office",
      "to": "10.10.30.10",
      "probe": "ping",
      "expect": "reachable",
      "actual": "reachable",
      "state": "reachable",
      "blocked_by": null,
      "pass": true,
      "detail": "rtt min/avg/max/mdev = 2.339/2.339/2.339/0.000 ms"
    },
    {
      "id": "A3",
      "name": "dev→office ping",
      "from": "ns-dev",
      "to": "10.10.10.10",
      "probe": "ping",
      "expect": "reachable",
      "actual": "reachable",
      "state": "reachable",
      "blocked_by": null,
      "pass": true,
```

