from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import seed
from app.main import app

袋目录 = Path(__file__).resolve().parents[2] / "fixtures" / "拒落工程袋"


def _读袋(名: str) -> dict:
    return json.loads((袋目录 / f"{名}.json").read_text(encoding="utf-8"))


@pytest.fixture()
def no_seal_ban() -> dict:
    """夹具 no_seal_ban：无封对撞禁令场景料。"""
    return _读袋("no_seal_ban")


@pytest.fixture()
def no_seal_leak() -> dict:
    """夹具 no_seal_leak：无封半写防漏场景料。"""
    return _读袋("no_seal_leak")


@pytest.fixture()
def 客户(tmp_path, monkeypatch):
    """独立数据目录的测试客户机，seed 自带无摘要待落像。"""
    monkeypatch.setenv("数据目录", str(tmp_path / "data"))
    seed.初始化库()
    with TestClient(app) as c:
        yield c


def 备齐链(客户) -> None:
    """走通 纳入→归并→写重定位，让链备齐（仍无封印）。"""
    assert 客户.post("/api/链面清匣").json()["ok"] is True
    assert 客户.post("/api/纳入目标件", json={"件名": "boot.o"}).json()["ok"] is True
    assert 客户.post("/api/归并符号").json()["ok"] is True
    while 客户.post("/api/写重定位").json().get("ok"):
        pass
