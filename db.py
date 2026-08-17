"""
db.py — Veri katmanı (SQLAlchemy ile çift modlu).

- Bir `DATABASE_URL` ayarlıysa (Streamlit secrets veya ortam değişkeni) → o
  veritabanını kullanır (ör. Neon/Supabase Postgres). Veri KALICIDIR.
- Ayarlı değilse → yereldeki `journal.db` (SQLite). Geliştirme/yerel kullanım.

GÜVENLİK: Broker bağlantısı, emir gönderimi, API anahtarı veya parola işlemi
YOKTUR. Yalnızca kullanıcının elle girdiği işlemler saklanır.
"""
from __future__ import annotations

import io
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import (
    Column, Float, Integer, LargeBinary, MetaData, Table, Text,
    create_engine, delete, inspect, insert, select, text, update,
)

DB_PATH = Path(__file__).parent / 'journal.db'

DEFAULT_SYMBOLS = ['NAS100', 'SPX500', 'XAUUSD', 'EURUSD', 'GBPUSD']
DIRECTIONS = ['long', 'short']
SESSIONS = ['Asya', 'Londra', 'New York']

COLUMNS = [
    'id', 'date', 'symbol', 'direction', 'pnl_usd', 'size',
    'r_multiple', 'session', 'setup_tag', 'confidence', 'notes',
]


def _database_url() -> str | None:
    """Streamlit secrets veya ortam değişkeninden DATABASE_URL okur."""
    try:
        import streamlit as st
        if 'DATABASE_URL' in st.secrets:
            return st.secrets['DATABASE_URL']
    except Exception:
        pass
    return os.environ.get('DATABASE_URL')


_url = _database_url()
if _url:
    engine = create_engine(_url, pool_pre_ping=True)
else:
    engine = create_engine(f'sqlite:///{DB_PATH}')

metadata = MetaData()

trades = Table(
    'trades', metadata,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('date', Text, nullable=False),
    Column('symbol', Text, nullable=False),
    Column('direction', Text, nullable=False),
    Column('pnl_usd', Float, nullable=False, default=0),
    Column('size', Float, nullable=True),
    Column('r_multiple', Float, nullable=True),
    Column('session', Text, nullable=True),
    Column('setup_tag', Text, nullable=True),
    Column('confidence', Integer, nullable=True),
    Column('notes', Text, nullable=True),
    Column('screenshot', LargeBinary, nullable=True),
)


def init_db():
    metadata.create_all(engine)
    _migrate_screenshot_column()


def _migrate_screenshot_column():
    """Eski (screenshot sütunu olmayan) veritabanlarını sessizce günceller."""
    inspector = inspect(engine)
    if 'trades' not in inspector.get_table_names():
        return
    cols = {c['name'] for c in inspector.get_columns('trades')}
    if 'screenshot' not in cols:
        with engine.begin() as conn:
            col_type = 'BYTEA' if engine.dialect.name == 'postgresql' else 'BLOB'
            conn.execute(text(f'ALTER TABLE trades ADD COLUMN screenshot {col_type}'))


def load_trades() -> pd.DataFrame:
    """Ana işlem listesini döndürür. Görselin kendisini DEĞİL, sadece var olup
    olmadığını (has_screenshot) taşır — performans için görsel baytları ayrı
    fonksiyonlarla (get_screenshot) istenildiğinde çekilir."""
    with engine.connect() as conn:
        rows = conn.execute(select(trades)).mappings().all()
    records = []
    for r in rows:
        rec = {k: r.get(k) for k in COLUMNS}
        rec['has_screenshot'] = r.get('screenshot') is not None
        records.append(rec)
    df = pd.DataFrame(records, columns=COLUMNS + ['has_screenshot'])
    if not df.empty:
        df['date'] = pd.to_datetime(df['date'])
    return df


def insert_trade(row: dict) -> int:
    row = {k: v for k, v in row.items() if k != 'id'}
    with engine.begin() as conn:
        result = conn.execute(insert(trades).values(**row))
        new_id = result.inserted_primary_key[0]
    return new_id


def update_trade(trade_id: int, row: dict):
    row = {k: v for k, v in row.items() if k != 'id'}
    with engine.begin() as conn:
        conn.execute(update(trades).where(trades.c.id == trade_id).values(**row))


def delete_trade(trade_id: int):
    with engine.begin() as conn:
        conn.execute(delete(trades).where(trades.c.id == trade_id))


def set_screenshot(trade_id: int, data: bytes | None):
    """Bir işleme görsel ekler/değiştirir. data=None verilirse görsel silinir."""
    with engine.begin() as conn:
        conn.execute(update(trades).where(trades.c.id == trade_id).values(screenshot=data))


def get_screenshot(trade_id: int) -> bytes | None:
    with engine.connect() as conn:
        row = conn.execute(select(trades.c.screenshot).where(trades.c.id == trade_id)).first()
    return row[0] if row else None


def delete_screenshot(trade_id: int):
    set_screenshot(trade_id, None)


def export_csv() -> bytes:
    df = load_trades().drop(columns=['has_screenshot'])
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode('utf-8')


def import_csv(file) -> int:
    """Yüklenen bir CSV dosyasındaki işlemleri veritabanına ekler.
    Döndürülen değer: eklenen satır sayısı."""
    df = pd.read_csv(file)
    n = 0
    with engine.begin() as conn:
        for _, r in df.iterrows():
            row = {c: r.get(c) for c in COLUMNS if c != 'id'}
            conn.execute(insert(trades).values(**row))
            n += 1
    return n
