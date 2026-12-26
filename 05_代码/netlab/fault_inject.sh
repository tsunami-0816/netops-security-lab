#!/bin/bash
# netops-security-lab · L6 故障注入与恢复（D-40 · T27）
# 用法（WSL 内 root，依赖 netlab 拓扑已 up 且 datapath=bridge）：
#   bash netlab/fault_inject.sh <case>          注入故障（vlan-mismatch | route-loop | disk-full | acl-block）
#   bash netlab/fault_inject.sh --fix <case>    恢复
# 产物：evidence/l6_<case>_inject.txt / evidence/l6_<case>_fix.txt；data/fault_drills.json（含 mttr_min）
# 约定：① 非 root → E-02 退出 1；② 重复注入 → 先检测，已处于注入态则幂等跳过（不重复注入）；
#       ③ 判定用「现象特征」而非宽松的 rc≠0（route-loop 必须是 Time to live exceeded；disk-full fix 必须卸载成功且写探针成功）。
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
CODE="$(dirname "$HERE")"
PROJ="$(dirname "$CODE")"
EV="$PROJ/evidence"; DATA="$PROJ/data"
mkdir -p "$EV/logs" "$DATA"

MODE="inject"; CASE=""
if [ "${1:-}" = "--fix" ]; then MODE="fix"; CASE="${2:-}"; else CASE="${1:-}"; fi
case "$CASE" in vlan-mismatch|route-loop|disk-full|acl-block) ;; *) echo "用法：fault_inject.sh [--fix] <vlan-mismatch|route-loop|disk-full|acl-block>"; echo "RESULT: FAIL E-06 unknown_case=${CASE:-none}"; exit 1;; esac

# root 检测（E-02）：bridge/ip netns/iptables/mount 都需要 root
if [ "$(id -u)" != "0" ]; then
  echo "[fault_inject] ERROR E-02 需要 root：wsl -d Ubuntu-22.04 -u root -- bash netlab/fault_inject.sh $*"
  echo "RESULT: FAIL E-02 need_root case=${CASE} mode=${MODE}"
  exit 1
fi

OUT="$EV/l6_${CASE}_${MODE}.txt"
# Q-010 修复：本轮输出先写 RUN_OUT，结束时再决定是否覆盖 OUT —— 重复注入（DUP=1）不截断旧证据
RUN_OUT="$EV/logs/l6_${CASE}_${MODE}_run.txt"
mkdir -p "$EV/logs"
: > "$RUN_OUT"
say() { echo "$@" | tee -a "$RUN_OUT"; }
now() { date '+%s'; }
T0=$(now)
DUP=0
# 各 case 的现象/根因默认值（重复注入分支也保留原文，不写空串覆盖 fault_drills.json —— Q-010）
case "$CASE" in
  vlan-mismatch) SYMPTOM="guest 无法 ping 通网关 10.10.30.1（pvid 被改为 20）"; ROOT="veth-guest pvid 30 被误改为 20" ;;
  acl-block)     SYMPTOM="办公网 ping 研发主机 10.10.20.10 不通（ACL 误封）"; ROOT="FORWARD 链误加 -i vlan10 -o vlan20 DROP" ;;
  route-loop)    SYMPTOM="ns-office ping 10.10.99.1 报 Time to live exceeded（From 10.10.20.10）"; ROOT="ns-edge 与 ns-dev 被写入互指的 10.10.99.0/24 路由，且 ns-dev 被误开 ip_forward=1 → 包在两跳之间打转直到 TTL 耗尽" ;;
  disk-full)     SYMPTOM="写 /mnt/netlab_disk 报 No space left on device"; ROOT="/mnt/netlab_disk tmpfs 被 dd 写满" ;;
esac

