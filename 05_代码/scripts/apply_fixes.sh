#!/bin/bash
# netops-security-lab · 5 条 P0 整改（D-24 · T21）
# 用法（WSL 内 root）：
#   bash scripts/apply_fixes.sh            执行整改（幂等；每项「执行后校验」，任一失败 → 记 fail、不写 5/5、退出 1）
#   bash scripts/apply_fixes.sh --status   查看当前整改状态（不需要 root）
#   bash scripts/apply_fixes.sh --rollback 回滚（恢复备份文件、删加固文件、恢复 iptables 默认策略）
# 整改项：
#   F-01 SSH 版本升级到 OpenSSH 9.6p1（改写 sshd_config 的 # SSHD_VERSION，容器重启后 banner 生效）
#   F-02 sshd_config 加固（PermitRootLogin no / PasswordAuthentication no / PermitEmptyPasswords no / MaxAuthTries 3 / X11Forwarding no）
#   F-03 关闭非必要服务（scans/close_services.sh）
#   F-04 落审计策略 + 口令策略；实验端口改 127.0.0.1 回环；web Server 头去版本；MySQL 基线 8.0.41
#   F-05 防火墙 INPUT 默认 DROP（放行 lo 与 ESTABLISHED）
# 副作用：会修改 hosts/docker-compose.yml、hosts/mock_services.py、hosts/sshd_config（先备份到 data/fix_backup/）
#        改完需在 Windows 侧重跑 `docker compose -f hosts/docker-compose.yml up -d --build` 生效。
# 退出码：0=5/5 全过；1=任一项校验失败（E-05）或非 root（E-02）
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
CODE="$(dirname "$HERE")"
PROJ="$(dirname "$CODE")"
DATA="$PROJ/data"; BAK="$DATA/fix_backup"; EV="$PROJ/evidence"
mkdir -p "$BAK" "$EV"

python3 - "$DATA/fix_state.json" "${1:-}" <<'PY'
import json, os, sys
p, mode = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
if mode == "--status":
    print(json.dumps(json.load(open(p, encoding="utf-8")), ensure_ascii=False, indent=2) if os.path.exists(p) else "未整改")
    sys.exit(9)
PY
if [ "${1:-}" = "--status" ]; then exit 0; fi

# ---------- root 检测（E-02）：iptables/文件改写都需要 root ----------
if [ "$(id -u)" != "0" ]; then
  echo "[apply_fixes] ERROR E-02 需要 root：wsl -d Ubuntu-22.04 -u root -- bash scripts/apply_fixes.sh $*"
  echo "RESULT: FAIL E-02 need_root"
  exit 1
fi

if [ "${1:-}" = "--rollback" ]; then
  for f in sshd_config docker-compose.yml mock_services.py; do
    [ -f "$BAK/$f.orig" ] && cp -f "$BAK/$f.orig" "$CODE/hosts/$f"
  done
  rm -f "$CODE/hosts/sshd_config.hardened" "$DATA/audit_policy.conf" "$DATA/security_policy.conf" "$DATA/fix_state.json"
  iptables -P INPUT ACCEPT 2>/dev/null || true
  echo "[apply_fixes] rollback 完成（需重跑 docker compose up -d --build 让容器回退）"
  echo "RESULT: PASS rollback=1"
  exit 0
fi

APPLIED=""; FAILED=""
mark_ok()  { APPLIED="$APPLIED $1"; echo "[apply_fixes] $1 OK${2:+（$2）}"; }
mark_bad() { FAILED="$FAILED $1"; echo "[apply_fixes] $1 FAIL（$2）"; }

# ---------- 备份（幂等：只在没有备份时建） ----------
for f in sshd_config docker-compose.yml mock_services.py; do
  [ -f "$BAK/$f.orig" ] || cp "$CODE/hosts/$f" "$BAK/$f.orig"
done

