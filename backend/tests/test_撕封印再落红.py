"""撕封印再落红：封好的印被撕（摘要归空/新待落像无印），落盘闸重新闭死。"""

from __future__ import annotations

from conftest import 备齐链


def test_撕封印再落红(客户):
    备齐链(客户)
    封 = 客户.post("/api/补封印").json()
    assert 封["ok"] is True
    assert 客户.get("/api/链况览").json()["闸态"] == "可落"

    撕 = 客户.post("/api/撕封印").json()
    assert 撕["ok"] is True
    assert 撕["像号"] == 封["像号"]
    assert 撕["摘要指纹"] == ""
    assert 客户.get("/api/链况览").json()["闸态"] == "禁落"

    r = 客户.post("/api/落盘映像").json()
    assert r["ok"] is False
    assert r["错码"] == "缺哈希封印"
    assert r["像号"] == 封["像号"]
    assert 客户.get("/api/链况览").json()["像落"] == 0


def test_落成后撕封印起新待落像(客户):
    备齐链(客户)
    客户.post("/api/补封印")
    落 = 客户.post("/api/落盘映像").json()
    assert 落["ok"] is True
    assert 客户.get("/api/链况览").json()["像落"] == 1

    # 已落的像不动，撕出新一条无摘要待落像，闸重新闭
    撕 = 客户.post("/api/撕封印").json()
    assert 撕["ok"] is True
    assert 撕["像号"] != 落["像号"]
    r = 客户.post("/api/落盘映像").json()
    assert r["ok"] is False
    assert r["错码"] == "缺哈希封印"
    assert r["像号"] == 撕["像号"]

    # 旧落像摘要仍在，无拧花
    像 = {x["像号"]: x for x in 客户.get("/api/列表/映像本").json()}
    assert 像[落["像号"]]["态"] == "落"
    assert 像[落["像号"]]["摘要指纹"]
    assert 像[撕["像号"]]["态"] == "待"
    assert 像[撕["像号"]]["摘要指纹"] == ""
    assert 客户.get("/api/链核位").json()["拧花"] is False
