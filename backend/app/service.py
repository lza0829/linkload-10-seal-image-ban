from __future__ import annotations

import json

from app.db import connect, rows
from app.modules.封印拒落像 import no_seal_gate


def _next(con, prefix: str) -> str:
    n = int(con.execute("SELECT 值 FROM 元 WHERE 键='序号'").fetchone()["值"]) + 1
    con.execute("UPDATE 元 SET 值=? WHERE 键='序号'", (str(n),))
    return f"{prefix}-{n:04d}"


def _next_addr(con) -> str:
    n = int(con.execute("SELECT 值 FROM 元 WHERE 键='下一址'").fetchone()["值"])
    con.execute("UPDATE 元 SET 值=? WHERE 键='下一址'", (str(n + 64),))
    return hex(n)


def _同窗写(闸, **kw) -> dict:
    """落盘与拒落证同窗失败闭：一窗之内要么全落，要么全回滚。"""
    con = connect()
    try:
        con.execute("BEGIN IMMEDIATE")
        r = 闸(con, **kw)
        con.commit()
        return r
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def 链况览() -> dict:
    con = connect()
    批号 = no_seal_gate.当前批号(con)
    pend = no_seal_gate.待落像(con, 批号)
    if not pend:
        闸态 = "无待落"
    elif no_seal_gate.持齐备封印(pend):
        闸态 = "可落"
    else:
        闸态 = "禁落"
    g = {
        "件入": con.execute("SELECT COUNT(*) c FROM 目标匣 WHERE 态 IN ('入','并')").fetchone()["c"],
        "符定": con.execute("SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'").fetchone()["c"],
        "笺写": con.execute("SELECT COUNT(*) c FROM 重定位笺 WHERE 态='写'").fetchone()["c"],
        "像落": con.execute("SELECT COUNT(*) c FROM 映像本 WHERE 态='落'").fetchone()["c"],
        "轨成": con.execute("SELECT COUNT(*) c FROM 段映轨 WHERE 结果文='成'").fetchone()["c"],
        "谱行": con.execute("SELECT COUNT(*) c FROM 装载谱").fetchone()["c"],
        "半截脏": con.execute("SELECT 值 FROM 元 WHERE 键='半截脏'").fetchone()["值"] == "1",
        "批号": 批号,
        "待落像": pend["像号"] if pend else "",
        "拒落数": con.execute("SELECT COUNT(*) c FROM 拒落证").fetchone()["c"],
        "闸态": 闸态,
    }
    con.close()
    return g


def 列表(名: str) -> list[dict]:
    table = {
        "目标匣": "目标匣",
        "符号簿": "符号簿",
        "重定位笺": "重定位笺",
        "映像本": "映像本",
        "段映轨": "段映轨",
        "装载谱": "装载谱",
        "拒落证": "拒落证",
    }.get(名)
    if not table:
        return []
    con = connect()
    out = rows(con, f"SELECT * FROM {table} ORDER BY 1")
    con.close()
    return out


def 链核位() -> dict:
    g = 链况览()
    con = connect()
    列 = no_seal_gate.链核列(con)
    con.close()
    半截 = g["半截脏"]
    齐 = (
        (not 半截)
        and (not 列["拧花"])
        and g["件入"] > 0
        and g["符定"] > 0
        and 列["像落"] > 0
    )
    return {
        "核对位": "通过" if 齐 else "未齐",
        "件入": g["件入"],
        "符定": g["符定"],
        "像落": 列["像落"],
        "半截脏": 半截,
        "批号": 列["批号"],
        "拒落证有无": 列["拒落证有无"],
        "摘要指纹": 列["摘要指纹"],
        "拧花": 列["拧花"],
    }


def 链面清匣() -> dict:
    con = connect()
    try:
        con.execute("BEGIN IMMEDIATE")
        for t in ("目标匣", "符号簿", "重定位笺", "映像本", "段映轨", "装载谱"):
            con.execute(f"DELETE FROM {t}")
        # 拒落证是旁听台账，不清；证序号不回卷，邻批票禁串
        con.execute("UPDATE 元 SET 值='0' WHERE 键='半截脏'")
        con.execute("UPDATE 元 SET 值='0' WHERE 键='序号'")
        con.execute("UPDATE 元 SET 值='4096' WHERE 键='下一址'")
        n = int(con.execute("SELECT 值 FROM 元 WHERE 键='批序号'").fetchone()["值"]) + 1
        con.execute("UPDATE 元 SET 值=? WHERE 键='批序号'", (str(n),))
        con.execute(
            "INSERT INTO 元(键,值) VALUES('待并符','{}') ON CONFLICT(键) DO UPDATE SET 值='{}'"
        )
        批号 = no_seal_gate.当前批号(con)
        no_seal_gate.确保待落像(con, 批号)
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
    return {"ok": True, "件入": 0, "像落": 0, "批号": 批号}


def 纳入目标件(件名: str = "boot.o") -> dict:
    con = connect()
    packs = json.loads(con.execute("SELECT 值 FROM 元 WHERE 键='预置件'").fetchone()["值"])
    by = {p["件名"]: p for p in packs}
    if 件名 not in by:
        con.close()
        return {"ok": False, "错码": "无此件"}
    if con.execute("SELECT 1 FROM 目标匣 WHERE 件名=?", (件名,)).fetchone():
        con.close()
        return {"ok": False, "错码": "件已入"}
    p = by[件名]
    件号 = _next(con, "件")
    con.execute(
        "INSERT INTO 目标匣(件号,件名,架构文,态) VALUES(?,?,?,?)",
        (件号, p["件名"], p["架构文"], "入"),
    )
    row = con.execute("SELECT 值 FROM 元 WHERE 键='待并符'").fetchone()
    stash = json.loads(row["值"]) if row else {}
    stash[件号] = p.get("符号", [])
    con.execute(
        "INSERT INTO 元(键,值) VALUES('待并符',?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (json.dumps(stash, ensure_ascii=False),),
    )
    con.commit()
    行 = rows(con, "SELECT * FROM 目标匣 WHERE 件号=?", (件号,))
    con.close()
    return {"ok": True, "件号": 件号, "件名": 件名, "行": 行}


