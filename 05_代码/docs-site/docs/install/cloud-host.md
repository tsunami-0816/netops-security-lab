# 云主机接入（五段结构）

> 本机**没有**真实云账号；`scripts/cloud_host.py` 为本地状态机（6 步），命令与状态流转按主流云主机 API 流程文档化，真机留第 9 步人工。

## 1. 前置检查

- 有云账号与子账号 AK/SK（**不入库、不写死**；本练习只用状态机，不需要真实凭据）。
- 安全组规则清单：仅放行 22 来源为实训室出口 IP；8123 只绑 `127.0.0.1` 或内网。

## 2. 步骤

```bash
py -3.11 05_代码/scripts/cloud_host.py --lifecycle
# 状态链：planned → created → configured → hardened → verified → archived
```

## 3. 验证

```text
cloud_host_lifecycle=6
```

状态写入 `data/cloud_host_state.json`，证据 `evidence/m2_cloud_lifecycle.txt`。

## 4. 常见错误

- 端口不通：安全组未放行 / `iptables -P INPUT DROP` 未放行对应端口（见 `config/acl.md`）。
- 首次登录需改密：默认口令禁止上线，按等保要求 ≥12 位并首登即改。

## 5. 回滚

```bash
py -3.11 05_代码/scripts/cloud_host.py --lifecycle --reset   # 回到 planned
```

真机侧：解绑 EIP → 关停实例 → 保留镜像快照，并在 `data/change_log.csv` 登记回收单号。