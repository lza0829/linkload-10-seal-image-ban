#!/usr/bin/env python3
"""拒落证半写：证写一半崩掉，同窗回滚归空；拉起后禁假落盘，补封印复测绿。

用法：python3 scripts/拒落证半写.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

根 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(根 / "backend"))
os.environ["数据目录"] = tempfile.mkdtemp(prefix="拒落半写-")

from app import seed, service  # noqa: E402
from app.modules.封印拒落像 import no_seal_gate  # noqa: E402

夹具 = json.loads((根 / "fixtures" / "拒落工程袋" / "no_seal_leak.json").read_text(encoding="utf-8"))


def 备齐链() -> None:
    service.链面清匣()
    assert service.纳入目标件("boot.o")["ok"]
    assert service.归并符号()["ok"]
    while service.写重定位().get("ok"):
        pass


def main() -> int:
    seed.初始化库()
    备齐链()

    # —— 半写：证后断点崩掉 ——
    try:
        service.落盘映像(断点=夹具["断点"])
    except no_seal_gate.半写断点 as e:
        print(f"[半写] 断点拉起：{e}")
    else:
        raise AssertionError("断点没炸，半写没模拟成")

    # —— 回空：证没留下，像没落 ——
    概 = service.链况览()
    assert 概["拒落数"] == 夹具["期望"]["半写后拒落证"], f"证漏了：{概}"
    assert 概["像落"] == 夹具["期望"]["半写后像落"], f"像漏落：{概}"
    assert service.列表("拒落证") == []
    print(f"[回空] 拒落数={概['拒落数']}，像落={概['像落']}，闸态={概['闸态']}")

    # —— 拉起后禁假落盘：半张证不作数，无封仍落败方错码钉死 ——
    r = service.落盘映像()
    assert r["ok"] is False and r["错码"] == 夹具["期望错码"], r
    assert r["证号"].startswith(夹具["证号前缀"])
    assert service.链况览()["像落"] == 0
    print(f"[禁假落盘] 错码={r['错码']}，拒落证={r['证号']}（批号={r['批号']} 像号={r['像号']}）")

    # —— 补封印复测：正例须绿 ——
    封 = service.补封印()
    assert 封["ok"], 封
    落 = service.落盘映像()
    assert 落["ok"], 落
    核 = service.链核位()
    assert 核["拧花"] is False and 核["摘要指纹"] == 封["摘要指纹"]
    print(f"[补封印复测] 像号={落['像号']} 摘要={封['摘要指纹'][:16]}… 像落={service.链况览()['像落']}")
    print("PASS 拒落证半写")
    return 0


if __name__ == "__main__":
    sys.exit(main())
