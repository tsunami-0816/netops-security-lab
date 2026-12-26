# 第 5.5 步 独立代码 Review 报告（R2 复核）

- reviewer 上下文：Trae 新对话（未参与 5A/5B 编写）
结论：🟢 通过
- 审查范围：`05_代码/`（netlab/{netlab.sh,net_check.py,fault_inject.sh}、scripts/{apply_fixes.sh,check_site.py,health_check.py}、hosts/、scans/、tests/、README.md、docs-site/docs + docs-site/site）+ `_设计实施映射表.md`（48 行）+ `_问题台账.md` + `evidence/`、`data/` + `04_任务拆解与开发规范.md`（风险级别列）
- approved_commit：N/A（无独立 git 仓库）
- 审查日期：2026-12-26
- 审查口径：`prompts/step05_5_代码独立review.md`（三层审查 + 映射表 P0 抽查 + 测试有效性 G6）；本轮为 R1（🔴 需返工）后返修（A-1~A-4 / B-1~B-5）的 R2 复核
- 审查方式：独立上下文，只读核对源码/证据 + 亲自复跑（不引用实施者的「已完成 / 已验证」自评）；未改任何产品代码，只写本报告（`_设计实施映射表.md` 本轮无需降级，未改）

---

## 一、R1 P1×4（A-1~A-4 / B-1~B-5）逐条复核

