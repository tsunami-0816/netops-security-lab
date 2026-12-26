#!/usr/bin/env bash
# ovs_detect.sh — OVS datapath 探测（T02 / D-11）
# 输出：仅一行 datapath 名称（kernel | userspace | bridge），退出码 0
# 降级链：kernel（openvswitch 内核模块可用）→ userspace（NETLAB_DP=userspace 强制）→ Linux bridge（无 ovs-vsctl 或模块不可用）
set -uo pipefail

FORCE="${NETLAB_DP:-auto}"

if [ "$FORCE" = "bridge" ]; then echo "bridge"; exit 0; fi

if command -v ovs-vsctl >/dev/null 2>&1; then
  if [ "$FORCE" = "userspace" ]; then echo "userspace"; exit 0; fi
  # 内核模块已加载？
  if [ -d /sys/module/openvswitch ]; then echo "kernel"; exit 0; fi
  # 尝试加载（需要 root；失败不报错）
  if modprobe openvswitch 2>/dev/null && [ -d /sys/module/openvswitch ]; then
    echo "kernel"; exit 0
  fi
  # 有 ovs-vsctl 但内核模块不可用：若 ovsdb-server 在跑则 userspace 可能可用，否则降级 bridge
  if pgrep -x ovs-vswitchd >/dev/null 2>&1; then echo "userspace"; exit 0; fi
fi

echo "bridge"
exit 0