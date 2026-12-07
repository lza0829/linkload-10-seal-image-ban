"""拒落证半写回空：证写一半崩掉，同窗回滚归空；拉起后禁假落盘。"""

from __future__ import annotations

import pytest

from app import service
from app.modules.封印拒落像 import no_seal_gate
from conftest import 备齐链


def test_拒落证半写回空(客户, no_seal_leak):
    备齐链(客户)

    # 半写：证后断点崩掉，落盘与拒落证同窗失败闭
    with pytest.raises(no_seal_gate.半写断点):
        service.落盘映像(断点=no_seal_leak["断点"])

    # 回空：证没留下，像没落，证序号也不该漏出半张证
    assert 客户.get("/api/列表/拒落证").json() == []
    概 = 客户.get("/api/链况览").json()
    assert 概["像落"] == 0
    assert 概["拒落数"] == 0
    assert 概["闸态"] == "禁落"

    # 拉起后禁假落盘：半张证不作数，无封仍落败方错码钉死
    r = 客户.post("/api/落盘映像").json()
    assert r["ok"] is False
    assert r["错码"] == no_seal_leak["期望错码"] == "缺哈希封印"
    assert r["证号"].startswith(no_seal_leak["证号前缀"])
    assert 客户.get("/api/链况览").json()["像落"] == 0

    # 补封印复测：正例须绿
    封 = 客户.post("/api/补封印").json()
    assert 封["ok"] is True
    落 = 客户.post("/api/落盘映像").json()
    assert 落["ok"] is True
    assert 客户.get("/api/链况览").json()["像落"] == 1
