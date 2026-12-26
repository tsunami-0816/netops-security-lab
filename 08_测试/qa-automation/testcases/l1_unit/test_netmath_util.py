# -*- coding: utf-8 -*-
"""L1 单元测试 · 网络计算纯函数（netlab/net_math_check.py）—— 不碰真实网络/容器。

四象限覆盖：正向（/24、/30 计算）、边界（/31 不扣网络/广播地址）、反向（非法 prefix / 非法 IP / 缺字段）。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parents[4] / "05_代码"
sys.path.insert(0, str(CODE / "netlab"))
import net_math_check as nm  # noqa: E402


# ---------- 正向 ----------

def test_subnet_24_network_broadcast_hosts_success():
    ok, detail = nm.check_subnet(
        {"ip": "10.10.20.10", "prefix": 24, "network": "10.10.20.0", "broadcast": "10.10.20.255", "hosts": 254}
    )
    assert ok, detail
    assert "network=10.10.20.0" in detail and "hosts=254" in detail


def test_subnet_30_point_to_point_success():
    ok, detail = nm.check_subnet(
        {"ip": "10.0.0.1", "prefix": 30, "network": "10.0.0.0", "broadcast": "10.0.0.3", "hosts": 2}
    )
    assert ok, detail
    assert "broadcast=10.0.0.3" in detail


def test_subnet_wrong_expect_is_rejected_negative():
    # 期望值写错时必须判 False（防止「永真」假绿）
    ok, detail = nm.check_subnet(
        {"ip": "10.10.20.10", "prefix": 24, "network": "10.10.21.0", "broadcast": "10.10.21.255", "hosts": 254}
    )
    assert ok is False, detail


# ---------- 边界 ----------

def test_subnet_31_no_subtract_boundary():
    # /31 点对点：可用地址数 = 2（不扣网络地址与广播地址）
    ok, detail = nm.check_subnet(
        {"ip": "10.0.0.0", "prefix": 31, "network": "10.0.0.0", "broadcast": "10.0.0.1", "hosts": 2}
    )
    assert ok, detail


def test_subnet_prefix_33_invalid_negative():
    ok, detail = nm.check_subnet({"ip": "10.0.0.1", "prefix": 33, "network": "x", "broadcast": "x", "hosts": 0})
    assert ok is False
    assert "非法输入" in detail


def test_subnet_missing_field_negative():
    ok, detail = nm.check_subnet({"ip": "10.0.0.1"})
    assert ok is False
    assert "非法输入" in detail


# ---------- 路由最长前缀匹配 ----------

def test_route_longest_prefix_match_success():
    ok, detail = nm.check_route(
        {
            "dest": "10.10.20.10",
            "routes": [["10.10.0.0/16", "veth-trunk"], ["10.10.20.0/24", "veth-dev"]],
            "expect_iface": "veth-dev",
            "expect_prefix": 24,
        }
    )
    assert ok, detail
    assert "longest=24" in detail and "via=veth-dev" in detail


def test_route_default_route_beats_nothing_boundary():
    ok, detail = nm.check_route(
        {"dest": "192.0.2.9", "routes": [["0.0.0.0/0", "eth0"]], "expect_iface": "eth0", "expect_prefix": 0}
    )
    assert ok, detail


def test_route_no_match_negative():
    ok, detail = nm.check_route(
        {"dest": "192.0.2.1", "routes": [["10.10.0.0/16", "veth-trunk"]], "expect_iface": "x", "expect_prefix": 16}
    )
    assert ok is False
    assert "无匹配路由" in detail


def test_route_invalid_dest_negative():
    ok, detail = nm.check_route(
        {"dest": "not-an-ip", "routes": [["10.10.0.0/16", "veth-trunk"]], "expect_iface": "x", "expect_prefix": 16}
    )
    assert ok is False
    assert "非法输入" in detail


# ---------- NAT（SNAT / DNAT） ----------

def test_snat_rewrites_matching_inside_flow_success():
    mapping = {"inside_ip": "10.10.20.10", "inside_port": 8080, "public_ip": "203.0.113.5", "public_port": 18080}
    pkt = {"src_ip": "10.10.20.10", "src_port": 8080, "dst_ip": "198.51.100.9", "dst_port": 80}
    out = nm._snat(pkt, mapping)
    assert (out["src_ip"], out["src_port"]) == ("203.0.113.5", 18080)
    assert (out["dst_ip"], out["dst_port"]) == ("198.51.100.9", 80)   # 目的不变
    assert (pkt["src_ip"], pkt["src_port"]) == ("10.10.20.10", 8080)  # 不改原包（纯函数）


def test_snat_leaves_unmatched_flow_unchanged_boundary():
    mapping = {"inside_ip": "10.10.20.10", "inside_port": 8080, "public_ip": "203.0.113.5", "public_port": 18080}
    pkt = {"src_ip": "10.10.30.10", "src_port": 8080, "dst_ip": "198.51.100.9", "dst_port": 80}
    assert nm._snat(pkt, mapping) == pkt


def test_dnat_reply_restores_inside_dst_success():
    mapping = {"inside_ip": "10.10.20.10", "inside_port": 8080, "public_ip": "203.0.113.5", "public_port": 18080}
    reply = {"src_ip": "198.51.100.9", "src_port": 80, "dst_ip": "203.0.113.5", "dst_port": 18080}
    back = nm._dnat_reply(reply, mapping)
    assert (back["dst_ip"], back["dst_port"]) == ("10.10.20.10", 8080)


@pytest.mark.parametrize(
    "case",
    [
        {"inside_ip": "10.10.20.10", "inside_port": 8080, "public_ip": "203.0.113.5", "public_port": 18080},
        {"inside_ip": "10.10.10.10", "inside_port": 53, "public_ip": "203.0.113.5", "public_port": 10053},
    ],
)
def test_check_nat_end_to_end_success(case):
    ok, detail = nm.check_nat(case)
    assert ok, detail
    assert f"out={case['public_ip']}:{case['public_port']}" in detail
    assert f"back={case['inside_ip']}:{case['inside_port']}" in detail


def test_check_nat_missing_field_negative():
    ok, detail = nm.check_nat({"inside_ip": "10.10.20.10"})
    assert ok is False
    assert "非法输入" in detail