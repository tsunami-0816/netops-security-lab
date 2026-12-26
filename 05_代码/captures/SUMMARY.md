# 抓包摘要（captures/SUMMARY.md · D-08 · T08）

生成时间：2026-12-26 02:39:23（WSL 6.18.33.2-microsoft-standard-WSL2）
抓包工具：tcpdump version 4.99.1

| 场景 | 文件 | 抓包口 | 过滤条件 | 包数 | 说明 |
|---|---|---|---|---|---|
| s1 ACL 丢包（访客→研发） | s1_acl_drop.pcap | veth-guest | arp or icmp | 2 | ICMP 请求发出但无应答（ARP 得不到研发侧回应），对应 FORWARD DROP |
| s2 TCP SYN 重传（访客→研发 80） | s2_syn_retrans.pcap | veth-guest | tcp port 80 | 2 | 重复 SYN 同 seq = 重传，对端无 SYN-ACK |
| s3 Trunk 802.1Q 标签 | s3_trunk_tag.pcap | veth-trunk | vlan and icmp | 4 | 帧带 802.1Q tag（VID 10），验证 trunk 打标 |

复看命令：`tcpdump -r captures/<文件>.pcap -nn -e`