# ---------- F-01 / F-02：sshd 版本 + 加固 ----------
sed -e 's/^# SSHD_VERSION .*/# SSHD_VERSION OpenSSH_9.6p1 Ubuntu-3ubuntu13.5/' \
    -e 's/^PermitRootLogin .*/PermitRootLogin no/' \
    -e 's/^PasswordAuthentication .*/PasswordAuthentication no/' \
    -e 's/^PermitEmptyPasswords .*/PermitEmptyPasswords no/' \
    -e 's/^MaxAuthTries .*/MaxAuthTries 3/' \
    -e 's/^X11Forwarding .*/X11Forwarding no/' \
    "$BAK/sshd_config.orig" > "$CODE/hosts/sshd_config.hardened"
cp -f "$CODE/hosts/sshd_config.hardened" "$CODE/hosts/sshd_config"
# 执行后校验（F-01）
if grep -q '^# SSHD_VERSION OpenSSH_9\.6p1' "$CODE/hosts/sshd_config"; then
  mark_ok F-01 "sshd_config # SSHD_VERSION = OpenSSH_9.6p1"
else
  mark_bad F-01 "sshd_config 的 # SSHD_VERSION 未写成 OpenSSH_9.6p1"
fi
# 执行后校验（F-02）
f02=1
for kv in "PermitRootLogin no" "PasswordAuthentication no" "PermitEmptyPasswords no" "MaxAuthTries 3" "X11Forwarding no"; do
  grep -qx "$kv" "$CODE/hosts/sshd_config" || { f02=0; echo "[apply_fixes] F-02 缺：$kv"; }
done
if [ "$f02" = 1 ]; then mark_ok F-02 "5 项加固参数均已落盘"; else mark_bad F-02 "sshd_config 加固参数缺失"; fi

# ---------- F-03：关闭非必要服务（不吞错：看 rc + RESULT 行） ----------
bash "$CODE/scans/close_services.sh" > "$EV/logs/apply_fixes_close_services.txt" 2>&1; cs_rc=$?
if [ "$cs_rc" -eq 0 ] && grep -q '^RESULT: PASS closed=' "$EV/logs/apply_fixes_close_services.txt"; then
  mark_ok F-03 "$(grep '^RESULT: PASS closed=' "$EV/logs/apply_fixes_close_services.txt" | tail -1)"
else
  mark_bad F-03 "close_services rc=$cs_rc（见 evidence/logs/apply_fixes_close_services.txt）"
fi

# ---------- F-04：策略文件 + 端口回环 + web 头 + MySQL 版本 ----------
cat > "$DATA/audit_policy.conf" <<'EOF'
# netops-security-lab 审计策略（F-04）
enabled=true
log_sources=auth,sshd,iptables,firewalld
retention_days=180
append_only=true
offsite_copy=true
EOF
cat > "$DATA/security_policy.conf" <<'EOF'
# netops-security-lab 口令策略（F-04）
minlen=12
complexity=upper,lower,digit,symbol
history=5
max_age_days=90
lock_after_failures=5
EOF
sed -i -E 's/"([0-9]+):([0-9]+)"/"127.0.0.1:\1:\2"/' "$CODE/hosts/docker-compose.yml"
sed -i 's/Server: lab-web\/1.0/Server: lab-web/' "$CODE/hosts/mock_services.py"
sed -i 's/8\.0\.36/8.0.41/' "$CODE/hosts/mock_services.py"
# 执行后校验（F-04）：逐项 grep，不用 echo 声称完成
f04=1
grep -q '^enabled=true' "$DATA/audit_policy.conf" 2>/dev/null || { f04=0; echo "[apply_fixes] F-04 缺：audit_policy.conf enabled=true"; }
grep -q '^minlen=12' "$DATA/security_policy.conf" 2>/dev/null || { f04=0; echo "[apply_fixes] F-04 缺：security_policy.conf minlen=12"; }
unprefixed="$(grep -Ec '"[0-9]+:[0-9]+"' "$CODE/hosts/docker-compose.yml")"
localports="$(grep -Ec '"127\.0\.0\.1:[0-9]+:[0-9]+"' "$CODE/hosts/docker-compose.yml")"
[ "$unprefixed" = "0" ] || { f04=0; echo "[apply_fixes] F-04 compose 仍有未加 127.0.0.1 前缀的端口映射（$unprefixed 条）"; }
[ "$localports" -ge 4 ] || { f04=0; echo "[apply_fixes] F-04 compose 回环端口映射只有 $localports 条（应 ≥4）"; }
grep -q 'Server: lab-web$' "$CODE/hosts/mock_services.py" || grep -q 'Server: lab-web\\r' "$CODE/hosts/mock_services.py" || { f04=0; echo "[apply_fixes] F-04 mock_services.py 未把 Server 头改为 lab-web"; }
if grep -q 'lab-web/' "$CODE/hosts/mock_services.py"; then f04=0; echo "[apply_fixes] F-04 mock_services.py 仍含带版本号的 Server 头 lab-web/"; fi
grep -q '8\.0\.41' "$CODE/hosts/mock_services.py" || { f04=0; echo "[apply_fixes] F-04 mock_services.py 未把 MySQL 版本改为 8.0.41"; }
if grep -q '8\.0\.36' "$CODE/hosts/mock_services.py"; then f04=0; echo "[apply_fixes] F-04 mock_services.py 仍含旧版本 8.0.36"; fi
if [ "$f04" = 1 ]; then mark_ok F-04 "策略文件/端口回环/Server 头/MySQL 8.0.41 均已校验"; else mark_bad F-04 "F-04 校验未过（见上面缺项）"; fi

