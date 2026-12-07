"""封印拒落像 · no_seal_gate。

未持齐备哈希封印前禁止新落盘。拒落闸只许一条轴：跟空摘要栏直接拒写——
摘要指纹栏（映像本主写）就是封印本身，闸只读这一栏；拒落证链只做旁听台账，
不再另写一份封印态，免得像落与摘要栏拧花。

- 错码钉死：缺哈希封印（无封印仍落败方唯一错码）
- 证号前缀：无封
- 落盘与拒落证同窗失败闭：闸判、写证、落像在同一事务窗，异常即回滚
"""

from __future__ import annotations

import hashlib
import sqlite3

错码_缺哈希封印 = "缺哈希封印"
错码_无待落像 = "无待落像"
证号前缀 = "无封"


class 半写断点(Exception):
    """测试注入：模拟拒落证写一半崩掉。"""


def 当前批号(con: sqlite3.Connection) -> str:
    n = int(con.execute("SELECT 值 FROM 元 WHERE 键='批序号'").fetchone()["值"])
    return f"批-{n:04d}"


def _下一证号(con: sqlite3.Connection) -> str:
    """证序号独立成键，链面清匣不回卷，邻批票号永不串。"""
    n = int(con.execute("SELECT 值 FROM 元 WHERE 键='证序号'").fetchone()["值"]) + 1
    con.execute("UPDATE 元 SET 值=? WHERE 键='证序号'", (str(n),))
    return f"{证号前缀}-{n:04d}"


def 待落像(con: sqlite3.Connection, 批号: str):
    return con.execute(
        "SELECT * FROM 映像本 WHERE 批号=? AND 态='待' ORDER BY 像号 LIMIT 1", (批号,)
    ).fetchone()


def 持齐备封印(像行) -> bool:
    """齐备哈希封印 == 摘要指纹非空串。唯一判轴，别无二处。"""
    return bool(像行) and bool(像行["摘要指纹"])


def 计算摘要(像号: str, 批号: str, 入口址: str, 字节长: int, 符数: int, 笺数: int) -> str:
    料 = f"{批号}|{像号}|{入口址}|{字节长}|{符数}|{笺数}"
    return hashlib.sha256(料.encode("utf-8")).hexdigest()


def 确保待落像(con: sqlite3.Connection, 批号: str) -> str:
    """seed/清匣用：当前批没有待落像就补一条无摘要的（落盘入口开着、摘要空串）。"""
    row = 待落像(con, 批号)
    if row:
        return row["像号"]
    n = int(con.execute("SELECT 值 FROM 元 WHERE 键='序号'").fetchone()["值"]) + 1
    con.execute("UPDATE 元 SET 值=? WHERE 键='序号'", (str(n),))
    像号 = f"像-{n:04d}"
    con.execute(
        "INSERT INTO 映像本(像号,入口址,字节长,态,批号,摘要指纹) VALUES(?,?,?,?,?,?)",
        (像号, "0x1000", 0, "待", 批号, ""),
    )
    return 像号


def 落盘闸(con: sqlite3.Connection, 断点: str | None = None) -> dict:
    """落盘唯一入口。调用方负责同窗（BEGIN IMMEDIATE … COMMIT/ROLLBACK）。

    无封 → 同窗写拒落证（批号、像号、证号）后落败方错码；
    有封 → 待落像翻落，段映轨、装载谱同窗随写。
    """
    if con.execute("SELECT 值 FROM 元 WHERE 键='半截脏'").fetchone()["值"] == "1":
        return {"ok": False, "错码": "半截脏"}
    n_sym = con.execute("SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'").fetchone()["c"]
    n_rel = con.execute("SELECT COUNT(*) c FROM 重定位笺 WHERE 态='写'").fetchone()["c"]
    if n_sym < 1 or n_rel < 1:
        return {"ok": False, "错码": "未齐链"}
    批号 = 当前批号(con)
    pend = 待落像(con, 批号)
    if not pend:
        return {"ok": False, "错码": 错码_无待落像}
    if not 持齐备封印(pend):
        证号 = _下一证号(con)
        con.execute(
            "INSERT INTO 拒落证(证号,批号,像号,因码) VALUES(?,?,?,?)",
            (证号, 批号, pend["像号"], 错码_缺哈希封印),
        )
        if 断点 == "证后":
            raise 半写断点("拒落证写一半崩掉，同窗回滚")
        return {
            "ok": False,
            "错码": 错码_缺哈希封印,
            "证号": 证号,
            "批号": 批号,
            "像号": pend["像号"],
        }
    entry = con.execute(
        "SELECT 址值 FROM 符号簿 WHERE 态='定' ORDER BY 符号 LIMIT 1"
    ).fetchone()["址值"]
    字节长 = 256 + n_sym * 32 + n_rel * 8
    cur = con.execute(
        "UPDATE 映像本 SET 态='落', 入口址=?, 字节长=? WHERE 像号=? AND 态='待'",
        (entry, 字节长, pend["像号"]),
    )
    if cur.rowcount != 1:
        raise 半写断点("待落像被撞走，失败闭")
    像号 = pend["像号"]
    n = int(con.execute("SELECT 值 FROM 元 WHERE 键='序号'").fetchone()["值"])
    轨号 = f"轨-{n + 1:04d}"
    谱号 = f"谱-{n + 2:04d}"
    con.execute("UPDATE 元 SET 值=? WHERE 键='序号'", (str(n + 2),))
    con.execute(
        "INSERT INTO 段映轨(轨号,像号,段名,起址,结果文) VALUES(?,?,?,?,?)",
        (轨号, 像号, ".text", entry, "成"),
    )
    con.execute(
        "INSERT INTO 装载谱(谱号,像号,符数,重定条数) VALUES(?,?,?,?)",
        (谱号, 像号, n_sym, n_rel),
    )
    return {"ok": True, "像号": 像号, "入口址": entry, "字节长": 字节长, "批号": 批号}


