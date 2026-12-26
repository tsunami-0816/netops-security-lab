# 主机搭建（五段结构）

## 1. 前置检查

- `docker ps` 无残留 `netops-host1-web` / `netops-host2-db` 同名容器（有则先 `docker compose down`）。
- 端口 2221 / 2222 / 8081 / 3317 空闲（3307 被占，用 3317）。

## 2. 步骤

```bash
cd 05_代码/hosts
docker compose up -d --build
cd ..
py -3.11 05_代码/scripts/check_hosts.py        # 期望 hosts_ok=3/3
py -3.11 05_代码/scripts/win_audit_readonly.ps1  # Windows 只读审计 12 项
py -3.11 05_代码/scripts/cloud_host.py --lifecycle  # 云主机状态机 6 步
py -3.11 05_代码/scans/close_services.sh   # 关闭非必要服务 10 项（WSL 套件）
```

| 容器 | 宿主机端口 → 容器 | 仿真服务 |
|---|---|---|
| netops-host1-web | 2221→22、8081→80 | SSH banner（读 `sshd_config` 的 `# SSHD_VERSION`）、HTTP `Server: lab-web` |
| netops-host2-db | 2222→22、3317→3306 | SSH banner、MySQL 握手（`8.0.36`，加固后 `8.0.41`） |

## 3. 验证

```text
RESULT: PASS hosts_ok=3/3
RESULT: PASS win_audit_readonly=1 items=12
cloud_host_lifecycle=6
RESULT: PASS closed=10/10
```

## 4. 常见错误

- `bind: 3307 already in use`：本机 MySQL 占用 → compose 端口改 `127.0.0.1:3317:3306`，同时改 `input_card.yaml` 与 `check_hosts.py`。
- `win_audit_readonly.ps1` 提示 Get-WindowsOptionalFeature 需要提权 → 已改写为注册表只读查询，不再需要管理员。
- 容器起但 banner 不变：`sshd_config` 在镜像构建期 COPY 进去，改后要 `docker compose up -d --build`。

## 5. 回滚

```bash
cd 05_代码/hosts && docker compose down
cp data/fix_backup/sshd_config.orig hosts/sshd_config
cp data/fix_backup/mock_services.py.orig hosts/mock_services.py
cp data/fix_backup/docker-compose.yml.orig hosts/docker-compose.yml
```