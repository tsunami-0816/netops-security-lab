#!/usr/bin/env bash
# install_deps.sh — WSL Ubuntu 内依赖安装 / 检查（T02 / D-48）
# 用法：bash netlab/install_deps.sh           安装缺失包（apt）
#       bash netlab/install_deps.sh --check   只检查不安装
# 输出契约：最后一行 RESULT: PASS deps_ok=<n> [degraded=<可降级缺失>] / RESULT: FAIL E-01 missing=<硬缺失>
# 错误码：E-01 缺依赖/安装失败
# 2026-12-26 第 6 步冒烟修复：openscap-scanner 在 Ubuntu 22.04 apt 无候选包（apt 只有 libopenscap8 库，
#   没有 oscap 可执行；apt-get install 报 Unable to locate package → 旧版 deps 总闸永远 FAIL，
#   make.py up 跑不通）。设计已给 OpenSCAP 降级路线（scans/run_openscap.sh 查不到 oscap →
#   scans/_checks.py 本地只读探针，README §5 已登记），故把 openscap-scanner 列入 DEGRADABLE：
#   缺失只打 DEGRADED，不把 deps 总闸判 FAIL。其余 11 个包仍是硬依赖。
set -uo pipefail

PKGS=(openvswitch-switch dnsmasq nmap lynis openscap-scanner openssh-server tcpdump iproute2 iputils-ping curl dnsutils python3)
DEGRADABLE=(openscap-scanner)
CHECK_ONLY=0
[ "${1:-}" = "--check" ] && CHECK_ONLY=1

is_degradable() {
  local p="$1" d
  for d in "${DEGRADABLE[@]}"; do
    [ "$d" = "$p" ] && return 0
  done
  return 1
}

have() {
  local p="$1"
  if command -v "$p" >/dev/null 2>&1; then return 0; fi
  case "$p" in
    openvswitch-switch) command -v ovs-vsctl >/dev/null 2>&1 ;;
    openssh-server) command -v sshd >/dev/null 2>&1 || [ -x /usr/sbin/sshd ] ;;
    openscap-scanner) command -v oscap >/dev/null 2>&1 ;;
    dnsutils) command -v dig >/dev/null 2>&1 ;;
    iproute2) command -v ip >/dev/null 2>&1 ;;
    iputils-ping) command -v ping >/dev/null 2>&1 ;;
    *) return 1 ;;
  esac
}

missing=()
degraded=()
ok=0
for p in "${PKGS[@]}"; do
  if have "$p"; then
    echo "  OK    $p"
    ok=$((ok + 1))
  elif is_degradable "$p"; then
    echo "  DEGRADED  $p（Ubuntu 22.04 apt 无 oscap 可执行包；run_openscap.sh 走本地只读探针降级）"
    degraded+=("$p")
  else
    echo "  MISS  $p"
    missing+=("$p")
  fi
done

if [ "${#missing[@]}" -eq 0 ] && [ "${#degraded[@]}" -eq 0 ]; then
  echo "RESULT: PASS deps_ok=${ok}"
  exit 0
fi

if [ "$CHECK_ONLY" -eq 1 ]; then
  if [ "${#missing[@]}" -eq 0 ]; then
    echo "RESULT: PASS deps_ok=${ok} degraded=${degraded[*]}"
    exit 0
  fi
  echo "RESULT: FAIL E-01 missing=${missing[*]}"
  exit 1
fi

# ---- 安装（apt；逐个包装，单个失败继续装其余，最后汇总）----
export DEBIAN_FRONTEND=noninteractive
echo "[deps] apt-get update（最多 120s，失败不中断，继续尝试 install）"
timeout 120 apt-get update -qq || echo "WARN: apt-get update 超时/失败（E-07），继续尝试 install"

failed=()
still_degraded=()
for p in "${missing[@]}" "${degraded[@]}"; do
  if have "$p"; then
    echo "  OK    $p"
    ok=$((ok + 1))
    continue
  fi
  echo "[deps] apt-get install -y --no-install-recommends $p"
  if timeout 300 apt-get install -y --no-install-recommends "$p" >/dev/null 2>&1 && have "$p"; then
    echo "  installed $p"
    ok=$((ok + 1))
  elif is_degradable "$p"; then
    echo "  DEGRADED  $p（apt 装不上 → 保持降级，run_openscap.sh 走本地只读探针）"
    still_degraded+=("$p")
  else
    echo "  FAILED    $p"
    failed+=("$p")
  fi
done

if [ "${#failed[@]}" -eq 0 ]; then
  if [ "${#still_degraded[@]}" -eq 0 ]; then
    echo "RESULT: PASS deps_ok=${ok}"
  else
    echo "RESULT: PASS deps_ok=${ok} degraded=${still_degraded[*]}"
  fi
  exit 0
else
  echo "RESULT: FAIL E-01 install_failed=${failed[*]}"
  echo "      提示：检查网络/apt 源（见 /etc/apt/sources.list），或离线安装对应 .deb"
  exit 1
fi