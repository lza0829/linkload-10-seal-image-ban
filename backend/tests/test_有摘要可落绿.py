"""有摘要可落绿：补封印后正例须绿，落像摘要非空，链核通过。"""

from __future__ import annotations

from conftest import 备齐链


def test_有摘要可落绿(客户):
    备齐链(客户)
    封 = 客户.post("/api/补封印").json()
    assert 封["ok"] is True
    assert 封["摘要指纹"]
    assert 客户.get("/api/链况览").json()["闸态"] == "可落"

    r = 客户.post("/api/落盘映像").json()
    assert r["ok"] is True
    assert r["像号"] == 封["像号"]

    像 = [x for x in 客户.get("/api/列表/映像本").json() if x["像号"] == r["像号"]]
    assert len(像) == 1
    assert 像[0]["态"] == "落"
    assert 像[0]["摘要指纹"] == 封["摘要指纹"]

    核 = 客户.get("/api/链核位").json()
    assert 核["核对位"] == "通过"
    assert 核["摘要指纹"] == 封["摘要指纹"]
    assert 核["拒落证有无"] == "无"
    assert 客户.get("/api/链况览").json()["像落"] == 1


def test_补封印可复测(客户):
    备齐链(客户)
    一 = 客户.post("/api/补封印").json()
    二 = 客户.post("/api/补封印").json()
    assert 一["摘要指纹"] == 二["摘要指纹"]
    assert 二["复用"] is True
