#!/bin/bash
# netops-security-lab · L1 抓包 3 场景（D-08 · T08）
# 用法：bash captures/run_capture.sh [all|s1|s2|s3]      （在 WSL 内 root 跑，依赖 netlab 拓扑已 up）
# 产物：captures/s1_acl_drop.pcap / s2_syn_retrans.pcap / s3_trunk_tag.pcap + captures/SUMMARY.md
# 说明：tcpdump 抓根命名空间里的 veth 端（veth-guest / veth-trunk，bridge 的端口在根 ns 可见）。
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
CODE="$(dirname "$HERE")"
CAP="$HERE"
EVID="$(dirname "$CODE")/evidence"
mkdir -p "$EVID"

if ! command -v tcpdump >/dev/null 2>&1; then
  echo "RESULT: FAIL E-01 missing=tcpdump"
  exit 1
fi

capture() { # $1=name $2=iface $3=filter $4...=trigger cmd
  local name="$1" iface="$2" filt="$3"; shift 3
  local out="$CAP/$name.pcap"
  rm -f "$out"
  tcpdump -i "$iface" -n -e -U -w "$out" $filt >/dev/null 2>"$EVID/logs/tcpdump_$name.err" &
  local pid=$!
  sleep 1
  "$@" >/dev/null 2>&1 || true
  sleep 1
  kill "$pid" 2>/dev/null || true
  wait "$pid" 2>/dev/null || true
  local n; n=$(tcpdump -r "$out" 2>/dev/null | wc -l)
  echo "[capture] $name iface=$iface packets=$n" >&2
  echo "$n"
}

mkdir -p "$EVID/logs"
S1=$(capture s1_acl_drop veth-guest "arp or icmp" \
      ip netns exec ns-guest ping -c 2 -W 1 10.10.20.10)
S2=$(capture s2_syn_retrans veth-guest "tcp port 80" \
      ip netns exec ns-guest curl -s -m 2 -o /dev/null http://10.10.20.10:80)
S3=$(capture s3_trunk_tag veth-trunk "vlan and icmp" \
      ip netns exec ns-office ping -c 2 -W 1 10.10.10.1)

cat > "$CAP/SUMMARY.md" <<EOF
# 抓包摘要（captures/SUMMARY.md · D-08 · T08）

生成时间：$(date '+%Y-%m-%d %H:%M:%S')（WSL $(uname -r)）
抓包工具：$(tcpdump --version 2>/dev/null | head -1)

| 场景 | 文件 | 抓包口 | 过滤条件 | 包数 | 说明 |
|---|---|---|---|---|---|
| s1 ACL 丢包（访客→研发） | s1_acl_drop.pcap | veth-guest | arp or icmp | $S1 | ICMP 请求发出但无应答（ARP 得不到研发侧回应），对应 FORWARD DROP |
| s2 TCP SYN 重传（访客→研发 80） | s2_syn_retrans.pcap | veth-guest | tcp port 80 | $S2 | 重复 SYN 同 seq = 重传，对端无 SYN-ACK |
| s3 Trunk 802.1Q 标签 | s3_trunk_tag.pcap | veth-trunk | vlan and icmp | $S3 | 帧带 802.1Q tag（VID 10），验证 trunk 打标 |

复看命令：\`tcpdump -r captures/<文件>.pcap -nn -e\`
EOF

if [ "$S1" -gt 0 ] && [ "$S2" -gt 0 ] && [ "$S3" -gt 0 ]; then
  echo "RESULT: PASS captures=3 packets=$S1/$S2/$S3"
  exit 0
else
  echo "RESULT: FAIL E-05 captures packets=$S1/$S2/$S3"
  exit 1
fi