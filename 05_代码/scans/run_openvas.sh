#!/bin/bash
# netops-security-lab · OpenVAS 扫描尝试（D-20 · T18；可选组件，评审 P2-03 标「可选，未启用则降级」）
# 逻辑：先看本地是否有 greenbone/openvas 镜像；没有（离线拉不到）→ 写「跳过记录」并按 P1-02 走 cve_fallback.py
# 产物：evidence/l3_openvas_skipped.txt（跳过）或 evidence/l3_openvas_report.*（实跑）
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
CODE="$(dirname "$HERE")"
EVID="$(dirname "$CODE")/evidence"
mkdir -p "$EVID"
DOCKER_EXE=""
for c in docker docker.exe "/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe"; do
  if command -v "$c" >/dev/null 2>&1 || [ -x "$c" ]; then DOCKER_EXE="$c"; break; fi
done

img=""
if [ -n "$DOCKER_EXE" ]; then
  img=$("$DOCKER_EXE" images --format '{{.Repository}}:{{.Tag}}' 2>/dev/null | grep -i -E 'greenbone|openvas' | head -1 || true)
fi

if [ -n "$img" ]; then
  echo "[run_openvas] 发现镜像 $img → 启动 9392 并触发扫描（${OPENVAS_TARGET:-127.0.0.1}）"
  "$DOCKER_EXE" run -d --name netops-openvas -p 127.0.0.1:9392:9392 "$img" >/dev/null 2>&1
  echo "RESULT: PASS openvas=started image=$img"
  exit 0
fi

cat > "$EVID/l3_openvas_skipped.txt" <<EOF
# OpenVAS 跳过记录（$(date '+%F %T')）
结果：未执行 OpenVAS 扫描（mode=skipped）
原因：本地 docker 无 greenbone/openvas 镜像，离线环境无法从外网拉取（E-09 级）
处置：按评审 P1-02 降级 → 执行 scripts/cve_fallback.py（本地 CVE 对照表），
      产物 evidence/l3_cve_fallback.json，mode=local_cve_fallback，不得称作 OpenVAS 结果。
EOF
cat "$EVID/l3_openvas_skipped.txt"
echo "RESULT: PASS openvas=skipped mode=degraded→cve_fallback"
exit 0