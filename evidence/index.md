# 证据索引（evidence/index.md · 由 scripts/collect_evidence.py 生成于 2026-12-26 02:31:44）

证据文件共 91 个（含日志与切片）。下表按验收指标 C01–C11 分组。

## C01 VLAN 拓扑与连通

- `evidence/l1_connectivity_BEFORE.json` — 3478 B — 02:31:43
- `evidence/l1_datapath.txt` — 16 B — 02:24:18
- `evidence/l1_reset_timing.json` — 72 B — 02:24:19
- `evidence/l1_dhcp_dns.txt` — ❌ 缺失

## C02 ACL 隔离

- `evidence/l1_acl_counters.txt` — 724 B — 02:31:43
- `evidence/l1_connectivity_BEFORE.json` — 3478 B — 02:31:43

## C03 三台主机与 Windows

- `evidence/m2_hosts.json` — 737 B — 02:28:38
- `evidence/m2_ssh_wsl.txt` — 570 B — 02:28:38
- `evidence/m2_win_readonly_audit.json` — 880 B — 12:18:35
- `evidence/m2_win_readonly_audit.txt` — 574 B — 12:18:35
- `evidence/l2_closed_services.json` — 873 B — 02:28:20
- `evidence/m2_services_before.txt` — 2625 B — 02:28:16
- `evidence/m2_services_after.txt` — 2625 B — 02:28:20
- `evidence/m2_cloud_lifecycle.txt` — 852 B — 12:17:44

## C04 扫描与风险清单

- `evidence/l3_nmap_hosts.xml` — 2798 B — 02:29:09
- `evidence/l3_nmap_hosts.txt` — 934 B — 02:29:09
- `evidence/l3_nmap_summary.json` — 1097 B — 02:29:09
- `evidence/l3_cve_fallback.json` — 576 B — 02:29:10
- `evidence/l3_openvas_skipped.txt` — 400 B — 02:29:09

## C05 基线与整改复核

- `evidence/l3_lynis_degraded.txt` — 1062 B — 02:27:53
- `evidence/l3_oscap_degraded.txt` — 141 B — 02:27:54
- `evidence/l3_recheck_before_after.md` — 2711 B — 02:28:37
- `evidence/l3_log_slice_index.json` — 399 B — 12:22:00

## C06 等保材料

- `evidence/l4_materials_check.json` — 670 B — 02:25:12

## C07 资料站（5B）

- `evidence/l5_search_hit.json` — 8489 B — 02:29:16
- `evidence/l5_site_build.txt` — 338 B — 02:29:16

## C08 故障演练

- `evidence/l6_vlan-mismatch_inject.txt` — 366 B — 02:31:11
- `evidence/l6_vlan-mismatch_fix.txt` — 333 B — 02:31:17
- `evidence/l6_route-loop_inject.txt` — 500 B — 02:31:23
- `evidence/l6_route-loop_fix.txt` — 385 B — 02:31:24
- `evidence/l6_disk-full_inject.txt` — 314 B — 02:31:24
- `evidence/l6_disk-full_fix.txt` — 277 B — 02:31:25
- `evidence/l6_acl-block_inject.txt` — 1146 B — 02:31:22
- `evidence/l6_acl-block_fix.txt` — 309 B — 02:31:23

## C09 测试

