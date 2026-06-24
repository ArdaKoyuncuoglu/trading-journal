"""
db.py — Veri katmanı (SQLAlchemy ile çift modlu).

- Bir `DATABASE_URL` ayarlıysa (Streamlit secrets veya ortam değişkeni) → o
  veritabanını kullanır (ör. Neon/Supabase Postgres). Veri KALICIDIR.
- Ayarlı değilse → yereldeki `journal.db` (SQLite). Geliştirme/yerel kullanım.

GÜVENLİK: Broker bağlantısı, emir gönderimi, API anahtarı veya parola işlemi
YOKTUR. Yalnızca kullanıcının elle girdiği işlemler saklanır.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from sqlalchemy import (Column, Float, Integer, MetaData, Table, Text,
                        create_engine, delete, insert, select, update)

DB_PATH = Path(__file__).parent / "journal.db"

# Takip edilen enstrümanlar (genişletilebilir)
DEFAULT_SYMBOLS = ["NAS100", "SPX500", "XAUUSD", "EURUSD", "GBPUSD"]
DIRECTIONS = ["long", "short"]
SESSIONS = ["Asya", "Londra", "New York"]

COLUMNS = [
    "id", "date", "symbol", "direction", "pnl_usd", "size",
    "r_multiple", "session", "setup_tag", "confidence", "notes",
]
_FIELDS = [c for c in COLUMNS if c != "id"]


# ── Bağlantı çözümleme ──────────────────────────────────────────────────────
def _resolve_url() -> str:
    # 1) Streamlit secrets (bulutta önerilen yol)
    try:
        import streamlit as st
        if "DATABASE_URL" in st.secrets:
            return str(st.secrets["DATABASE_URL"])
    except Exception:
        pass
    # 2) Ortam değişkeni
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    # 3) Yerel SQLite
    return f"sqlite:///{DB_PATH}"


def _normalize_url(url: str) -> str:
    # SQLAlchemy için Postgres sürücüsünü netleştir
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


_engine = create_engine(_normalize_url(_resolve_url()), pool_pre_ping=True)

_metadata = MetaData()
trades = Table(
    "trades", _metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("date", Text, nullable=False),
    Column("symbol", Text, nullable=False),
    Column("direction", Text, nullable=False),
    Column("pnl_usd", Float, nullable=False),
    Column("size", Float),
    Column("r_multiple", Float),
    Column("session", Text),
    Column("setup_tag", Text),
    Column("confidence", Integer),
    Column("notes", Text),
)


def using_persistent_db() -> bool:
    """Kalıcı (harici) bir veritabanı mı kullanılıyor?"""
    return _engine.dialect.name != "sqlite"


def init_db() -> None:
    _metadata.create_all(_engine)


# ── Türetme ─────────────────────────────────────────────────────────────────
def guess_session(dt) -> str:
    h = dt.hour
    if 0 <= h < 8:
        return "Asya"
    if 8 <= h < 13:
        return "Londra"
    return "New York"


def _normalize(trade: dict) -> dict:
    t = {f: trade.get(f) for f in _FIELDS}
    if not t.get("session"):
        try:
            t["session"] = guess_session(pd.to_datetime(t["date"]).to_pydatetime())
        except Exception:
            t["session"] = None
    # numpy/pandas tiplerini saf Python'a çevir (Postgres uyumu için)
    for k, v in list(t.items()):
        if v is not None and hasattr(v, "item"):
            t[k] = v.item()
    return t


# ── CRUD ────────────────────────────────────────────────────────────────────
def add_trade(trade: dict) -> int | None:
    t = _normalize(trade)
    with _engine.begin() as conn:
        res = conn.execute(insert(trades).values(**t))
        try:
            return int(res.inserted_primary_key[0])
        except Exception:
            return None


def update_trade(trade_id: int, trade: dict) -> None:
    t = _normalize(trade)
    with _engine.begin() as conn:
        conn.execute(update(trades).where(trades.c.id == trade_id).values(**t))


def delete_trade(trade_id: int) -> None:
    with _engine.begin() as conn:
        conn.execute(delete(trades).where(trades.c.id == trade_id))


def clear_all() -> None:
    with _engine.begin() as conn:
        conn.execute(delete(trades))


def load_trades() -> pd.DataFrame:
    try:
        df = pd.read_sql(select(trades), _engine)
    except Exception:
        init_db()
        df = pd.read_sql(select(trades), _engine)
    if df.empty:
        return pd.DataFrame(columns=COLUMNS)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    # pandas 3.x (PyArrow tabanlı) uyumu: kolonları saf NumPy tiplerine sabitle
    for c in ("pnl_usd", "size", "r_multiple", "confidence"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in ("symbol", "direction", "session", "setup_tag", "notes"):
        if c in df.columns:
            df[c] = df[c].astype(object)
    return df.sort_values("date").reset_index(drop=True)


# ── CSV içe / dışa (ek yedek) ───────────────────────────────────────────────
def export_csv() -> bytes:
    return load_trades().to_csv(index=False).encode("utf-8")


def import_csv(file) -> tuple[int, int]:
    df = pd.read_csv(file)
    added, skipped = 0, 0
    for _, row in df.iterrows():
        try:
            trade = {c: (row[c] if c in df.columns and pd.notna(row[c]) else None)
                     for c in _FIELDS}
            if not trade.get("symbol") or trade.get("pnl_usd") is None:
                skipped += 1
                continue
            add_trade(trade)
            added += 1
        except Exception:
            skipped += 1
    return added, skipped
