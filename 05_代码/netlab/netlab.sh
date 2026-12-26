#!/usr/bin/env bash
# netlab.sh — L1 网络实验环境（WSL2 netns + Open vSwitch / Linux bridge 降级）
# 任务：T03 拓扑 / T04 路由+NAT / T05 ACL / T06 dnsmasq / T07 计时与断言 / T11 datapath 探测
# 用法：bash netlab/netlab.sh up | down | reset | status | check
# 输出契约：最后一行 RESULT: PASS/FATAL… 见各子命令；错误码 E-01 缺依赖 / E-02 权限 /
#           E-03 配置非法 / E-04 前置未起 / E-07 超时超阈
# 说明：仅在 WSL2 Ubuntu-22.04（root）内运行；全部对象都以 ns-office/ns-dev/ns-guest/ns-edge 与 br-core 命名，可反复 up/down。
set -uo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
EVID="$ROOT/evidence"
RUN=/tmp/netops-netlab
mkdir -p "$EVID/logs" "$RUN"

BR=br-core
NS_OFFICE=ns-office; NS_DEV=ns-dev; NS_GUEST=ns-guest; NS_EDGE=ns-edge
# 网段约定（与 net_check / 文档 / 计算用例一致）
OCT_OFFICE=10.10.10; OCT_DEV=10.10.20; OCT_GUEST=10.10.30
DP_FILE="$EVID/l1_datapath.txt"

say() { echo "[netlab] $*"; }
die() { echo "[netlab] ERROR $1 $2"; echo "RESULT: FAIL $1 $2"; exit 1; }

[ "$(id -u)" -eq 0 ] || die E-02 "需要 root：wsl -d Ubuntu-22.04 -u root -- bash netlab/netlab.sh $*"

need_tools() {
  command -v ip >/dev/null 2>&1 || die E-01 "缺 iproute2（跑 netlab/install_deps.sh）"
}

datapath() {
  local forced="${NETLAB_DP:-}"
  if [ -n "$forced" ]; then echo "$forced"; return 0; fi
  bash "$DIR/ovs_detect.sh"
}

# ---------- 建桥（kernel/userspace=OVS；bridge=Linux bridge VLAN 过滤） ----------
bridge_up() {
  local dp="$1"
  if [ "$dp" = "kernel" ] || [ "$dp" = "userspace" ]; then
    ovs-vsctl --may-exist add-br "$BR" || die E-03 "ovs-vsctl add-br 失败"
    ip link set "$BR" up
    ovs-vsctl --may-exist add-port "$BR" veth-office tag=10
    ovs-vsctl --may-exist add-port "$BR" veth-dev    tag=20
    ovs-vsctl --may-exist add-port "$BR" veth-guest  tag=30
    ovs-vsctl --may-exist add-port "$BR" veth-trunk  trunks=10,20,30
  else
    # Linux bridge 降级：VLAN filtering（pvid=access；trunk 允许 10,20,30）
    # vlan_default_pvid 0：不自动建 VLAN 1；每个端口先删 vid 1 再加 pvid（否则 bridge vlan add 会失败）
    ip link add "$BR" type bridge vlan_filtering 1 vlan_default_pvid 0 2>/dev/null || true
    ip link set "$BR" up
    for spec in "veth-office:10" "veth-dev:20" "veth-guest:30"; do
      local dev="${spec%%:*}" pvid="${spec##*:}"
      ip link set "$dev" master "$BR" 2>/dev/null || true
      ip link set "$dev" up
      bridge vlan del dev "$dev" vid 1 2>/dev/null || true
      bridge vlan add dev "$dev" vid "$pvid" pvid untagged 2>/dev/null \
        || echo "[netlab] WARN: bridge vlan add $dev pvid $pvid 失败"
    done
    ip link set veth-trunk master "$BR" 2>/dev/null || true
    ip link set veth-trunk up
    bridge vlan del dev veth-trunk vid 1 2>/dev/null || true
    for vid in 10 20 30; do
      bridge vlan add dev veth-trunk vid "$vid" 2>/dev/null \
        || echo "[netlab] WARN: bridge vlan add veth-trunk vid $vid 失败"
    done
  fi
  for dev in veth-office veth-dev veth-guest veth-trunk; do ip link set "$dev" up; done
}

bridge_down() {
  if ovs-vsctl br-exists "$BR" 2>/dev/null; then
    ovs-vsctl --if-exists del-br "$BR"
  fi
  ip link del "$BR" 2>/dev/null || true
  for dev in veth-office veth-dev veth-guest veth-trunk; do
    ip link del "$dev" 2>/dev/null || true
  done
}