def 补封印(con: sqlite3.Connection) -> dict:
    """补齐备哈希封印：给当前批待落像落摘要指纹。映像本主写，只写这一处。"""
    批号 = 当前批号(con)
    pend = 待落像(con, 批号)
    if not pend:
        return {"ok": False, "错码": 错码_无待落像}
    if pend["摘要指纹"]:
        return {"ok": True, "像号": pend["像号"], "摘要指纹": pend["摘要指纹"], "复用": True}
    n_sym = con.execute("SELECT COUNT(*) c FROM 符号簿 WHERE 态='定'").fetchone()["c"]
    n_rel = con.execute("SELECT COUNT(*) c FROM 重定位笺 WHERE 态='写'").fetchone()["c"]
    digest = 计算摘要(pend["像号"], 批号, pend["入口址"], pend["字节长"], n_sym, n_rel)
    cur = con.execute(
        "UPDATE 映像本 SET 摘要指纹=? WHERE 像号=? AND 摘要指纹=''", (digest, pend["像号"])
    )
    if cur.rowcount != 1:
        raise 半写断点("补封印撞车，失败闭")
    return {"ok": True, "像号": pend["像号"], "摘要指纹": digest, "批号": 批号}


def 撕封印(con: sqlite3.Connection) -> dict:
    """撕封印：有待落像就把摘要归空；没有就立一条新的无摘要待落像。"""
    批号 = 当前批号(con)
    pend = 待落像(con, 批号)
    if pend:
        con.execute("UPDATE 映像本 SET 摘要指纹='' WHERE 像号=?", (pend["像号"],))
        return {"ok": True, "像号": pend["像号"], "摘要指纹": "", "批号": 批号}
    像号 = 确保待落像(con, 批号)
    return {"ok": True, "像号": 像号, "摘要指纹": "", "批号": 批号}


def 拒落链(con: sqlite3.Connection, 批号: str | None = None) -> list[dict]:
    """导出拒落链。带批号只出本批，邻批票禁串。"""
    sql = "SELECT 证号,批号,像号,因码 FROM 拒落证"
    args: tuple = ()
    if 批号:
        sql += " WHERE 批号=?"
        args = (批号,)
    sql += " ORDER BY 证号"
    return [dict(r) for r in con.execute(sql, args).fetchall()]


def 链核列(con: sqlite3.Connection) -> dict:
    """链核位列：批号、拒落证有无、摘要指纹、像落；并查拧花（无证空摘要却像落）。"""
    批号 = 当前批号(con)
    证数 = con.execute("SELECT COUNT(*) c FROM 拒落证 WHERE 批号=?", (批号,)).fetchone()["c"]
    pend = 待落像(con, 批号)
    if pend:
        摘要 = pend["摘要指纹"]
    else:
        row = con.execute(
            "SELECT 摘要指纹 FROM 映像本 WHERE 批号=? ORDER BY 像号 DESC LIMIT 1", (批号,)
        ).fetchone()
        摘要 = row["摘要指纹"] if row else ""
    像落 = con.execute("SELECT COUNT(*) c FROM 映像本 WHERE 态='落'").fetchone()["c"]
    拧花 = con.execute(
        "SELECT COUNT(*) c FROM 映像本 WHERE 态='落' AND (摘要指纹 IS NULL OR 摘要指纹='')"
    ).fetchone()["c"] > 0
    return {
        "批号": 批号,
        "拒落证有无": "有" if 证数 > 0 else "无",
        "摘要指纹": 摘要 or "",
        "像落": 像落,
        "拧花": 拧花,
    }