| 项 | 复核证据（文件:行号 / 命令输出） | 结论 |
|---|---|---|
| **A-1（R-01）NAT 落点** | `netlab/netlab.sh:126-139`：NAT 段改为 `ip netns exec ns-edge` 内先取 `ip route show default` 出口口，有出口口才写 `MASQUERADE`（:132-136），否则 :138 打 `WARN: NAT: DEGRADED … 不阻断 L1`；宿主 netns 规则已删（:180 注释 + 只读实测 `wsl … iptables -t nat -S POSTROUTING` → 仅 `-P POSTROUTING ACCEPT`，无残留 MASQUERADE）；`evidence/l1_edge_routes.txt` 实为 3 条直连路由（10.10.10/20/30.0/24，无 default）；README §5 第 1 行（README.md:77）、`docs/config/routing.md:5,26`、`docs/reference/glossary.md:10`、`config/index.md:8` 已同步降级口径；注释 :126-129 已改为正确说法 | **已修**（走降级分支，与异常分支「无外网网卡→WARN 不阻断 L1」一致） |
| **A-2（R-02/Q-001）apply_fixes 防伪绿** | `scripts/apply_fixes.sh:33-37` root 检测（非 0 → `RESULT: FAIL E-02 need_root` 退出 1）；`F-01` :69-73 `grep` 校验 `# SSHD_VERSION OpenSSH_9.6p1`；`F-02` :75-79 逐参数 `grep -qx`；`F-03` :82-87 取消 `\|\| true`，改为看 `cs_rc==0` 且输出含 `RESULT: PASS closed=`；`F-04` :110-121 逐项 grep（无 `\|\| true`，校验未加前缀=0、回环端口≥4、`lab-web/` 已消失、旧版本 8.0.36 已消失）；`F-05` :124-136 校验 `-P INPUT DROP` + lo/ESTABLISHED 放行条数；:139-156 只把校验通过项写入 `fix_state.json`，`n_bad>0 或 n_ok≠5` → `RESULT: FAIL E-05 …` 退出 1 | **已修**（独立复核：`bash -n` 语法 OK；`--status` rc=0 只读；`data/fix_state.json` = `applied:[F-01..F-05], failed:[], ok:true`；`evidence/logs/apply_fixes.txt` 5 项 OK + `RESULT: PASS apply_fixes=5/5`；`evidence/l3_recheck_before_after.md` fail 17→3（3 项接受风险、0 未通过）） |
| **A-3（R-02/R-11/Q-005）fault_inject** | `netlab/fault_inject.sh:21-25` root 检测（E-02 退出 1）；4 类重复注入检测：:37-39（vlan-mismatch）、:61-63（acl-block）、:87-89（route-loop）、:122-124（disk-full）；route-loop 注入改为 ns-edge↔ns-dev 互指 10.10.99.0/24 + ns-dev `ip_forward=1`（:91-94），判定合并为一行 `rc≠0 && grep 'Time to live exceeded'`（:100-104）；disk-full `--fix` :137-148 校验「已非挂载点 + 写入探针 rc=0」；route-loop `--fix` :113-117 校验残留路由为空 + ip_forward=0 | **已修**（独立复核：`bash -n` OK；未知 case `bad-case` 与 `--fix bad-case` 均 `RESULT: FAIL E-06` 且非 0 退出；`evidence/l6_route-loop_inject.txt` 含 `From 10.10.20.10 icmp_seq=1 Time to live exceeded` + `判定通过：rc=1 且输出含 'Time to live exceeded'`；`l6_route-loop_fix.txt` 含 `ns-dev ip_forward=0`；`l6_disk-full_fix.txt` 含卸载后写探针 rc=0；只读实测 `/mnt/netlab_disk` 已 NOT_MOUNTED 且目录为空；`data/fault_drills.json` 4 例 `fix_ok=true`；**新发现一处重复注入分支副作用，见「新增发现 N-1」，P2 不阻塞**） |
| **A-4（R-04/R-06/Q-002）ACL 证据与断言** | `netlab/net_check.py:84-115` probe 三分（reachable/timeout/refused）；:196-199 禁止类必须 `state=="timeout"`（A4 ping rc=1→timeout；A5 需 rc=124；A6 需 curl rc=28）；:136-167 `snapshot_acl_counters()` 用 `iptables -L FORWARD -v -n -x` 抓 ns-edge 计数并覆盖写 `evidence/l1_acl_counters.txt`，:234-237 计数 0 → `RESULT: FAIL E-05 acl_drop_counters=0(<1)`；`netlab.sh:152` up 时另存 `l1_acl_counters_before.txt` | **已修**（`evidence/l1_acl_counters.txt`：6 条规则齐全，`-i vlan30 -o vlan20 -j DROP` pkts=**14**（before 快照全 0）；`evidence/l1_connectivity_BEFORE.json`：connectivity 6/6、A4 `state=timeout blocked_by=timeout(DROP)`、A5 `rc=124(timeout)`、A6 `curl_rc=28(timeout)`、`acl_counters.hit=true`、`rules_complete=true`） |
| **B-1 全站命名对齐** | `grep -n "ns-core\|br0" docs-site/docs` → 仅 `config/index.md:23-24` 两句**否定说明**（「没有 ns-core」「不是 br0 / br-lab」），无漂移残留；`docs-site/site` 同步（`config/index.html:47` 同两行）；`config/{index,vlan,routing,acl}.md` 均按 `br-core` / 4 个真实 netns 书写 | **已修** |
| **B-2 `config/acl.md` 重写** | `docs/config/acl.md:7-9` 写 policy ACCEPT + 6 条显式规则（与 `netlab.sh:145-150` 逐条一致：vlan30↔vlan20 DROP、vlan10↔20/30 ACCEPT）；:15-29 配置命令 `-C \|\| -A` 与脚本 `add_rule` 同构；:33-42 验证段改为看 `acl_drop_pkts=N（N≥1）` 与 `l1_acl_counters.txt` pkts≥1；:44-55 回滚段逐条 `-D` 与脚本规则一一对应 | **已修** |
| **B-3 `troubleshoot/02` + drill 页** | `docs/troubleshoot/02-route-loop.md:12-15` 命令全部可执行（`ip netns exec ns-edge|ns-dev …`，无 ns-core）；:20 根因=ns-edge↔ns-dev 互指 10.10.99.0/24 + ns-dev ip_forward=1，与 `fault_inject.sh:91-94` 注入一致；:28 恢复命令写法 `--fix route-loop` 正确；`docs/ops/drill/route-loop.md:6-11` 现象/根因/恢复/口径（mttr_min 注明为 `--fix` 命令耗时）与实测一致，错别字已改 | **已修** |
| **B-4 `check_site.py` 词表 + 版本对照** | `scripts/check_site.py:26-27` 关键词 `br-core`（无 br0）；:30-53 `version_check()` 三向对照（changelog 版本号 / csv 的 CHG-XX 全部出现在 changelog / changelog 表格条目行数 == csv 数据行数）；:83 `ok = hit==10 and ver_ok` | **已修**（独立复跑 `pytest -q` 内 `test_site.py` 通过；`evidence/l5_search_hit.json`：docs=31、hit=10/10、missed=[]、version=v1.0.0、version_aligned=True、`version_detail={csv_rows:8, changelog_version:v1.0.0, missing_in_changelog:[], changelog_entry_rows:8, ok:true}`） |
| **B-5 README / 计数对齐** | `05_代码/README.md:17-18` 架构图改为 NAT 降级 + FORWARD 6 条；:36 `tests/ pytest 31 条（7/5/6/4/4/5）`；:39 `docs-site/ 已建 31 篇 + site/`；:56-58 一键命令含 docs 与 pytest 31 条；:77-88 §5 新增 NAT 降级 / MTTR 口径行；:90-92 §6「5B 已完成」 | **已修**（`make.py --list` rc=0，23 targets；`evidence/index.md` 生成于 15:27:31，files=55；`data/change_log.csv` 8 行与 `docs/changelog.md` CHG-01~CHG-08 对齐） |

