# 环境准备（五段结构）

## 1. 前置检查

- Windows 侧：`py -3.11 --version` ≥ 3.11.9，`docker version` 客户端可用，`D:\Nmap\nmap.exe` 存在。
- WSL 侧：`wsl -d Ubuntu-22.04 -u root -- id -u` 返回 `0`；`wsl -d Ubuntu-22.04 -u root -- bash -lc "which ip bridge tcpdump iptables ss curl dig"` 全部有输出。
- 磁盘：`df -h /` 可用 ≥ 2 GB（演练 disk-full 用 tmpfs 512k，不占真实盘）。

## 2. 步骤

```bash
# 看清能力（仅探测，不改系统）
py -3.11 05_代码/make.py doctor
wsl -d Ubuntu-22.04 -u root -- bash -lc "bash 05_代码/netlab/ovs_detect.sh"
```

`ovs_detect.sh` 输出 `DATA_PATH=bridge`（无 `ovs-vsctl` → 降级 Linux bridge，落 `evidence/l1_datapath.txt`）。

## 3. 验证

```text
DATA_PATH=bridge  (ovs=absent)
```

WSL 需重建 netns 时：`NETLAB_DP=bridge bash 05_代码/netlab/netlab.sh reset` → 打印 `reset_seconds=0`。

## 4. 常见错误

- `wsl` 报 `Ubuntu-22.04` 不存在：`wsl -l -v` 查实际发行版名后替换命令里的 `-d` 参数。
- PowerShell 里 `&&` 报错：本机是 Windows PowerShell 5.1，用 `;` 或分开两行。
- WSL 内 `ip netns` 丢失：属 WSL 重启后 `/var/run/netns` 清空，执行上一条 reset 即可。

## 5. 回滚

环境准备只做探测与 `netlab.sh reset`，不改系统文件；如需清理：`netlab.sh down`。