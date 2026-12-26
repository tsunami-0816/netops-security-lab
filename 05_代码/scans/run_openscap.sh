#!/bin/bash
# netops-security-lab · OpenSCAP CIS Level 1 基线（D-22 · T19）
# 说明：本机 WSL 未装 openscap-scanner（离线）→ 降级：调用 scans/_checks.py oscap suite 的本地只读探针
# 输出：data/baseline_checks_oscap.csv + evidence/l3_oscap_degraded.txt
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
EVID="$(dirname "$(dirname "$HERE")")/evidence"
mkdir -p "$EVID"
if command -v oscap >/dev/null 2>&1; then
  echo "[run_openscap] 检测到 oscap：$(oscap --version 2>/dev/null | head -1)"
else
  echo "[run_openscap] WARN: 未安装 openscap-scanner（E-01 级降级）→ 使用本地只读探针 scans/_checks.py oscap"
fi
python3 "$HERE/_checks.py" oscap > "$EVID/l3_oscap_degraded.txt" 2>&1
cat "$EVID/l3_oscap_degraded.txt"
grep -q "RESULT: PASS" "$EVID/l3_oscap_degraded.txt"