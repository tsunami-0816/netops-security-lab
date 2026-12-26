# -*- coding: utf-8 -*-
"""L1 连通/隔离 6 条断言（D-07 · T30）：读 evidence/l1_connectivity_BEFORE.json。

Q-009 标注：读 evidence 留档快照（非现测）→ 标 `snapshot`；
现测覆盖见 08_测试/qa-automation 的 L4（check_net.py 现跑 + evidence 现测刷新校验）。
"""
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.snapshot

EVID = Path(__file__).resolve().parent.parent.parent / "evidence"
DOC = json.loads((EVID / "l1_connectivity_BEFORE.json").read_text(encoding="utf-8"))
CASES = {c["id"]: c for c in DOC.get("cases", [])}


@pytest.mark.parametrize("cid", ["A1", "A2", "A3", "A4", "A5", "A6"])
def test_connectivity_case(cid):
    assert cid in CASES, f"缺少用例 {cid}"
    c = CASES[cid]
    assert c["pass"] is True, f"{cid} {c['name']} 未通过：{c.get('detail')}"
    assert c["actual"] == c["expect"]


def test_connectivity_total():
    assert DOC.get("connectivity") == "6/6"