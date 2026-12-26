# Windows Server 2019 差异说明（五段结构）

> **诚实边界**：本机是 Windows 11 Home 10.0.26300，**没有** Windows Server 2019 实机或虚拟机。本页是「文档化 + 只读核查脚本」交付：在 Windows 11 上把只读审计跑通（12 项），Server 2019 的差异按已查资料标注为「待在真机复跑（第 9 步人工）」。

## 1. 前置检查

- 只能做**只读**核查：`05_代码/scripts/win_audit_readonly.ps1` 不改注册表、不改服务、不装功能。
- SMBv1 状态用注册表只读查询（`HKLM:\SYSTEM\CurrentControlSet\Services\LanmanServer\Parameters` 的 `SMB1`），不调用需要提权的 `Get-WindowsOptionalFeature`。

## 2. 步骤

```powershell
& 05_代码\scripts\win_audit_readonly.ps1
```

## 3. 验证

```text
RESULT: PASS win_audit_readonly=1 items=12
```

输出 12 项：OS 版本/补丁、SMBv1、防火墙三档、RDP NLA、自动更新、密码策略、审计策略、共享、管理员账户数、UAC、WinRM、Defender 实时保护。

## 4. 常见错误

- PowerShell 解析中文引号报错：脚本内已统一为英文引号 + UTF-8 无 BOM。
- 非管理员窗口报权限不足：脚本已剔除提权命令，普通窗口即可。

## 5. 回滚

只读脚本无写入；无回滚动作。发现项按 `data/risk_items.xlsx` 逐条整改，Windows 侧整改留第 9 步人工。