# ---------- up ----------
up() {
  need_tools
  if ip netns list 2>/dev/null | grep -q "^$NS_OFFICE\b" && ip netns list 2>/dev/null | grep -q "^$NS_EDGE\b"; then
    say "拓扑已存在（already running）→ 幂等返回"
    return 0
  fi
  local dp; dp="$(datapath)"
  echo "datapath=$dp" | tee "$DP_FILE"
  [ "$dp" != "bridge" ] || echo "[netlab] WARN: 降级 → Linux bridge（OVS 不可用，见 evidence/l1_datapath.txt）"
  command -v iptables >/dev/null 2>&1 || die E-01 "缺 iptables"

  # 1) netns + veth 对
  for ns in "$NS_OFFICE" "$NS_DEV" "$NS_GUEST" "$NS_EDGE"; do ip netns add "$ns" 2>/dev/null || true; done
  ip link add veth-office type veth peer name eth0 netns "$NS_OFFICE" 2>/dev/null || true
  ip link add veth-dev    type veth peer name eth0 netns "$NS_DEV"    2>/dev/null || true
  ip link add veth-guest  type veth peer name eth0 netns "$NS_GUEST"  2>/dev/null || true
  ip link add veth-trunk  type veth peer name eth-trunk netns "$NS_EDGE" 2>/dev/null || true

  # 2) OVS / Linux bridge（VLAN 10/20/30）
  bridge_up "$dp"

  # 3) 终端主机（静态地址 .10，网关 .1 在 ns-edge 的 vlanX 子接口）
  for pair in "$NS_OFFICE:$OCT_OFFICE" "$NS_DEV:$OCT_DEV" "$NS_GUEST:$OCT_GUEST"; do
    local ns="${pair%%:*}" net="${pair##*:}"
    ip netns exec "$ns" ip link set lo up
    ip netns exec "$ns" ip link set eth0 up
    ip netns exec "$ns" ip addr replace "${net}.10/24" dev eth0
    ip netns exec "$ns" ip route replace default via "${net}.1" dev eth0
  done

  # 4) ns-edge：trunk 口上建 vlan10/20/30 子接口 + 网关地址 + ip_forward
  ip netns exec "$NS_EDGE" ip link set lo up
  ip netns exec "$NS_EDGE" ip link set eth-trunk up
  for item in "vlan10:10:$OCT_OFFICE" "vlan20:20:$OCT_DEV" "vlan30:30:$OCT_GUEST"; do
    local vif="${item%%:*}"
    local rest="${item#*:}"
    local vid="${rest%%:*}"
    local net="${rest##*:}"
    ip netns exec "$NS_EDGE" ip link add link eth-trunk name "$vif" type vlan id "$vid" 2>/dev/null || true
    ip netns exec "$NS_EDGE" ip link set "$vif" up
    ip netns exec "$NS_EDGE" ip addr replace "${net}.1/24" dev "$vif"
  done
  ip netns exec "$NS_EDGE" sysctl -qw net.ipv4.ip_forward=1

  # 5) NAT（MASQUERADE）：转发流量只查 ns-edge netns 的 netfilter 表，规则必须写在 `ip netns exec ns-edge` 内；
  #    宿主默认 netns 的 iptables 规则对 ns-edge 的转发流量完全不命中（见 docs-site/docs/ops/drill/acl-block.md 的坑）。
  #    ns-edge 只有 eth-trunk + vlan10/20/30 三个直连口，没有对外出口口/默认路由 → 做不了真 NAT：
  #    不写无效规则，如实打 NAT: DEGRADED（不阻断 L1，见 README §5 / 映射表 D-04 ⚠️）。
  ip netns exec "$NS_EDGE" ip -4 route 2>/dev/null | tee "$EVID/l1_edge_routes.txt"
  local edge_egress
  edge_egress="$(ip netns exec "$NS_EDGE" ip route show default 2>/dev/null | awk '{print $5; exit}')"
  if [ -n "$edge_egress" ]; then
    ip netns exec "$NS_EDGE" iptables -t nat -C POSTROUTING -s 10.10.0.0/16 -o "$edge_egress" -j MASQUERADE 2>/dev/null \
      || ip netns exec "$NS_EDGE" iptables -t nat -A POSTROUTING -s 10.10.0.0/16 -o "$edge_egress" -j MASQUERADE
    say "NAT: MASQUERADE 10.10.0.0/16 -> $edge_egress (in ns-edge) OK"
  else
    echo "[netlab] WARN: NAT: DEGRADED —— ns-edge 无默认路由/对外出口口（仅 vlan10/20/30 直连网段），MASQUERADE 未生效；不阻断 L1（见 README §5 / D-04）"
  fi

  # 6) ACL：访客 VLAN30 → 研发 VLAN20 正向+返向 DROP；VLAN10↔VLAN20 放行（幂等：先 -C 再 -A）
  local fwd
  fwd() { ip netns exec "$NS_EDGE" iptables "$@"; }
  add_rule() { fwd -C "$@" 2>/dev/null || fwd -A "$@"; }
  add_rule FORWARD -i vlan30 -o vlan20 -j DROP
  add_rule FORWARD -i vlan20 -o vlan30 -j DROP
  add_rule FORWARD -i vlan10 -o vlan20 -j ACCEPT
  add_rule FORWARD -i vlan20 -o vlan10 -j ACCEPT
  add_rule FORWARD -i vlan10 -o vlan30 -j ACCEPT
  add_rule FORWARD -i vlan30 -o vlan10 -j ACCEPT
  # up 时的计数快照（流量前，预期全 0）；流量后的计数快照由 netlab/net_check.py 覆盖写 evidence/l1_acl_counters.txt
  fwd -L FORWARD -v -n -x > "$EVID/l1_acl_counters_before.txt" 2>&1 || true

  # 7) dnsmasq ×3（不依赖 systemd：--pid-file 后台起，见 P2-02）
  if command -v dnsmasq >/dev/null 2>&1; then
    for v in vlan10 vlan20 vlan30; do
      if [ -f "$RUN/$v.pid" ] && kill -0 "$(cat "$RUN/$v.pid" 2>/dev/null)" 2>/dev/null; then
        say "dnsmasq $v 已在运行"; continue
      fi
      ip netns exec "$NS_EDGE" dnsmasq -C "$DIR/dnsmasq/$v.conf" --pid-file="$RUN/$v.pid" \
        || echo "[netlab] WARN: dnsmasq $v 启动失败（DNS/DHCP 断言将失败）"
    done
  else
    echo "[netlab] WARN: 缺 dnsmasq（跑 netlab/install_deps.sh），跳过 DHCP/DNS（E-01 级降级）"
  fi
  say "up 完成"
}