> R1 的 4 个 P1（含 Q-001/Q-004/Q-006/Q-007）与 5 项 B 返修 **全部闭环**。

---

## 二、独立复跑记录（本轮 reviewer 亲自执行）

| 命令（cwd） | 原始结果 |
|---|---|
| `py -3.11 -m pytest -q projects/netops-security-lab/05_代码/tests`（cwd=`D:\lg\project\工作流测试`） | `31 passed in 20.37s`，**rc=0**（原始输出见文末） |
| `py -3.11 make.py --list`（cwd=`05_代码`） | 打印 23 个 target（含 up/down/check/math/scan/health/test/index/drill/docs），rc=0 |
| `py -3.11 scripts/design_impl_check.py <项目> --stage 4` | `条目 48：✅ 1 / ⚠️ 0 / ❌ 0 / ✂️ 0 / ⏳ 47` → `✅ 通过：本阶段无阻塞项`，rc=0 |
| `py -3.11 scripts/design_impl_check.py <项目> --stage 6` | `条目 48：✅ 31 / ⚠️ 1 / ❌ 0 / ✂️ 0 / ⏳ 16` → `✅ 通过：本阶段无阻塞项`，rc=0 |
| `wsl -d Ubuntu-22.04 -u root -- bash -lc "cd …/05_代码 && bash -n scripts/apply_fixes.sh; bash -n netlab/fault_inject.sh; bash -n netlab/netlab.sh"` | 三份脚本 `bash -n` 均通过（SYNTAX_OK ×3） |
| `wsl … bash netlab/fault_inject.sh bad-case` / `--fix bad-case` | 均输出 `RESULT: FAIL E-06 unknown_case=…` 且退出码非 0 |
| `wsl … bash scripts/apply_fixes.sh --status` | 只读打印 `fix_state.json`（applied F-01..F-05 / failed [] / ok true），rc=0，无写盘 |
| `wsl … ip netns list \| wc -l` | `0`（WSL distro 重启后 netns 句柄丢失，README §5 已登记边界）；`iptables -t nat -S POSTROUTING` → 仅 `-P POSTROUTING ACCEPT`（宿主无残留 MASQUERADE）；`mountpoint -q /mnt/netlab_disk` → NOT_MOUNTED |
| 只读比对：当前项目文件 vs 任务快照 manifest（250 个文件 sha256） | 复跑 pytest 后仅 `evidence/l5_search_hit.json`（`checked_at`）与 `evidence/l5_site_build.txt`（`built_at`）两个**时间戳字段**被重写，其余字段逐字节一致；复核后已还原为快照版（未改任何产品代码/文档） |

> 说明：WSL 当前没有 netns（`ip netns list` 为空），且 `netlab.sh reset` / `net_check.py` 会改写 `allow_write` 之外的 evidence 文件，本轮**不重跑** L1 现场命令；改为「读源码 + 核对 evidence 原始落盘 + 只读 WSL 现场探测」取证（A-1~A-4 的代码路径与证据均已逐条核对）。

---

## 第一层 需求正确性（映射表 P0 行抽查）

通读 48 行（D-01~D-48），重点抽查 P0 行 30 行（D-01~D-07、D-12~D-14、D-17~D-24、D-26~D-36、D-39~D-48），**降级 0 行**（本轮未改映射表）。