case "$CASE" in
  vlan-mismatch)
    # 按实际 datapath 选工具：OVS（kernel/userspace，ovs-vsctl port-to-br 能查到）改 tag；降级 Linux bridge 用 bridge vlan
    if ovs-vsctl port-to-br veth-guest >/dev/null 2>&1; then
      cur_pvid="$(ovs-vsctl get port veth-guest tag 2>/dev/null | tr -d '\"')"
      dp_kind="ovs"
    else
      cur_pvid="$(bridge vlan show dev veth-guest 2>/dev/null | awk '/PVID/ {print $2; exit}')"
      dp_kind="bridge"
    fi
    if [ "$MODE" = "inject" ]; then
      if [ "$cur_pvid" = "20" ]; then
        say "[inject] 重复注入检测：veth-guest ${dp_kind} VLAN 已是 20（已处于注入态）→ 幂等跳过，不重复注入"
        OK=1; DUP=1
      else
        if [ "$dp_kind" = "ovs" ]; then
          ovs-vsctl set port veth-guest tag=20
          say "[inject] veth-guest tag=${cur_pvid}→20（访客 VLAN 被错划到研发 VLAN 20，datapath=ovs）"
          ovs-vsctl list port veth-guest | grep -E '^tag' | tee -a "$OUT"
        else
          bridge vlan del dev veth-guest vid 30 2>/dev/null || true
          bridge vlan add dev veth-guest vid 20 pvid untagged 2>/dev/null || true
          say "[inject] veth-guest pvid 30→20（访客 VLAN 被错划到研发 VLAN 20，datapath=bridge）"
          bridge vlan show | tee -a "$OUT"
        fi
        PING=$(ip netns exec ns-guest ping -c 1 -W 1 10.10.30.1 2>&1); RC=$?
        say "[detect] ns-guest ping 10.10.30.1 → rc=$RC（预期不通）"; echo "$PING" | tail -2 | tee -a "$OUT"
        SYMPTOM="guest 无法 ping 通网关 10.10.30.1（pvid 被改为 20）"; ROOT="veth-guest pvid 30 被误改为 20"
        [ "$RC" -ne 0 ] && OK=1 || OK=0
      fi
    else
      if [ "$dp_kind" = "ovs" ]; then
        ovs-vsctl set port veth-guest tag=30
        say "[fix] veth-guest tag=20→30 恢复（datapath=ovs）"
        ovs-vsctl list port veth-guest | grep -E '^tag' | tee -a "$OUT"
      else
        bridge vlan del dev veth-guest vid 20 2>/dev/null || true
        bridge vlan add dev veth-guest vid 30 pvid untagged 2>/dev/null || true
        say "[fix] veth-guest pvid 20→30 恢复（datapath=bridge）"
      fi
      PING=$(ip netns exec ns-guest ping -c 1 -W 1 10.10.30.1 2>&1); RC=$?
      say "[verify] ns-guest ping 10.10.30.1 → rc=$RC（预期通）"; echo "$PING" | tail -2 | tee -a "$OUT"
      [ "$RC" -eq 0 ] && OK=1 || OK=0
    fi
    ;;
  acl-block)
    if [ "$MODE" = "inject" ]; then
      if ip netns exec ns-edge iptables -C FORWARD -i vlan10 -o vlan20 -j DROP 2>/dev/null; then
        say "[inject] 重复注入检测：ns-edge FORWARD 已存在 -i vlan10 -o vlan20 -j DROP（已处于注入态）→ 幂等跳过"
        OK=1; DUP=1
      else
        ip netns exec ns-edge iptables -I FORWARD 1 -i vlan10 -o vlan20 -j DROP
        say "[inject] ns-edge 新增 FORWARD 规则：-i vlan10 -o vlan20 -j DROP（办公→研发 被误封）"
        ip netns exec ns-edge iptables -L FORWARD -v -n --line-numbers | tee -a "$OUT"
        PING=$(ip netns exec ns-office ping -c 1 -W 1 10.10.20.10 2>&1); RC=$?
        say "[detect] ns-office ping 10.10.20.10 → rc=$RC（预期不通）"; echo "$PING" | tail -2 | tee -a "$OUT"
        SYMPTOM="办公网 ping 研发主机 10.10.20.10 不通（ACL 误封）"; ROOT="FORWARD 链误加 -i vlan10 -o vlan20 DROP"
        [ "$RC" -ne 0 ] && OK=1 || OK=0
      fi
    else
      ip netns exec ns-edge iptables -D FORWARD -i vlan10 -o vlan20 -j DROP 2>/dev/null || true
      say "[fix] ns-edge 删除误封规则 -i vlan10 -o vlan20 -j DROP"
      PING=$(ip netns exec ns-office ping -c 1 -W 1 10.10.20.10 2>&1); RC=$?
      say "[verify] ns-office ping 10.10.20.10 → rc=$RC（预期通）"; echo "$PING" | tail -2 | tee -a "$OUT"
      [ "$RC" -eq 0 ] && OK=1 || OK=0
    fi
    ;;
  route-loop)
    # 真环路的两个必要条件（实测）：① 两跳被写入互指路由；② 两跳都开 ip_forward。
    # ns-dev 平时是主机（ip_forward=0），注入时临时误开成路由器，让 10.10.99.0/24 在 ns-edge ↔ ns-dev 之间打转。
    r_edge="$(ip netns exec ns-edge ip route show 10.10.99.0/24 2>/dev/null)"
    r_dev="$(ip netns exec ns-dev ip route show 10.10.99.0/24 2>/dev/null)"
    if [ "$MODE" = "inject" ]; then
      if echo "$r_edge" | grep -q 'via 10.10.20.10' && echo "$r_dev" | grep -q 'via 10.10.20.1'; then
        say "[inject] 重复注入检测：ns-edge / ns-dev 已存在互指的 10.10.99.0/24 路由（已处于注入态）→ 幂等跳过"
        OK=1; DUP=1
      else
        ip netns exec ns-dev sysctl -qw net.ipv4.ip_forward=1
        ip netns exec ns-edge ip route replace 10.10.99.0/24 via 10.10.20.10
        ip netns exec ns-dev  ip route replace 10.10.99.0/24 via 10.10.20.1
        say "[inject] ns-edge 10.10.99.0/24 → 10.10.20.10（ns-dev）；ns-dev 10.10.99.0/24 → 10.10.20.1（ns-edge）；ns-dev ip_forward=1（互指成环）"
        PING=$(ip netns exec ns-office ping -c 1 -W 2 10.10.99.1 2>&1); RC=$?
        say "[detect] ns-office ping 10.10.99.1 → rc=$RC（预期 TTL 耗尽）"; echo "$PING" | head -3 | tee -a "$OUT"
        SYMPTOM="ns-office ping 10.10.99.1 报 Time to live exceeded（From 10.10.20.10）"
        ROOT="ns-edge 与 ns-dev 被写入互指的 10.10.99.0/24 路由，且 ns-dev 被误开 ip_forward=1 → 包在两跳之间打转直到 TTL 耗尽"
        # 合成一行判定：必须「不通 且 报 Time to live exceeded」；只不通但没有 TTL exceeded 不算环路证据
        if [ "$RC" -ne 0 ] && grep -q "Time to live exceeded" <<<"$PING"; then
          OK=1; say "[detect] 判定通过：rc=$RC 且输出含 'Time to live exceeded'（TTL 耗尽=环路特征）"
        else
          OK=0; say "[detect] 判定失败：需 rc≠0 且含 'Time to live exceeded'（实际 rc=$RC）"
        fi
      fi
    else
      ip netns exec ns-edge ip route del 10.10.99.0/24 2>/dev/null || true
      ip netns exec ns-dev  ip route del 10.10.99.0/24 2>/dev/null || true
      ip netns exec ns-dev sysctl -qw net.ipv4.ip_forward=0
      say "[fix] 删除 ns-edge / ns-dev 的 10.10.99.0/24 环路路由，并恢复 ns-dev ip_forward=0"
      PING=$(ip netns exec ns-office ping -c 1 -W 1 10.10.10.1 2>&1); RC=$?
      say "[verify] ns-office ping 10.10.10.1 → rc=$RC（预期通）"; echo "$PING" | tail -2 | tee -a "$OUT"
      left="$(ip netns exec ns-edge ip route show 10.10.99.0/24 2>/dev/null; ip netns exec ns-dev ip route show 10.10.99.0/24 2>/dev/null)"
      fwd="$(ip netns exec ns-dev sysctl -n net.ipv4.ip_forward 2>/dev/null)"
      [ -n "$left" ] && say "[verify] 仍有残留环路路由：$left"
      say "[verify] ns-dev ip_forward=$fwd（预期 0）"
      if [ "$RC" -eq 0 ] && [ -z "$left" ] && [ "$fwd" = "0" ]; then OK=1; else OK=0; fi
    fi
    ;;
  disk-full)
    if [ "$MODE" = "inject" ]; then
      if mountpoint -q /mnt/netlab_disk 2>/dev/null; then
        say "[inject] 重复注入检测：/mnt/netlab_disk 已是 tmpfs 挂载点（已处于注入态）→ 幂等跳过"
        OK=1; DUP=1
      else
        mkdir -p /mnt/netlab_disk
        mount -t tmpfs -o size=512k tmpfs /mnt/netlab_disk 2>/dev/null || true
        dd if=/dev/zero of=/mnt/netlab_disk/fill bs=1k count=2000 2>/dev/null || true
        say "[inject] tmpfs(512k) 挂载到 /mnt/netlab_disk 并写满"
        df -h /mnt/netlab_disk | tee -a "$OUT"
        ERR=$(dd if=/dev/zero of=/mnt/netlab_disk/probe bs=1k count=32 2>&1); RC=$?
        say "[detect] 再写 32k → rc=$RC"; echo "$ERR" | tail -1 | tee -a "$OUT"
        SYMPTOM="写 /mnt/netlab_disk 报 No space left on device"; ROOT="/mnt/netlab_disk tmpfs 被 dd 写满"
        if [ "$RC" -ne 0 ] && grep -q "No space left on device" <<<"$ERR"; then OK=1; else OK=0; fi
      fi
    else
      umount /mnt/netlab_disk 2>/dev/null; urc=$?
      rm -f /mnt/netlab_disk/fill /mnt/netlab_disk/probe 2>/dev/null || true
      say "[fix] 卸载并清理 /mnt/netlab_disk（umount rc=$urc）"
      if mountpoint -q /mnt/netlab_disk 2>/dev/null; then
        say "[verify] FAIL：/mnt/netlab_disk 仍是挂载点（卸载未成功）"; OK=0
      else
        probe=$(dd if=/dev/zero of=/mnt/netlab_disk/probe bs=1k count=8 2>&1); prc=$?
        rm -f /mnt/netlab_disk/probe 2>/dev/null || true
        df -h /mnt/netlab_disk 2>/dev/null | head -2 | tee -a "$OUT"
        say "[verify] 卸载后写探针 8k → rc=$prc（预期 0）"
        [ "$prc" -eq 0 ] && OK=1 || OK=0
      fi
    fi
    ;;
