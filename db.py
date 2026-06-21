"""
db.py — Veri katmanı (SQLite). Sade sürüm.

GÜVENLİK: Yalnızca yerel/sunucudaki `journal.db` dosyasına yazar/okur.
Broker bağlantısı, emir gönderimi, API anahtarı veya parola işlemi YOKTUR.
Kullanıcı işlemlerini ELLE girer; giriş/çıkış fiyatı gerekmez, P&L doğrudan girilir.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).parent / "journal.db"

# Takip edilen enstrümanlar (genişletilebilir)
DEFAULT_SYMBOLS = ["NAS100", "SPX500", "XAUUSD", "EURUSD", "GBPUSD"]
DIRECTIONS = ["long", "short"]
SESSIONS = ["Asya", "Londra", "New York"]

# Basit şema — sadece gerekli alanlar
COLUMNS = [
    "id", "date", "symbol", "direction", "pnl_usd", "size",
    "r_multiple", "session", "setup_tag", "confidence", "notes",
]


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS trades (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                date        TEXT NOT NULL,
                symbol      TEXT NOT NULL,
                direction   TEXT NOT NULL,
                pnl_usd     REAL NOT NULL,
                size        REAL,
                r_multiple  REAL,
                session     TEXT,
                setup_tag   TEXT,
                confidence  INTEGER,
                notes       TEXT
            )
            """
        )


def guess_session(dt: datetime) -> str:
    """İşlem saatine göre seansı kabaca tahmin et."""
    h = dt.hour
    if 0 <= h < 8:
        return "Asya"
    if 8 <= h < 13:
        return "Londra"
    return "New York"


def _normalize(trade: dict) -> dict:
    t = dict(trade)
    if not t.get("session"):
        try:
            t["session"] = guess_session(pd.to_datetime(t["date"]).to_pydatetime())
        except Exception:
            t["session"] = None
    return t


def add_trade(trade: dict) -> int:
    t = _normalize(trade)
    fields = [c for c in COLUMNS if c != "id"]
    placeholders = ", ".join("?" for _ in fields)
    with get_conn() as conn:
        cur = conn.execute(
            f"INSERT INTO trades ({', '.join(fields)}) VALUES ({placeholders})",
            [t.get(f) for f in fields],
        )
        return cur.lastrowid


def update_trade(trade_id: int, trade: dict) -> None:
    t = _normalize(trade)
    fields = [c for c in COLUMNS if c != "id"]
    assignments = ", ".join(f"{f} = ?" for f in fields)
    with get_conn() as conn:
        conn.execute(
            f"UPDATE trades SET {assignments} WHERE id = ?",
            [t.get(f) for f in fields] + [trade_id],
        )


def delete_trade(trade_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM trades WHERE id = ?", (trade_id,))


def clear_all() -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM trades")


def load_trades() -> pd.DataFrame:
    with get_conn() as conn:
        df = pd.read_sql_query("SELECT * FROM trades", conn)
    if df.empty:
        return pd.DataFrame(columns=COLUMNS)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.sort_values("date").reset_index(drop=True)
    return df


# ── CSV içe / dışa (yedek için) ─────────────────────────────────────────────
def export_csv() -> bytes:
    return load_trades().to_csv(index=False).encode("utf-8")


def import_csv(file) -> tuple[int, int]:
    df = pd.read_csv(file)
    added, skipped = 0, 0
    for _, row in df.iterrows():
        try:
            trade = {c: (row[c] if c in df.columns and pd.notna(row[c]) else None)
                     for c in COLUMNS if c != "id"}
            if not trade.get("symbol") or trade.get("pnl_usd") is None:
                skipped += 1
                continue
            add_trade(trade)
            added += 1
        except Exception:
            skipped += 1
    return added, skipped