| 编号 | 核实方式（文件:行号 / 命令） | 结论 |
|---|---|---|
| D-01 拓扑 | `netlab.sh:94-98`（4 netns + 4 veth 对）、`:38-69`（bridge VLAN 10/20/30 逐口 PVID/trunk）；`net_check.py:128-133` netns 就绪判定 | ✅ 维持 |
| D-02 三命令 | `make.py --list` 含 net-up/net-down/net-reset（rc=0）；`test_docs_cmds.py::test_make_list_targets`/`test_make_unknown_target_e06` 通过；`evidence/l1_reset_timing.json` 存在（72 B） | ✅ 维持 |
| D-03 VLAN 端口 | `netlab.sh:49-67`（`vlan_filtering 1 vlan_default_pvid 0`、del vid 1 → pvid、trunk 逐 vid 添加）；`evidence/logs/wsl_capture2.txt` | ✅ 维持 |
| D-04 路由+NAT | `netlab.sh:124` ip_forward=1；:130 `l1_edge_routes.txt` 实测 3 条直连路由；:132-139 无默认路由 → `WARN: NAT: DEGRADED`，不写无效规则（符合本行异常分支「无外网网卡→NAT 规则降级跳过并回显 WARN」）；宿主 netns nat 表已清 | ✅ 维持（**口径限定**：异常分支已验证；MASQUERADE 正向路径因环境无出口未实测，README §5 已登记） |
| D-05 ACL | `netlab.sh:141-152` 6 条 `-C\|\|-A` 幂等规则；`evidence/l1_acl_counters.txt` DROP pkts=14（before 全 0）；`net_check.py:196-199,234-239` 计数 0 → E-05 退出 1 | ✅ 维持 |
| D-06 dnsmasq | `netlab/dnsmasq/vlan{10,20,30}.conf` 存在；`evidence/health.json` dnsmasq_x3=DEGRADED（未装） | ⚠️ 维持（已登记降级） |
| D-07 6 断言 | `net_check.py:118-125` 6 条；`evidence/l1_connectivity_BEFORE.json` 6/6、A4 timeout、A5 rc=124、A6 curl 28；`test_net_isolation.py` 7 条通过 | ✅ 维持 |
| D-12/D-13 主机 | `test_hosts.py` 4 条通过（compose 4 个 127.0.0.1 端口映射、sshd_config 5 项加固 + 9.6p1）；`evidence/m2_hosts.json` hosts_ok=3 | ✅ 维持（MOCK 口径已在 README §5 披露） |
| D-14 host3 | `evidence/m2_ssh_wsl.txt` 存在；check_hosts 3/3（降级通道已登记） | ✅ 维持 |
| D-17 硬件文档 | `docs/install/hardware-disassembly.md` 存在且在 mkdocs nav（`test_site.py::test_nav_has_31_pages` 通过） | ✅ 维持 |
| D-18 关服务 | `data/`/`evidence/l2_closed_services.json` 存在；`evidence/logs/apply_fixes_close_services.txt` 含 `RESULT: PASS closed=10/10` | ✅ 维持 |
| D-19/D-20/D-21/D-22/D-23 | `evidence/l3_nmap_hosts.xml`、`l3_cve_fallback.json`、`l3_lynis_degraded.txt`、`l3_oscap_degraded.txt`、`data/risk_items.xlsx`（`test_materials.py::test_risk_items_fields_and_levels` 过：8 字段、≥12 行、三级齐） | ✅ 维持 |
| D-24 整改复核 | `apply_fixes.sh:33-156` root 检测 + 逐项校验 + 失败不伪写；`data/fix_state.json` ok=true；`evidence/logs/apply_fixes.txt` 5/5；`evidence/l3_recheck_before_after.md` fail 17→3（接受风险 3、未通过 0）；`rectification.xlsx` 20 行 0 未通过（`test_rectification_workbook_two_sheets` 过） | ✅ 维持 |
| D-26~D-31 等保材料 | `test_materials.py` 6 条通过（5 份材料 >500B、check 5/5、gap ≥10、xlsx 真实字段、rectification 20 行、baseline 20 行 fail≥10）；`data/materials/01~05` 存在 | ✅ 维持 |
| D-32/D-33/D-34/D-35/D-36 | config 4 篇/排障 8 篇/巡检 5 篇/reference 4 篇存在（nav 31 条校验通过）；B-1~B-3 对齐已复核（见第一节） | ✅ 维持 |
| D-39 检索 | `check_site.py:26-53`；`evidence/l5_search_hit.json` 10/10 + version_aligned=True | ✅ 维持 |
| D-40 演练脚本 | `fault_inject.sh:21-25,37-39,61-63,87-89,99-104,122-124,137-148`；`l6_*` 8 个证据文件存在；`fault_drills.json` 4 例 fix_ok=true | ✅ 维持（重复注入分支副作用见 N-1，P2） |
| D-41 演练记录 | `data/fault_drills.json` 4 例 avg_mttr_min=0.0；`docs/ops/drill/*.md` 4 篇；README §5 已写明 mttr 口径 | ✅ 维持 |
| D-42 台账 | `data/change_log.csv` 8 行 8 列；`docs/changelog.md` v1.0.0 + CHG-01~08；`check_site.version_check()` 三向对照 ok=true | ✅ 维持 |
| D-43 一键入口 | `make.py --list` rc=0（23 targets）；`tests/test_docs_cmds.py` 4 条通过 | ✅ 维持 |
| D-44 健康检查 | `health_check.py:95-106` 判据 `core_ok and up>=6`；`evidence/health.json` up=6/8 degraded=1 down=1 core_ok=true | ✅ 维持（**口径差**见「误报与已确认不修」第 2 条，第 6 步重跑复核） |
| D-45 pytest | 本轮实跑 31 passed rc=0（7+5+6+4+4+5=31）；**但 `test_docs_cmds.py:34` 死断言仍在（Q-003，第 8 步）** | ✅ 维持（数量达标；G6 质量项见下） |
| D-46 README | `README.md:16-18,36,39,56-58,77-92` 已与实现同步 | ✅ 维持 |
| D-47 证据归档 | `evidence/index.md` 生成于 15:27:31、files=55、缺证 2 项如实列 ❌ | ✅ 维持 |
| D-48 依赖安装 | `netlab/install_deps.sh` 存在（R1 已核） | ✅ 维持 |

