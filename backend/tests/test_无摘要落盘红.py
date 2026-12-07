"""无摘要落盘红：未持齐备哈希封印，落盘必败，拒落证可翻，邻批禁串。"""

from __future__ import annotations


def test_无摘要落盘红(客户, no_seal_ban):
    # seed 待落像无摘要：链备齐也无封印
    from conftest import 备齐链

    备齐链(客户)
    概 = 客户.get("/api/链况览").json()
    assert 概["闸态"] == "禁落"
    assert 概["像落"] == 0

    r = 客户.post("/api/落盘映像").json()
    assert r["ok"] is False
    assert r["错码"] == no_seal_ban["期望错码"] == "缺哈希封印"
    assert r["证号"].startswith(no_seal_ban["证号前缀"])
    批号 = r["批号"]
    像号 = r["像号"]

    # 须能翻到拒落证（批号、像号、证号），无证却像落上涨即错
    证 = [x for x in 客户.get("/api/列表/拒落证").json() if x["证号"] == r["证号"]]
    assert len(证) == 1
    assert 证[0]["批号"] == 批号 and 证[0]["像号"] == 像号
    assert 证[0]["因码"] == "缺哈希封印"
    assert 客户.get("/api/链况览").json()["像落"] == 0

    核 = 客户.get("/api/链核位").json()
    assert 核["批号"] == 批号
    assert 核["拒落证有无"] == "有"
    assert 核["摘要指纹"] == ""
    assert 核["拧花"] is False


def test_邻批拒落票禁串(客户):
    from conftest import 备齐链

    备齐链(客户)
    甲 = 客户.post("/api/落盘映像").json()
    assert 甲["错码"] == "缺哈希封印"
    批甲 = 甲["批号"]

    备齐链(客户)  # 清匣换新批
    乙 = 客户.post("/api/落盘映像").json()
    assert 乙["错码"] == "缺哈希封印"
    批乙 = 乙["批号"]
    assert 批甲 != 批乙
    assert 甲["证号"] != 乙["证号"]

    # 导出拒落链：按批导出，邻批票禁串
    链甲 = 客户.get(f"/api/拒落链?批号={批甲}").json()
    assert 链甲["张数"] == 1
    assert {x["证号"] for x in 链甲["拒落链"]} == {甲["证号"]}
    assert all(x["批号"] == 批甲 for x in 链甲["拒落链"])
    链乙 = 客户.get(f"/api/拒落链?批号={批乙}").json()
    assert {x["证号"] for x in 链乙["拒落链"]} == {乙["证号"]}
    全链 = 客户.get("/api/拒落链").json()
    assert 全链["张数"] == 2
