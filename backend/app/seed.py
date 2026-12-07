from __future__ import annotations

import os
from pathlib import Path

from app.db import connect, data_dir


DDL = """
CREATE TABLE IF NOT EXISTS 元(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS 目标匣(
  件号 TEXT PRIMARY KEY, 件名 TEXT, 架构文 TEXT, 态 TEXT
);
CREATE TABLE IF NOT EXISTS 符号簿(
  符号 TEXT PRIMARY KEY, 名文 TEXT, 件号 TEXT, 址值 TEXT, 态 TEXT
);
CREATE TABLE IF NOT EXISTS 重定位笺(
  笺号 TEXT PRIMARY KEY, 符号 TEXT, 偏移 TEXT, 态 TEXT
);
CREATE TABLE IF NOT EXISTS 映像本(
  像号 TEXT PRIMARY KEY, 入口址 TEXT, 字节长 INTEGER, 态 TEXT,
  批号 TEXT, 摘要指纹 TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 段映轨(
  轨号 TEXT PRIMARY KEY, 像号 TEXT, 段名 TEXT, 起址 TEXT, 结果文 TEXT
);
CREATE TABLE IF NOT EXISTS 装载谱(
  谱号 TEXT PRIMARY KEY, 像号 TEXT, 符数 INTEGER, 重定条数 INTEGER
);
CREATE TABLE IF NOT EXISTS 拒落证(
  证号 TEXT PRIMARY KEY, 批号 TEXT, 像号 TEXT, 因码 TEXT
);
"""


def _确保列(con, 表: str, 列: str, 定义: str) -> None:
    已有 = {r["name"] for r in con.execute(f"PRAGMA table_info({表})")}
    if 列 not in 已有:
        con.execute(f"ALTER TABLE {表} ADD COLUMN {列} {定义}")


def _确保元键(con, 键: str, 值: str) -> None:
    if not con.execute("SELECT 1 FROM 元 WHERE 键=?", (键,)).fetchone():
        con.execute("INSERT INTO 元(键,值) VALUES(?,?)", (键, 值))


def 初始化库() -> None:
    data_dir().mkdir(parents=True, exist_ok=True)
    con = connect()
    con.executescript(DDL)
    _确保列(con, "映像本", "批号", "TEXT")
    _确保列(con, "映像本", "摘要指纹", "TEXT DEFAULT ''")
    _确保元键(con, "序号", "0")
    _确保元键(con, "半截脏", "0")
    _确保元键(con, "下一址", "4096")
    _确保元键(con, "批序号", "1")
    _确保元键(con, "证序号", "0")
    fx = Path(os.environ.get("预置目录", str(Path(__file__).resolve().parents[2] / "fixtures")))
    pref = fx / "预置件.json"
    if pref.exists():
        raw = pref.read_text(encoding="utf-8")
    else:
        raw = '[{"件名":"boot.o","架构文":"amd64","符号":["_start","init"]}]'
    con.execute(
        "INSERT INTO 元(键,值) VALUES('预置件',?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (raw,),
    )
    # seed 待落像无摘要：落盘入口开着、摘要指纹空串，等拒落闸拦
    if not con.execute("SELECT 1 FROM 映像本 LIMIT 1").fetchone():
        from app.modules.封印拒落像 import no_seal_gate

        no_seal_gate.确保待落像(con, no_seal_gate.当前批号(con))
    con.commit()
    con.close()
