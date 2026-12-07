#!/usr/bin/env python3
"""无封落盘对撞：真多线程抢落盘口。

无封：十线程对撞须失败闭——全落败方错码、拒落证十张可回翻、像落不涨。
有封：补封印后双线程对撞——恰落一条，输家干净落败，不双落不拧花。

用法：python3 scripts/无封落盘对撞.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
from pathlib import Path

根 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(根 / "backend"))
os.environ["数据目录"] = tempfile.mkdtemp(prefix="无封对撞-")

from app import seed, service  # noqa: E402

夹具 = json.loads((根 / "fixtures" / "拒落工程袋" / "no_seal_ban.json").read_text(encoding="utf-8"))


def 备齐链() -> None:
    service.链面清匣()
    assert service.纳入目标件("boot.o")["ok"]
    assert service.归并符号()["ok"]
    while service.写重定位().get("ok"):
        pass


def 对撞(次数: int) -> list[dict]:
    闸栏 = threading.Barrier(次数)
    果: list[dict] = [None] * 次数

    def 抢(i: int) -> None:
        闸栏.wait()
        果[i] = service.落盘映像()

    线程 = [threading.Thread(target=抢, args=(i,)) for i in range(次数)]
    for t in 线程:
        t.start()
    for t in 线程:
        t.join()
    return 果


def main() -> int:
    seed.初始化库()

    # —— 无封对撞：点验 10 水位可回翻 ——
    备齐链()
    次数 = 夹具["对撞线程"]
    果 = 对撞(次数)
    assert all(r["ok"] is False for r in 果), 果
    assert all(r["错码"] == 夹具["期望错码"] for r in 果), 果
    证号集 = {r["证号"] for r in 果}
    assert len(证号集) == 次数, f"证号撞车：{证号集}"
    assert all(r["批号"] == 果[0]["批号"] for r in 果), "邻批串票"
    概 = service.链况览()
    assert 概["像落"] == 夹具["期望"]["像落"], f"无封漏落：{概}"
    assert 概["拒落数"] == 夹具["期望"]["拒落数"], f"水位不对：{概}"
    链 = service.拒落链(果[0]["批号"])
    assert 链["张数"] == 次数
    print(f"[无封对撞] {次数} 线程全拒落，错码钉死：{夹具['期望错码']}")
    print(f"[水位回翻] 拒落数={概['拒落数']}，像落={概['像落']}，逐证回翻：")
    for 证 in 链["拒落链"]:
        print(f"  {证['证号']}  批号={证['批号']}  像号={证['像号']}  因码={证['因码']}")

    # —— 有封对撞：真双线程，恰落一条，失败闭 ——
    备齐链()
    封 = service.补封印()
    assert 封["ok"]
    果 = 对撞(2)
    成 = [r for r in 果 if r.get("ok")]
    败 = [r for r in 果 if not r.get("ok")]
    assert len(成) == 1, f"双落或双空：{果}"
    assert len(败) == 1 and 败[0]["错码"] == "无待落像", f"输家没落干净：{果}"
    概 = service.链况览()
    assert 概["像落"] == 1, f"像落异常：{概}"
    像 = [x for x in service.列表("映像本") if x["态"] == "落"]
    assert len(像) == 1 and 像[0]["摘要指纹"], f"拧花：{像}"
    核 = service.链核位()
    assert 核["拧花"] is False
    print(f"[有封对撞] 双线程恰落一条 {成[0]['像号']}，输家错码：{败[0]['错码']}，无拧花")
    print("PASS 无封落盘对撞")
    return 0


if __name__ == "__main__":
    sys.exit(main())