esac

T1=$(now)
say "[time] mode=$MODE case=$CASE seconds=$((T1 - T0))"
say "RESULT: $([ "${OK:-0}" = "1" ] && echo PASS || echo FAIL) case=$CASE mode=$MODE"

# Q-010 修复：重复注入（DUP=1）→ 不覆盖原证据 OUT，本次检测记录另存 *_repeat.txt；非重复 → 本轮输出落 OUT
if [ "${DUP:-0}" = "1" ]; then
  echo "[repo] 重复注入：保留原证据 ${OUT}（不截断），本次检测记录另存 l6_${CASE}_${MODE}_repeat.txt" >> "$RUN_OUT"
  cp -f "$RUN_OUT" "$EV/l6_${CASE}_${MODE}_repeat.txt"
else
  cp -f "$RUN_OUT" "$OUT"
fi

# ---- 写 data/fault_drills.json ----
CASE="$CASE" MODE="$MODE" T0="$T0" T1="$T1" OK="${OK:-0}" DUP="${DUP:-0}" EV="$EV" DATA="$DATA" \
SYMPTOM="${SYMPTOM:-}" ROOT="${ROOT:-}" python3 - <<'PY'
import json, os, time
p = os.path.join(os.environ["DATA"], "fault_drills.json")
try:
    doc = json.load(open(p, encoding="utf-8"))
