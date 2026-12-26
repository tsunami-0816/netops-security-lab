# 术语表与缩略语

| 术语 | 英文/缩写 | 释义 | 本实训室落点 |
|---|---|---|---|
| 命名空间 | netns | Linux 网络隔离单元，独立网卡/路由/iptables 视图 | `ns-edge`、`ns-office`、`ns-dev`、`ns-guest`（共 4 个） |
| 网桥 | bridge | 二层转发设备；本机用 `br-core` 开 VLAN filtering 降级模拟交换机 | `netlab/netlab.sh` 的 `bridge_up` |
| VLAN 标识 | VID | 802.1Q 标签中的 VLAN 编号（10/20/30） | `bridge vlan show` |
| 端口默认 VLAN | PVID | access 口给未打标帧打的默认 VLAN | `veth-office 10 PVID` 等 |
| 干道口 | trunk | 承载多个 VLAN 带 tag 的端口，本机为 `veth-trunk` 承载 10/20/30 | `config/vlan.md` |
| 网络地址转换 | NAT / MASQUERADE | 出网源地址改写；规则须在 `ns-edge` 自己的 nat 表 POSTROUTING。本机 ns-edge 无对外出口口 → **降级未生效**（`netlab.sh` 打 `NAT: DEGRADED`） | `config/routing.md` |
| 访问控制列表 | ACL | 按源/目的/端口放行或拒绝；本机用 iptables FORWARD 实现 | `config/acl.md`、`fault_inject.sh acl-block` |
| 连接跟踪 | conntrack | 内核记录连接状态，容量 `nf_conntrack_max` | `troubleshoot/08-conn-exhausted.md` |
| 平均恢复时间 | MTTR | 注入→恢复耗时的平均值，单位分钟；字段 `mttr_min` | `data/fault_drills.json` → `avg_mttr_min` |
| 审计策略 | audit policy | 审计开启与留存天数 | `data/audit_policy.conf`（`retention_days=180`） |
| 口令策略 | security policy | 口令最短长度等 | `data/security_policy.conf`（`minlen=12`） |
| 等保定级 | — | 本实训室按二级，S1G1 | `data/materials/01_定级报告.md` |
| 基线核查 | baseline check | 20 条只读探针（L-01~L-10 + O-01~O-10） | `data/baseline_checks.csv` |
| 风险项 | risk item | 由基线 fail 归并的风险条目 | `data/risk_items.xlsx`（22 条：高9 中10 低3） |
| 差距分析 | gap analysis | 对照等保条款的差距项 | `data/gap_analysis.xlsx`（12 项） |
| 证据文件 | evidence | 每项验证的原始输出，落在 `evidence/` | `evidence/index.md` |
| 设计实施映射表 | D-xx | 架构设计条目 → 实现落点 → 验证证据 的对照 | `_设计实施映射表.md` |