「设计里写了、映射表漏了」：48 行与 D-01~D-48 对齐，`test_mapping_table_48_rows` 校验 48 个 D 编号通过，无漏行/重号。

## 第二层 系统一致性

| 检查项 | 证据 | 结论 |
|---|---|---|
| 代码 ↔ 配置手册 | `config/acl.md:7-28` vs `netlab.sh:141-150`（6 条规则/顺序/policy 完全一致）；`config/index.md:15-24` vs `netlab.sh:16-19,94-123`（br-core / 4 netns / PVID 10/20/30 / 网关 .1）；`config/routing.md:13-26` vs `netlab.sh:124-139`（ip_forward、无默认路由→降级）；`config/vlan.md:10-27` vs `netlab.sh:49-67`（`vlan_default_pvid 0`、先 del vid 1、trunk 逐 vid） | ✅ 一致 |
| 代码 ↔ 排障手册 | `troubleshoot/02-route-loop.md:12-15,20,28` vs `fault_inject.sh:91-94,100-104,107-117` | ✅ 一致 |
| 代码 ↔ README | README.md:17-18（NAT 降级 + FORWARD 6 条）、:36（pytest 31）、:39（docs-site 已建）、:77-88（§5 降级/口径） | ✅ 一致 |
| 命名漂移 | `grep ns-core\|br0` docs → 仅 `config/index.md:23-24` 否定说明；代码/脚本/文档统一 `br-core`、4 netns、`vlan10/20/30`、路径 `05_代码/netlab/…` 正确 | ✅ 无漂移 |
| 版本对齐 | `check_site.version_check()` 三向（版本号 + CHG 全覆盖 + 条目数 8==8），`evidence/l5_search_hit.json` version_detail.ok=true | ✅ |
| 权限/错误码 | root 检测三脚本齐（`netlab.sh:25`、`apply_fixes.sh:33-37`、`fault_inject.sh:21-25`）；E-02 退出 1；E-06 未知 case/未知 target 已复核（fault_inject bad-case 非 0 退出；make.py no_such_target → E-06 rc=1 测试过） | ✅ |
| 幂等 | `netlab.sh:84-87` up 已存在直接返回、ACL `-C\|\|-A`、`apply_fixes.sh:55-57` 备份 `[ -f orig ] \|\| cp`、4 类重复注入检测齐（副作用见 N-1） | ✅（N-1 不破坏幂等语义） |
| 前后端字段/契约 | 非 HTTP 项目，无 06.5 契约（架构已定性） | 不适用 |

## 第三层 回归

