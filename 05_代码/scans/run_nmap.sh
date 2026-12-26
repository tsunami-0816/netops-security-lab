#!/bin/bash
# netops-security-lab · Nmap 端口 + 版本识别（D-19 · T17）
# 用法：bash scans/run_nmap.sh   （WSL 内 root；实际调用 Windows 侧 D:\Nmap\nmap.exe，扫 127.0.0.1 = Windows 回环，Docker 端口映射在 Windows 上）
# 参数：扫描端口 2221,2222,8081,3317（host1 ssh/http、host2 ssh/mysql）
# 产物：evidence/l3_nmap_hosts.xml + evidence/l3_nmap_hosts.txt
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
EVID="$(dirname "$(dirname "$HERE")")/evidence"
mkdir -p "$EVID"
NMAP_EXE="/mnt/d/Nmap/nmap.exe"
PORTS="2221,2222,8081,3317"
OUT_XML="$EVID/l3_nmap_hosts.xml"
OUT_TXT="$EVID/l3_nmap_hosts.txt"
rm -f "$OUT_XML" "$OUT_TXT"

if [ -x "$NMAP_EXE" ]; then
  # 实测：本机 WSL 禁用 Windows interop（/mnt/d/Nmap/nmap.exe 直接执行报 Exec format error）
  # → WSL 内无法直接拉起 nmap.exe；扫描入口改用 Windows 侧：py -3.11 05_代码/scans/parse_nmap.py --scan
  if "$NMAP_EXE" --version >/dev/null 2>&1; then
    WIN_XML=$(wslpath -w "$OUT_XML")
    WIN_TXT=$(wslpath -w "$OUT_TXT")
    echo "[run_nmap] 使用 $NMAP_EXE 扫描 127.0.0.1 端口 $PORTS"
    "$NMAP_EXE" -Pn -n -sV --version-light --host-timeout 150s -p "$PORTS" -oX "$WIN_XML" -oN "$WIN_TXT" 127.0.0.1 > "$EVID/logs/nmap_stdout.txt" 2>&1
    rc=$?
  else
    echo "[run_nmap] WSL 内无法执行 Windows 版 nmap.exe（interop 禁用：Exec format error）"
    echo "[run_nmap] → 请在 Windows 侧执行：py -3.11 05_代码/scans/parse_nmap.py --scan（make.py scan 已走该入口）"
    echo "RESULT: FAIL E-01 nmap_interop_disabled use=parse_nmap.py --scan"
    exit 1
  fi
elif command -v nmap >/dev/null 2>&1; then
  echo "[run_nmap] 使用 WSL 内 nmap"
  nmap -Pn -n -sV --version-light --host-timeout 150s -p "$PORTS" -oX "$OUT_XML" -oN "$OUT_TXT" 127.0.0.1 > "$EVID/logs/nmap_stdout.txt" 2>&1
  rc=$?
else
  echo "[run_nmap] FAIL E-01 找不到 nmap（D:\\Nmap\\nmap.exe 与 WSL nmap 均不可用）"
  echo "RESULT: FAIL E-01 missing=nmap"
  exit 1
fi

if [ -s "$OUT_XML" ]; then
  echo "[run_nmap] rc=$rc xml=$(stat -c%s "$OUT_XML") bytes"
  echo "RESULT: PASS nmap_scan=1"
  exit 0
else
  echo "[run_nmap] FAIL rc=$rc 无 XML 产物，见 evidence/logs/nmap_stdout.txt"
  echo "RESULT: FAIL E-09 nmap_scan=0"
  exit 1
fi