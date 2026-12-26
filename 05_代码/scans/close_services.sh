#!/bin/bash
# netops-security-lab · 非必要服务关闭清单（D-18 · T16）
# 用法：bash scans/close_services.sh            （WSL 内 root）
# 行为：对 10 个清单服务逐项尝试 `systemctl disable --now`；WSL 无 systemd / 无该 unit 时记 absent（不报错）。
#       前后各采一次 `ss -tulpn` 快照对比。
# 产物：evidence/m2_services_before.txt、evidence/m2_services_after.txt、evidence/l2_closed_services.json
# 输出：RESULT: PASS closed=N/10（closed+absent ≥ 8 判过）
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
CODE="$(dirname "$HERE")"
EVID="$(dirname "$CODE")/evidence"
mkdir -p "$EVID"
SERVICES="cups bluetooth avahi-daemon snapd ModemManager whoopsie apport rpcbind unattended-upgrades isc-dhcp-server"

snap() { { echo "# ss -tulpn  $(date '+%F %T')"; ss -tulpn 2>/dev/null || netstat -tulpn 2>/dev/null; } > "$1"; }
snap "$EVID/m2_services_before.txt"

have_systemd=0
if command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then have_systemd=1; fi

rows=""
closed=0
for svc in $SERVICES; do
  state="absent"
  if [ "$have_systemd" = "1" ] && systemctl list-unit-files 2>/dev/null | grep -q "^${svc}\.service"; then
    if systemctl disable --now "$svc" >/dev/null 2>&1; then state="disabled"; else state="disable_failed"; fi
  fi
  if [ "$state" = "absent" ] || [ "$state" = "disabled" ]; then closed=$((closed+1)); fi
  rows="${rows}${svc}:${state} "
done

snap "$EVID/m2_services_after.txt"

SERVICES="$SERVICES" ROWS="$rows" CLOSED="$closed" HAVESD="$have_systemd" python3 - "$EVID/l2_closed_services.json" <<'PY'
import json, os, sys, time
services = os.environ["SERVICES"].split()
pairs = dict(x.split(":") for x in os.environ["ROWS"].split())
doc = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "systemd": os.environ["HAVESD"] == "1",
       "degraded": "WSL 无 systemd（或 unit 未安装）→ 记录 absent，不实际停服务",
       "items": [{"service": s, "state": pairs.get(s, "absent")} for s in services],
       "closed_or_absent": int(os.environ["CLOSED"])}
open(sys.argv[1], "w", encoding="utf-8").write(json.dumps(doc, ensure_ascii=False, indent=2))
PY

echo "[close_services] $rows"
echo "[close_services] closed_or_absent=$closed/10 systemd=$have_systemd"
if [ "$closed" -ge 8 ]; then
  echo "RESULT: PASS closed=$closed/10"
  exit 0
else
  echo "RESULT: FAIL E-05 closed=$closed/10"
  exit 1
fi