# 场景 · DHCP 与 DNS

## 场景说明

每个 VLAN 一个地址池 + 一个本地 DNS 转发；配置文件已落盘 `05_代码/netlab/dnsmasq/vlan10.conf | vlan20.conf | vlan30.conf`。**dnsmasq 未安装**（降级）：本页配置为就绪态，验证走配置文件语法检查 + `net_math_check.py` 的网段计算，health 显示 `degraded=1`。

## 配置命令

```ini
# netlab/dnsmasq/vlan10.conf（其余两个同构，网段分别为 10.10.20.0/24、10.10.30.0/24）
interface=vlan10
dhcp-range=10.10.10.100,10.10.10.200,255.255.255.0,12h
dhcp-option=option:router,10.10.10.1
dhcp-option=option:dns-server,10.10.10.1
address=/lab.internal/10.10.10.1
```

```bash
# 已装 dnsmasq 的机器上这样起（本机未装，供真机复跑）
dnsmasq --test -C 05_代码/netlab/dnsmasq/vlan10.conf
dnsmasq -C 05_代码/netlab/dnsmasq/vlan10.conf --pid-file=/tmp/dnsmasq-vlan10.pid
```

## 验证

```bash
py -3.11 05_代码/netlab/net_math_check.py   # 15/15（含 broadcast / hosts / expect_iface）
py -3.11 05_代码/scripts/health_check.py    # up=6/8 degraded=1 down=1 core_ok=True
```

## 常见错误

- 地址池与网关同段但掩码写错 → `net_math_check.py` 报 broadcast 不一致。
- DNS 解析失败：见 `troubleshoot/03-dns-failure.md`。

## 回滚

```bash
kill $(cat /tmp/dnsmasq-vlan10.pid) 2>/dev/null
```

配置文件只读，不改系统状态，无其他回滚动作。