- （见 tests/ 报告 evidence/logs/test_*.log 与 data/*.xlsx）

## C10 统一入口与健康检查

- `evidence/health.json` — 1059 B — 02:24:12

## C11 数据产物

- `evidence/l3_nmap_summary.json` — 1097 B — 02:29:09
- `evidence/l3_cve_fallback.json` — 576 B — 02:29:10
- `evidence/health.json` — 1059 B — 02:24:12

## 其他证据文件（日志/切片/输入）

- `evidence/l1_acl_counters_before.txt` — 716 B
- `evidence/l1_edge_routes.txt` — 195 B
- `evidence/l3_log_slices/acl_drop.md` — 2093 B
- `evidence/l3_log_slices/nmap_scan.md` — 2900 B
- `evidence/l3_log_slices/remediation.md` — 6464 B
- `evidence/l3_lynis_raw.txt` — 38253 B
- `evidence/l5_site_http.txt` — 236 B
- `evidence/logs/apply_fixes.txt` — 405 B
- `evidence/logs/apply_fixes_close_services.txt` — 277 B
- `evidence/logs/check_20261225_152042.log` — 165 B
- `evidence/logs/check_20261225_152303.log` — 165 B
- `evidence/logs/check_20261225_152615.log` — 165 B
- `evidence/logs/check_20261226_022428.log` — 165 B
- `evidence/logs/check_20261226_023143.log` — 165 B
- `evidence/logs/cve_20261226_022504.log` — 169 B
- `evidence/logs/cve_20261226_022634.log` — 169 B
- `evidence/logs/cve_20261226_022910.log` — 169 B
- `evidence/logs/docs_20261225_123157.log` — 167 B
- `evidence/logs/docs_20261225_152615.log` — 167 B
- `evidence/logs/docs_20261225_152616.log` — 167 B
- `evidence/logs/docs_20261225_152731.log` — 167 B
- `evidence/logs/docs_20261226_022352.log` — 167 B
- `evidence/logs/docs_20261226_022353.log` — 167 B
- `evidence/logs/drill-acl-block-fix_20261226_023123.log` — 175 B
- `evidence/logs/drill-acl-block_20261226_023122.log` — 169 B
- `evidence/logs/drill-disk-full-fix_20261226_023125.log` — 175 B
- `evidence/logs/drill-disk-full_20261226_023124.log` — 169 B
- `evidence/logs/drill-route-loop-fix_20261226_023124.log` — 176 B
- `evidence/logs/drill-route-loop_20261226_023123.log` — 170 B
- `evidence/logs/drill-vlan-mismatch-fix_20261226_023117.log` — 179 B
- `evidence/logs/drill-vlan-mismatch_20261226_023009.log` — 173 B
- `evidence/logs/drill-vlan-mismatch_20261226_023111.log` — 173 B
- `evidence/logs/gap_20261226_022513.log` — 175 B
- `evidence/logs/health_20261226_022212.log` — 169 B
- `evidence/logs/health_20261226_022412.log` — 169 B
- `evidence/logs/hosts-up_20261226_022130.log` — 128 B
- `evidence/logs/hosts-up_20261226_022210.log` — 128 B
- `evidence/logs/index_20261225_152731.log` — 173 B
- `evidence/logs/materials_20261226_022512.log` — 172 B
- `evidence/logs/merge_20261226_022510.log` — 171 B
- `evidence/logs/merge_20261226_022754.log` — 171 B
- `evidence/logs/nmap_stdout.txt` — 663 B
- `evidence/logs/rect_20261226_022514.log` — 176 B
- `evidence/logs/risk_20261226_022511.log` — 172 B
- `evidence/logs/risk_20261226_022755.log` — 172 B
- `evidence/logs/scan_20261226_022504.log` — 172 B
- `evidence/logs/scan_20261226_022633.log` — 172 B
- `evidence/logs/scan_20261226_022909.log` — 172 B
- `evidence/logs/tcpdump_s1_acl_drop.err` — 168 B
- `evidence/logs/tcpdump_s2_syn_retrans.err` — 168 B
- `evidence/logs/tcpdump_s3_trunk_tag.err` — 168 B
- `evidence/logs/test_20261226_022454.log` — 164 B
- `evidence/logs/test_20261226_022852.log` — 164 B
- `evidence/logs/test_20261226_022916.log` — 164 B
- `evidence/logs/wsl_batch1.txt` — 2011 B
- `evidence/logs/wsl_capture.txt` — 3777 B
- `evidence/logs/wsl_capture2.txt` — 2056 B