except Exception:
    doc = {"drills": []}
case = os.environ["CASE"]
t0, t1 = int(os.environ["T0"]), int(os.environ["T1"])
d = next((x for x in doc["drills"] if x["case"] == case), None)
if d is None:
    d = {"case": case}
    doc["drills"].append(d)
if os.environ["MODE"] == "inject":
    if os.environ.get("DUP") == "1":
        # Q-010：重复注入是幂等空操作 —— 保留已有 symptom/root_cause/inject_ts/evidence，不用空串覆盖
        d.setdefault("symptom", os.environ["SYMPTOM"])
        d.setdefault("root_cause", os.environ["ROOT"])
        d.setdefault("mttr_min", None)
    else:
        d.update({"inject_ts": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t0)),
                  "symptom": os.environ["SYMPTOM"], "root_cause": os.environ["ROOT"],
                  "evidence": [f"evidence/l6_{case}_inject.txt"]})
        d.setdefault("mttr_min", None)
else:
    d.update({"fix_ts": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t1)),
              "fix_seconds": t1 - t0, "mttr_min": round((t1 - t0) / 60.0, 2),
              "fix_ok": os.environ["OK"] == "1",
              "evidence": sorted(set(d.get("evidence", []) + [f"evidence/l6_{case}_fix.txt"]))})
mt = [x["mttr_min"] for x in doc["drills"] if x.get("mttr_min") is not None]
doc["summary"] = {"cases": len(doc["drills"]), "avg_mttr_min": round(sum(mt) / len(mt), 2) if mt else None, "max_mttr_min": max(mt) if mt else None}
json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
[ "${OK:-0}" = "1" ] && exit 0 || exit 1