| 受影响模块 | 验证方式 | 结论 |
|---|---|---|
| 5A 模块（netlab / apply_fixes / fault_inject / net_check） | 返修只改上述 4 文件 + README/实现文档；本轮复跑 `bash -n` ×3、fault_inject E-06 分支、apply_fixes --status；`test_hosts.py` 仍过（sshd_config 5 项加固 + 9.6p1 未被破坏） | ✅ 未破坏既有行为 |
| 5B 模块（docs-site / site_build / check_site） | `test_site.py` 5 条复跑通过：nav 31 篇、构建 31/31、检索 10/10 + version_aligned=True、changelog 对齐、降级声明标记 | ✅ |
| 全量单测回归 | `py -3.11 -m pytest -q 05_代码/tests` → 31 passed rc=0 | ✅ 全绿 |
| 设计→实施映射结构 | `design_impl_check --stage 4` / `--stage 6` 均 rc=0「本阶段无阻塞项」，48 行未缺 | ✅ |
| 并发/事务/幂等 | 本地脚本 + 静态站，无数据库/并发写；`apply_fixes.sh:106-108` sed 幂等（回环后不再匹配 `"num:num"`，:113-116 校验自我保护） | ✅（无事务面） |
| 公共入口签名变更 | `make.py --list` 23 targets（R1 时 23）；`fake target`→E-06 rc=1（测试覆盖） | ✅ |
| 回归用例 | 第 8 步未到，`08_测试/p0_cases.json` 尚无 | 跳过（风险带入第 6/7 步） |

## 测试有效性（G6）

| 用例编号 | 断言打的字段/状态 | 是否仅断 mock 返回值/状态码 | 结论 |
|---|---|---|---|
| `tests/test_docs_cmds.py:30-34` | :34 `assert not re.search(…❌未实现…) or True` **仍恒真** | — | **❌ 假绿未修（Q-003，R1 已路由第 8 步；台账状态 open，不得标 ✅已验证）**——本轮不阻塞 5.5（R1 已判 P2 路由 step8），第 8 步必须去掉 `or True` 并加状态四值校验 |
| `tests/test_net_isolation.py`（7 条） | 读 `evidence/l1_connectivity_BEFORE.json` 快照字段（pass/actual/expect/connectivity） | 快照型 | ⚠️ Q-009（open，第 8 步改现测或标 snapshot） |
| `tests/test_hosts.py:28-32` | 读 `evidence/m2_hosts.json` 快照（hosts_ok/banner）；:11-26 打落盘 sshd_config/compose 真实值 | 混合（快照 + 真实文件） | ⚠️ Q-009 同条；落盘配置断言有效 |
| `tests/test_materials.py`（6 条） | 真实文件字节数、openpyxl 读 xlsx 表头/行数/级别集合/20 行判定 | 真实数据字段 | ✅ 有效 |
| `tests/test_net_math.py`（5 条） | 子进程实跑 `net_math_check.py` 断言 rc=0 与 15/15 | 真实执行 | ✅ 有效 |
| `tests/test_site.py`（5 条） | 子进程实跑 `site_build.py`/`check_site.py` 断言输出与 rc；读 search_index.json 条数=31；读 `l5_search_hit.json` 的 hit/version_aligned 真实字段 | 真实执行 + 真实字段 | ✅ 有效（:41-45 `test_changelog_version_matches_change_log` 仅字符串包含断言，偏弱但非假绿，建议第 8 步收紧） |
| `net_check.py` A4/A5/A6（Q-002） | 禁止类必须 `state=="timeout"`（A4 ping 无应答 rc=1；A5 rc=124；A6 curl rc=28）；证据 A5 `rc=124(timeout)`、A6 `curl_rc=28(timeout)` | 已区分 DROP 超时与秒拒 | ✅ 已修（Q-002 闭环） |
| `fault_inject.sh` route-loop 判定（Q-005） | `:100` 合成一行：`rc≠0 && grep "Time to live exceeded"`；`l6_route-loop_inject.txt` 有 `From 10.10.20.10 … Time to live exceeded` + `判定通过` | 现象特征判定 | ✅ 已修 |
| `fault_inject.sh` disk-full `--fix` | :137-148 校验非挂载点 + 写探针 rc=0 | 恢复后校验 | ✅ 已修 |
| `apply_fixes.sh` 逐项校验（Q-001） | :69-79 / :82-87 / :110-121 / :124-136 每项执行后 grep/iptables -S 校验，失败 → FAIL 退出 1 | 执行后校验 | ✅ 已修 |

> 真实跑过：pytest 31 passed 中 `test_site.py` 会调用 site_build/check_site（子进程真实执行）；`test_net_math.py` 子进程真实执行。

