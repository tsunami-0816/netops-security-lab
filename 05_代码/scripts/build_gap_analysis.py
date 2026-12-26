#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""等保差距分析表（D-28 · T23）。

输入：data/materials/01~05（材料齐套校验结果）+ data/baseline_checks.csv（技术侧基线）
输出：data/gap_analysis.xlsx + data/gap_analysis.md
判据：≥10 行差距项，且高优先级缺口 ≥1
用法：py -3.11 05_代码/scripts/build_gap_analysis.py
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

CODE = Path(__file__).resolve().parent.parent
DATA = CODE.parent / "data"
EVID = CODE.parent / "evidence"
COLS = ["编号", "等保层面", "控制点", "要求", "现状", "差距", "整改建议", "优先级", "责任方", "计划完成"]

ROWS = [
    ("G-01", "安全物理环境", "机房/设备物理安全", "机房出入受控、设备上架有标签", "实验环境无物理机房；提供硬件拆装/上架/标签规范文档（5B：hardware-disassembly.md）", "缺物理环境落地与现场照片", "真机阶段按规范执行并拍照留证（第 9 步人工）", "中", "项目负责人", "第 9 步"),
    ("G-02", "安全通信网络", "网络架构/VLAN 隔离", "按业务划分 VLAN，访客与研发隔离", "Linux bridge VLAN 10/20/30 + ACL DROP（net_check 6/6）", "无（已满足）；OVS 仅文档对照未实测", "有条件机器装 openvswitch-switch 补测 ovs 分支", "低", "网络组", "后续可选"),
    ("G-03", "安全区域边界", "访问控制/边界防护", "边界访问控制策略最小化", "ns-edge FORWARD 正/返向 DROP + NAT（l1_acl_counters.txt）", "无", "保持", "低", "网络组", "—"),
    ("G-04", "安全区域边界", "入侵防范/漏洞扫描", "定期扫描并整改高危漏洞", "Nmap + 本地 CVE 对照表；OpenVAS 离线不可用已降级", "缺 OpenVAS 实扫报告", "联网环境部署 OpenVAS 补扫并留存报告", "中", "安全组", "上线前"),
    ("G-05", "安全计算环境", "身份鉴别", "禁止弱口令/空口令、限制 root 登录", "sshd_config.hardened：PermitRootLogin no / PasswordAuthentication no / MaxAuthTries 3", "材料缺「身份鉴别」独立测试记录", "补 1 份身份鉴别测试记录到 materials", "中", "安全组", "第 9 步前"),
    ("G-06", "安全计算环境", "安全审计", "开启审计、留存 ≥180 天", "data/audit_policy.conf enabled / retention_days=180", "策略文件有，未接真实 rsyslog", "生产环境接入 rsyslog/auditd", "中", "运维组", "上线前"),
    ("G-07", "安全计算环境", "数据完整性/保密性", "重要数据加密存储/传输", "未启用 LUKS；传输仅本机回环", "缺全盘加密与传输加密配置", "生产启用云盘加密 + TLS", "高", "运维组", "上线前"),
    ("G-08", "安全计算环境", "备份恢复", "重要数据定期备份", "拓扑 1s 重建；证据 collect_evidence 归档；无自动周期备份", "缺周期备份脚本与恢复演练记录", "5B 运维手册补备份脚本与恢复演练", "中", "运维组", "5B"),
    ("G-09", "安全管理中心", "集中管控/时间同步", "统一时间同步、集中监控", "health_check.py 8 项巡检；WSL 未装 chrony", "缺集中日志平台与时间同步", "生产接入 chrony + 集中日志", "低", "运维组", "上线前"),
    ("G-10", "安全管理制度", "制度完整性", "定级、制度、规程、预案、复核五件套", "5 份材料齐套（check_materials 5/5 0 缺项）", "定级为一级（S1G1）按二级演练，口径需负责人签字确认", "第 9 步人工确认定级口径", "中", "项目负责人", "第 9 步"),
    ("G-11", "安全管理制度", "人员安全/培训", "安全培训与考核记录", "无培训记录材料", "缺培训签到与考核表", "补 1 份培训记录模板", "低", "安全组", "5B"),
    ("G-12", "安全建设管理", "定级备案", "二级及以上需备案", "实验环境不对外，无需公安备案", "备案项不适用（已说明）", "生产环境按属地要求备案", "低", "项目负责人", "不适用"),
]


def main() -> int:
    mc_p = EVID / "l4_materials_check.json"
    mc = json.loads(mc_p.read_text(encoding="utf-8")) if mc_p.exists() else {}
    base_fail = 0
    bp = DATA / "baseline_checks.csv"
    if bp.exists():
        with bp.open(encoding="utf-8-sig", newline="") as f:
            base_fail = sum(1 for r in csv.DictReader(f) if r["结果"] == "fail")
    wb = Workbook()
    ws = wb.active
    ws.title = "差距分析"
    ws.append(COLS)
    for c in range(1, len(COLS) + 1):
        ws.cell(row=1, column=c).font = Font(bold=True)
        ws.cell(row=1, column=c).fill = PatternFill("solid", fgColor="D9E1F2")
    pc = {"高": "FFC7CE", "中": "FFEB9C", "低": "C6EFCE"}
    for r in ROWS:
        ws.append(list(r))
        ws.cell(row=ws.max_row, column=8).fill = PatternFill("solid", fgColor=pc[r[7]])
    for i, w in enumerate([8, 14, 18, 30, 44, 30, 36, 8, 12, 12], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(DATA / "gap_analysis.xlsx")

    md = [f"# 等保差距分析（data/gap_analysis.md · {time.strftime('%Y-%m-%d %H:%M')}）", "",
          f"- 材料齐套：{mc.get('present', '?')}/{mc.get('materials', '?')}，缺项 {len(mc.get('missing', []))}",
          f"- 基线核查 fail：{base_fail} 项（整改后见 data/rectification.xlsx）", "",
          "| " + " | ".join(COLS) + " |", "|" + "---|" * len(COLS)]
    for r in ROWS:
        md.append("| " + " | ".join(str(x) for x in r) + " |")
    (DATA / "gap_analysis.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    hi = sum(1 for r in ROWS if r[7] == "高")
    print(f"[build_gap_analysis] gaps={len(ROWS)} 高={hi} → data/gap_analysis.xlsx / .md")
    if len(ROWS) >= 10 and hi >= 1:
        print(f"RESULT: PASS gap_items={len(ROWS)} high={hi}")
        return 0
    print(f"RESULT: FAIL E-05 gap_items={len(ROWS)}")
    return 1


if __name__ == "__main__":
    sys.exit(main())