# ---------- F-05：防火墙 INPUT 默认 DROP（执行后校验策略与两条放行规则） ----------
iptables -P INPUT DROP 2>/dev/null; ip_rc=$?
iptables -C INPUT -i lo -j ACCEPT >/dev/null 2>&1 || iptables -I INPUT 1 -i lo -j ACCEPT
iptables -C INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT >/dev/null 2>&1 \
  || iptables -I INPUT 2 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
in_pol="$(iptables -S INPUT 2>/dev/null | head -1)"
in_lo="$(iptables -S INPUT 2>/dev/null | grep -c -- '-i lo -j ACCEPT')"
# iptables -S 会把 --ctstate 的取值按字母序归一化（ESTABLISHED,RELATED → RELATED,ESTABLISHED）→ 两个词都查，不依赖顺序
in_est="$(iptables -S INPUT 2>/dev/null | grep -- '-j ACCEPT' | grep 'conntrack' | grep 'ESTABLISHED' | grep -c 'RELATED')"
if [ "$in_pol" = "-P INPUT DROP" ] && [ "$in_lo" -ge 1 ] && [ "$in_est" -ge 1 ]; then
  mark_ok F-05 "iptables -S INPUT：$in_pol；lo 放行 $in_lo 条；ESTABLISHED 放行 $in_est 条"
else
  mark_bad F-05 "策略/放行规则校验未过：policy='$in_pol' lo=$in_lo est=$in_est (iptables -P rc=$ip_rc)"
fi

# ---------- 落 fix_state.json（只写真正校验通过的项；失败项写 failed） ----------
n_ok=$(echo $APPLIED | wc -w | tr -d ' ')
n_bad=$(echo $FAILED | wc -w | tr -d ' ')
APPLIED_ENV="$APPLIED" FAILED_ENV="$FAILED" OK_COUNT="$n_ok" python3 - "$DATA/fix_state.json" <<'PY'
import json, os, sys, time
applied = os.environ["APPLIED_ENV"].split()
failed = os.environ["FAILED_ENV"].split()
doc = {"applied": applied, "failed": failed, "ok": os.environ["OK_COUNT"] == "5",
       "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
       "note": "由 scripts/apply_fixes.sh 写入：applied 仅含执行后校验通过的项；回滚用 --rollback"}
json.dump(doc, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY

if [ "$n_bad" -eq 0 ] && [ "$n_ok" -eq 5 ]; then
  echo "RESULT: PASS apply_fixes=5/5"
  exit 0
fi
echo "[apply_fixes] 回滚：bash scripts/apply_fixes.sh --rollback"
echo "RESULT: FAIL E-05 apply_fixes=$n_ok/5 failed=$(echo $FAILED | tr ' ' ',')"
exit 1