## 风险变更确认（关键/高项只留痕，不停人）

| 模块 | 风险级别 | 改动（本轮 R2 复核确认） | 影响链路 | 回滚方式 | approved_commit |
|---|---|---|---|---|---|
| `netlab/netlab.sh`（NAT/ACL 段） | 高（T03-T05） | A-1/A-4：NAT 改条件降级 + 写 edge routes 证据；up 快照另存 before | L1 A1-A6 / D-04/D-05 | `NETLAB_DP=bridge bash netlab/netlab.sh reset` | N/A（无独立 git 仓库） |
| `netlab/net_check.py`（断言口径） | 高（T07） | A-4：A4/A5/A6 必须 timeout；新增 ACL 计数快照与 ≥1 断言 | L1 断言 / 证据 l1_acl_counters.txt | 回退到 R1 版 net_check.py 并重跑 | N/A（无独立 git 仓库） |
| `scripts/apply_fixes.sh` | 关键（部署/权限脚本） | A-2：root 检测 + 5 项执行后校验 + 失败不写 5/5 退出 1 | F-01~F-05 整改 + recheck.py | `bash scripts/apply_fixes.sh --rollback` + compose up --build | N/A（无独立 git 仓库） |
| `netlab/fault_inject.sh` | 高（T27 批量改网络配置） | A-3：root 检测 + 4 类重复注入检测 + route-loop 真环路注入/合并判定 + disk-full fix 校验 | L6 演练 / fault_drills.json | `fault_inject.sh --fix <case>` / `netlab.sh reset` | N/A（无独立 git 仓库） |
| `scripts/check_site.py`、`docs-site/docs/**`、`README.md` | 低-中（站点/文档） | B-1~B-5：命名/手册/词表/版本三向对照/README 同步 | D-33/D-34/D-39/D-42/D-46 | 回退文件后重跑 `make.py docs` | N/A（无独立 git 仓库） |

> 无 git 仓库 → 无法给 commit 锚点；代码冻结声明：本轮 reviewer 未修改任何产品代码/文档，只写 `05.5_代码Review/代码Review报告.md`（复跑 pytest 引起两处 evidence 时间戳重写，已按快照还原，详见第二节末）。

## 新增发现（R2 首见，不阻塞本轮通过）

- **N-1（P2）`fault_inject.sh` 重复注入幂等分支会擦掉演练记录字段/截断证据**：`netlab/fault_inject.sh:28` 无条件 `: > "$OUT"` 截断 `evidence/l6_<case>_<mode>.txt`；4 个重复注入分支（:37-39 / :61-63 / :87-89 / :122-124）只设 `OK=1` 未回填 `SYMPTOM/ROOT`，随后 :158-181 的 Python 落盘以 `${SYMPTOM:-}`/`${ROOT:-}` 覆盖写 `data/fault_drills.json` → 重复注入一次即把该 case 的 `symptom`/`root_cause` 写成空串，并清空原注入证据内容。当前落盘数据完好（4 例 symptom/root_cause 齐全，`l6_*_inject.txt` 内容完整，`fault_drills.json` 无空值）。建议第 6 步首次运行前修：重复分支保留已有 symptom/root（或跳过 JSON 的 symptom/root 字段更新），并在截断前保留旧证据；同时请主流程按台账格式补记一条（reviewer 对 `_问题台账.md` 无写权限，未改）。
- **N-2（P3）** `scripts/health_check.py:82` 提示语仍写「资料站归 5B：scripts/site_build.py 尚未运行」（5B 已交付，文案过时）；`tests/test_site.py:41-45` 断言偏弱；建议随手修/第 8 步收紧。

## 误报与已确认不修（写清为什么不算问题）

