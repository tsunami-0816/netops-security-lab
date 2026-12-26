# -*- coding: utf-8 -*-
"""统一断言工具：所有 CLI 接口断言都落到 RESULT 契约行 + 业务字段（不只断 rc=0）。"""
from __future__ import annotations

from .cli_util import parse_result


def assert_result_pass(text: str, **expect):
    """断言最后一个 RESULT 行为 PASS，且每个 expect 字段（k=v）存在/相等（v=None 只判存在）。"""
    res = parse_result(text)
    assert res is not None, f"输出里没有 RESULT 契约行：\n{text[-1200:]}"
    assert res["status"] == "PASS", f"期望 PASS，实际：{res['line']}"
    for k, v in expect.items():
        assert k in res["kv"], f"RESULT 缺字段 {k}：{res['line']}"
        if v is not None:
            assert str(res["kv"][k]) == str(v), f"字段 {k} 期望={v} 实际={res['kv'][k]}（{res['line']}）"
    return res


def assert_result_fail(text: str, code: str | None = None):
    """断言最后一个 RESULT 行为 FAIL，且（可选）带指定错误码 E-xx。"""
    res = parse_result(text)
    assert res is not None, f"输出里没有 RESULT 契约行：\n{text[-1200:]}"
    assert res["status"] == "FAIL", f"期望 FAIL，实际：{res['line']}"
    if code:
        assert code in text, f"期望错误码 {code}，输出里没有：{res['line']}"
    return res