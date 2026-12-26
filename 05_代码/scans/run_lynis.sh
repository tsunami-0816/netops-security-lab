#!/bin/bash
# netops-security-lab · lynis 基线核查（D-21 · T19）
# 说明：本机 WSL 未装 lynis → 走 parse_lynis.py 的 degraded 本地只读探针（不伪称 lynis 结果）
# 输出：data/baseline_checks_lynis.csv + evidence/l3_lynis_degraded.txt
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
if command -v lynis >/dev/null 2>&1; then
  echo "[run_lynis] 检测到 lynis：$(lynis --version 2>/dev/null | head -1)"
else
  echo "[run_lynis] WARN: 未安装 lynis（E-01 级降级）→ 使用本地只读探针 scans/parse_lynis.py"
fi
python3 "$HERE/parse_lynis.py"
rc=$?
exit $rc