def 归并符号() -> dict:
    con = connect()
    if con.execute("SELECT 值 FROM 元 WHERE 键='半截脏'").fetchone()["值"] == "1":
        con.close()
        return {"ok": False, "错码": "半截脏"}
    obj = con.execute("SELECT * FROM 目标匣 WHERE 态='入' ORDER BY 件号 LIMIT 1").fetchone()
    if not obj:
        con.close()
        return {"ok": False, "错码": "无入件"}
    row = con.execute("SELECT 值 FROM 元 WHERE 键='待并符'").fetchone()
    stash = json.loads(row["值"]) if row else {}
    syms = stash.get(obj["件号"], ["_start"])
    added = []
    for name in syms:
        if con.execute("SELECT 1 FROM 符号簿 WHERE 符号=?", (name,)).fetchone():
            continue
        addr = _next_addr(con)
        con.execute(
            "INSERT INTO 符号簿(符号,名文,件号,址值,态) VALUES(?,?,?,?,?)",
            (name, name, obj["件号"], addr, "定"),
        )
        added.append(name)
        笺号 = _next(con, "笺")
        con.execute(
            "INSERT INTO 重定位笺(笺号,符号,偏移,态) VALUES(?,?,?,?)",
            (笺号, name, "0x10", "待"),
        )
    con.execute("UPDATE 目标匣 SET 态='并' WHERE 件号=?", (obj["件号"],))
    con.commit()
    con.close()
    return {"ok": True, "件号": obj["件号"], "归并数": len(added), "符号": added}


def 写重定位() -> dict:
    con = connect()
    note = con.execute("SELECT * FROM 重定位笺 WHERE 态='待' ORDER BY 笺号 LIMIT 1").fetchone()
    if not note:
        con.close()
        return {"ok": False, "错码": "无待笺"}
    sym = con.execute("SELECT * FROM 符号簿 WHERE 符号=? AND 态='定'", (note["符号"],)).fetchone()
    if not sym:
        con.close()
        return {"ok": False, "错码": "符未定"}
    con.execute("UPDATE 重定位笺 SET 态='写' WHERE 笺号=?", (note["笺号"],))
    con.commit()
    con.close()
    return {"ok": True, "笺号": note["笺号"], "符号": note["符号"], "址值": sym["址值"]}


def 落盘映像(断点: str | None = None) -> dict:
    return _同窗写(no_seal_gate.落盘闸, 断点=断点)


def 补封印() -> dict:
    return _同窗写(no_seal_gate.补封印)


def 撕封印() -> dict:
    return _同窗写(no_seal_gate.撕封印)


def 拒落链(批号: str | None = None) -> dict:
    con = connect()
    链 = no_seal_gate.拒落链(con, 批号)
    当前 = no_seal_gate.当前批号(con)
    con.close()
    return {"ok": True, "批号": 批号 or 当前, "张数": len(链), "拒落链": 链}


def 钉段映轨() -> dict:
    con = connect()
    img = con.execute("SELECT * FROM 映像本 WHERE 态='落' ORDER BY 像号 DESC LIMIT 1").fetchone()
    if not img:
        con.close()
        return {"ok": False, "错码": "无落像"}
    轨号 = _next(con, "轨")
    con.execute(
        "INSERT INTO 段映轨(轨号,像号,段名,起址,结果文) VALUES(?,?,?,?,?)",
        (轨号, img["像号"], ".data", hex(int(img["入口址"], 16) + 0x200), "成"),
    )
    con.commit()
    con.close()
    return {"ok": True, "轨号": 轨号, "像号": img["像号"]}


def 抽装载谱() -> dict:
    con = connect()
    img = con.execute("SELECT * FROM 映像本 WHERE 态='落' ORDER BY 像号 DESC LIMIT 1").fetchone()
    if not img:
        con.close()
        return {"ok": False, "错码": "无落像"}
    n_sym = con.execute("SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'").fetchone()["c"]
    n_rel = con.execute("SELECT COUNT(*) c FROM 重定位笺 WHERE 态='写'").fetchone()["c"]
    谱号 = _next(con, "谱")
    con.execute(
        "INSERT INTO 装载谱(谱号,像号,符数,重定条数) VALUES(?,?,?,?)",
        (谱号, img["像号"], n_sym, n_rel),
    )
    con.commit()
    con.close()
    return {"ok": True, "谱号": 谱号, "像号": img["像号"]}


def 打半截链票() -> dict:
    con = connect()
    con.execute("UPDATE 元 SET 值='1' WHERE 键='半截脏'")
    img = con.execute("SELECT * FROM 映像本 WHERE 态='落' ORDER BY 像号 DESC LIMIT 1").fetchone()
    if img:
        con.execute("UPDATE 映像本 SET 态='脏' WHERE 像号=?", (img["像号"],))
    con.commit()
    con.close()
    return {"ok": True, "半截脏": True}