1. **D-04 维持 ✅ 而非 ⚠️**：`netlab.sh:126-139` 只用「有默认路由才装 MASQUERADE」分支，本机无出口 → 走设计书明写的异常分支（WARN: DEGRADED 不阻断 L1），且 `evidence/l1_edge_routes.txt` 证 3 条直连路由、宿主 netns nat 表已无残留规则。正向 MASQUERADE 路径因环境无外网无法实测，已在 README §5 / config/routing.md 如实登记——按「异常分支已实现并验证」口径回填 ✅（本轮复核维持）。
2. **health `up=6/8` 仍判 PASS（D-44 维持 ✅）**：判据 `core_ok（netns4/datapath/sshd2221/sshd2222）且 up≥6`（`health_check.py:95-106`）；降级项 dnsmasq 未装（D-06 ⚠️ 已登记）与 docs 8123 未起（5A 快照时资料站未起）都在 README §5 诚实边界内。D-44 验收字面 `checks=8/8` 未达 → 口径差沿用 R1 结论（P2 口径，第 6 步 `make.py up` 后重跑 health 复核并注明）。
3. **`mttr_min=0.0`**：已按 R1 R-07/B-5 在 `README.md:88` 与 `docs/ops/drill/route-loop.md:10` 写明口径 = `--fix` 命令耗时（非真实人工排障 MTTR），不再算「篡改」。
4. **文档里的 `ns-core` / `br0` 命中**：仅 `config/index.md:23-24` 的否定说明句（「没有 ns-core」「不是 br0 / br-lab」），`sites` 同步；非命名漂移，无需删。
5. **`check_site.py` 关键词 `MASQUERADE` 能命中**：命中来源是 `config/routing.md:5,26`、`reference/glossary.md:10`、`config/index.md:8` 的降级说明正文，是真实站内文本，非造假词。
6. **31 passed 中含快照型用例**：Q-009 已在台账（open，第 8 步改现测/标 snapshot），列为已知遗留，不重复打回 5A/5B。
7. **`apply_fixes.sh` `F-04` sed 幂等担忧**：`:106` 只匹配 `"数字:数字"` 引用路径，加过 `127.0.0.1:` 后不再匹配；`:113-116` 自查 `unprefixed==0` 且 `localports≥4` 兜底，幂等成立。

## 遗留与流转（给主流程）

- **Q-003**（`tests/test_docs_cmds.py:34` 死断言，open）与 **Q-009**（快照型用例，open）：继续留第 8 步，按 G6 不得标 ✅已验证。
- **Q-001/002/004/005/006/007/008**：R2 复核确认闭环，可由主流程按 SOP 置 `verified`。
- **N-1（P2，新）**：建议主流程补记台账（Q-010），第 6 步首次运行前修（或在第 8 步一并修）。
- **D-04 / D-44 口径限定**：第 6 步重跑 `make.py up` + `health_check.py` 后按实测更新；NAT 仍为降级口径（无外网出口）。
- 本轮不改 `_设计实施映射表.md`（P0 行无虚假 ✅，无需降级）。

## 自检（对照 `prompts/step05_5_代码独立review.md` 交付自检）

- [x] reviewer 是独立上下文（新对话，未参与 5A/5B 编写，未见过实施过程）
- [x] 三层都有结论，每条结论带文件:行号或可复现命令
- [x] 映射表 P0 行已抽查（全表 48 行通读，P0 相关 30 行核对），本轮降级 0 行
- [x] 未把实施者的「已完成 / 已验证 / ✅」当证据（全部回源码/证据文件/亲自复跑）
- [x] 已抽 P0 用例核对测试有效性（Q-002/Q-005/Q-001 已闭环；Q-003/Q-009 仍 open 已注明留第 8 步）
- [x] 关键/高风险变更已出确认清单；`approved_commit` 填 `N/A（无独立 git 仓库）`
- [x] `design_impl_check.py --stage 4` / `--stage 6` 复跑均 rc=0

## 闸门结论

- **🟢 通过**：R1 的 P1×4（A-1~A-4）与 B-1~B-5 全部闭环且有独立复核证据；三层审查无新增 P0/P1；新增 N-1 为 P2（重复注入路径副作用，不影响当前落盘证据与 D-40 验收）。
- 放行后由主流程执行 `wf gate --step 5.5 --result pass` + `wf done 5.5`，把 Q-001/002/004/005/006/007/008 标 `verified`，Q-003/Q-009 继续留第 8 步；N-1 建议补记台账并在第 6 步前修。

---

## 收尾自证：pytest 原始输出

命令：`py -3.11 -m pytest -q projects/netops-security-lab/05_代码/tests`（cwd=`D:\lg\project\工作流测试`）

```text
C:\Users\25399\AppData\Local\Programs\Python\Python311\Lib\site-packages\pytest_asyncio\plugin.py:300: PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the "fixture" caching scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to "function" scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session"

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
...............................                                          [100%]
31 passed in 20.37s
```

rc=0（`$LASTEXITCODE=0`）