# ---------- down ----------
down() {
  for v in vlan10 vlan20 vlan30; do
    if [ -f "$RUN/$v.pid" ]; then kill "$(cat "$RUN/$v.pid" 2>/dev/null)" 2>/dev/null || true; rm -f "$RUN/$v.pid"; fi
  done
  pkill -f "dnsmasq -C $DIR/dnsmasq" 2>/dev/null || true
  # ACL/NAT 规则（清了即可；不存在不报错）
  ip netns exec "$NS_EDGE" iptables -D FORWARD -i vlan30 -o vlan20 -j DROP 2>/dev/null || true
  ip netns exec "$NS_EDGE" iptables -D FORWARD -i vlan20 -o vlan30 -j DROP 2>/dev/null || true
  for ns in "$NS_GUEST" "$NS_DEV" "$NS_OFFICE" "$NS_EDGE"; do ip netns del "$ns" 2>/dev/null || true; done
  bridge_down
  # NAT 已明确降级（无 ns-edge 出口口，不在宿主 netns 写规则）→ down 不需要清宿主 nat 表
  say "down 完成"
}

status() {
  echo "== ip netns list =="; ip netns list 2>/dev/null || true
  echo "== br-core (ovs) =="; ovs-vsctl show 2>/dev/null | sed -n '1,40p' || true
  echo "== bridge =="; ip -d link show "$BR" 2>/dev/null | sed -n '1,3p' || true
  echo "== dnsmasq =="; ls -l "$RUN"/*.pid 2>/dev/null || echo "(no pid files)"
  if [ -f "$DP_FILE" ]; then echo "== datapath =="; cat "$DP_FILE"; fi
  echo "RESULT: PASS status"
}

case "${1:-}" in
  up)    up;    echo "RESULT: PASS netlab_up";;
  down)  down;  echo "RESULT: PASS netlab_down";;
  reset)
    t0=$(date +%s)
    down
    up
    t1=$(date +%s)
    secs=$((t1 - t0))
    echo "{\"reset_seconds\": $secs, \"at\": \"$(date '+%F %T')\", \"datapath\": \"$(cat "$DP_FILE" 2>/dev/null | cut -d= -f2)\"}" > "$EVID/l1_reset_timing.json"
    if [ "$secs" -gt 30 ]; then
      echo "RESULT: FAIL E-07 reset_seconds=$secs（阈值 30s）"; exit 1
    fi
    echo "RESULT: PASS netlab_reset reset_seconds=$secs";;
  status) status;;
  *) echo "用法: bash netlab.sh up|down|reset|status"; echo "RESULT: FAIL E-06 bad_args"; exit 2;;
esac