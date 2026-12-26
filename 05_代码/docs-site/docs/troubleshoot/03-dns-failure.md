# 排障 03 · DNS 失败

## 现象

IP 能通、域名解析不出；`dig lab.internal` 返回 `SERVFAIL` 或超时；`curl http://lab.internal:8081` 报 `Could not resolve host`。

## 定位命令

```bash
wsl -d Ubuntu-22.04 -u root -- bash -lc "dig @10.10.10.1 lab.internal +time=2 +tries=1"
wsl -d Ubuntu-22.04 -u root -- bash -lc "cat /etc/resolv.conf"
wsl -d Ubuntu-22.04 -u root -- bash -lc "ss -lunp | grep ':53'"          # 本机 53 有没有进程
wsl -d Ubuntu-22.04 -u root -- bash -lc "which dnsmasq || echo dnsmasq-absent"
```

## 根因

- 本实训室 **dnsmasq 未安装**（降级）：53 端口无监听 → 解析必然失败，属已知降级，`health_check.py` 记 `degraded=1`。
- 真实环境常见：`/etc/resolv.conf` 指向错误网关、dnsmasq 配置 `address=/lab.internal/` 缺失、VLAN 间 ACL 拦了 53/udp。

## 恢复

```bash
# 真机（已装 dnsmasq）：
dnsmasq --test -C 05_代码/netlab/dnsmasq/vlan10.conf
dnsmasq -C 05_代码/netlab/dnsmasq/vlan10.conf --pid-file=/tmp/dnsmasq-vlan10.pid
```

本机（未装）：确认配置文件存在即视为通过 → `py -3.11 05_代码/scripts/health_check.py` 看 `degraded=1` 条目。

## 验证

```text
py -3.11 05_代码/scripts/health_check.py → RESULT: PASS health up=6/8 degraded=1 down=1 core_ok=True
```