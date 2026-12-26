# 日志时间线切片：nmap_scan

生成于 2026-12-26 02:39:07

## [2026-12-26 02:29:09] evidence/l3_nmap_hosts.txt（13 行，摘 13 行）
```
# Nmap 7.94 scan initiated Sat Dec 26 02:29:07 2026 as: D:\\Nmap\\nmap.exe -Pn -n -sV --version-light --host-timeout 150s -p 2221,2222,8081,3317 -oX D:\\lg\\project\\����������\\projects\\netops-security-lab\\evidence\\l3_nmap_hosts.xml -oN D:\\lg\\project\\����������\\projects\\netops-security-lab\\evidence\\l3_nmap_hosts.txt 127.0.0.1
Nmap scan report for 127.0.0.1
Host is up (0.00088s latency).

PORT     STATE SERVICE    VERSION
2221/tcp open  ssh        OpenSSH 9.6p1 Ubuntu 3ubuntu13.5 (Ubuntu Linux; protocol 2.0)
2222/tcp open  ssh        OpenSSH 9.6p1 Ubuntu 3ubuntu13.5 (Ubuntu Linux; protocol 2.0)
3317/tcp open  mysql      MySQL 8.0.41
8081/tcp open  tcpwrapped
Service Info: OS: Linux; CPE: cpe:/o:linux:linux_kernel

Service detection performed. Please report any incorrect results at https://nmap.org/submit/ .
# Nmap done at Sat Dec 26 02:29:09 2026 -- 1 IP address (1 host up) scanned in 1.55 seconds
```

## [2026-12-26 02:29:09] evidence/l3_nmap_summary.json（48 行，摘 40 行）
```
{
  "ts": "2026-12-26 02:29:09",
  "target": "127.0.0.1",
  "xml": "l3_nmap_hosts.xml",
  "open_count": 4,
  "ports": [
    {
      "host": "127.0.0.1",
      "port": 2221,
      "protocol": "tcp",
      "state": "open",
      "service": "ssh",
      "product": "OpenSSH",
      "version": "9.6p1 Ubuntu 3ubuntu13.5",
      "extrainfo": "Ubuntu Linux; protocol 2.0"
    },
    {
      "host": "127.0.0.1",
      "port": 2222,
      "protocol": "tcp",
      "state": "open",
      "service": "ssh",
      "product": "OpenSSH",
      "version": "9.6p1 Ubuntu 3ubuntu13.5",
      "extrainfo": "Ubuntu Linux; protocol 2.0"
    },
    {
      "host": "127.0.0.1",
      "port": 3317,
      "protocol": "tcp",
      "state": "open",
      "service": "mysql",
      "product": "MySQL",
      "version": "8.0.41",
      "extrainfo": null
    },
    {
      "host": "127.0.0.1",
      "port": 8081,
      "protocol": "tcp",
```

## [2026-12-26 02:29:09] evidence/l3_openvas_skipped.txt（5 行，摘 5 行）
```
# OpenVAS 跳过记录（2026-12-26 02:29:09）
结果：未执行 OpenVAS 扫描（mode=skipped）
原因：本地 docker 无 greenbone/openvas 镜像，离线环境无法从外网拉取（E-09 级）
处置：按评审 P1-02 降级 → 执行 scripts/cve_fallback.py（本地 CVE 对照表），
      产物 evidence/l3_cve_fallback.json，mode=local_cve_fallback，不得称作 OpenVAS 结果。
```

## [2026-12-26 02:29:10] evidence/l3_cve_fallback.json（23 行，摘 23 行）
```
{
  "ts": "2026-12-26 02:29:10",
  "mode": "local_cve_fallback",
  "note": "OpenVAS 不可用（离线无镜像）→ 本地 CVE 对照表匹配；版本来源见 versions_source",
  "versions": {
    "openssh": "OpenSSH_9.6p1 Ubuntu-3ubuntu13.5",
    "mysql": "8.0.41"
  },
  "versions_source": {
    "nmap": {
      "openssh": "9.6p1 Ubuntu 3ubuntu13.5",
      "mysql": "8.0.41"
    },
    "declared": {
      "openssh": "OpenSSH_9.6p1 Ubuntu-3ubuntu13.5",
      "mysql": "8.0.41"
    }
  },
  "total": 0,
  "high": 0,
  "medium": 0,
  "findings": []
}
```

