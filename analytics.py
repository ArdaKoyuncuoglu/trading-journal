"""
analytics.py — Metrikler. Sade sürüm (fiyat yok, P&L doğrudan girilir).

Yalnızca nesnel istatistik üretir; yatırım tavsiyesi YOKTUR.
R-multiple kullanıcı isterse elle girer (opsiyonel).
"""

from __future__ import annotations

import pandas as pd


def enrich(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()
    d = df.copy()
    d["pnl_usd"] = pd.to_numeric(d["pnl_usd"], errors="coerce").fillna(0.0)
    d["r_multiple"] = pd.to_numeric(d.get("r_multiple"), errors="coerce")

    def _outcome(p):
        if p > 0:
            return "win"
        if p < 0:
            return "loss"
        return "breakeven"

    d["outcome"] = d["pnl_usd"].apply(_outcome)
    d["day"] = d["date"].dt.date
    d["weekday"] = d["date"].dt.day_name()
    return d


def _max_drawdown(equity: pd.Series) -> float:
    if equity.empty:
        return 0.0
    return float((equity - equity.cummax()).min())


def _streaks(outcomes: list[str]) -> tuple[int, int]:
    best_win = best_loss = cur_win = cur_loss = 0
    for o in outcomes:
        if o == "win":
            cur_win += 1
            cur_loss = 0
        elif o == "loss":
            cur_loss += 1
            cur_win = 0
        else:
            cur_win = cur_loss = 0
        best_win = max(best_win, cur_win)
        best_loss = max(best_loss, cur_loss)
    return best_win, best_loss


def summary(df: pd.DataFrame) -> dict:
    empty = {
        "net_pnl": 0.0, "trades": 0, "win_rate": 0.0, "profit_factor": 0.0,
        "expectancy": 0.0, "avg_r": 0.0, "max_drawdown": 0.0,
        "win_streak": 0, "loss_streak": 0, "wins": 0, "losses": 0,
        "avg_win": 0.0, "avg_loss": 0.0,
    }
    if df.empty:
        return empty

    d = enrich(df)
    pnl = d["pnl_usd"]
    wins = d[d["outcome"] == "win"]
    losses = d[d["outcome"] == "loss"]
    gross_profit = wins["pnl_usd"].sum()
    gross_loss = abs(losses["pnl_usd"].sum())
    n = len(d)

    win_rate = len(wins) / n * 100 if n else 0.0
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 \
        else (float("inf") if gross_profit > 0 else 0.0)
    avg_r = d["r_multiple"].dropna().mean()
    avg_r = float(avg_r) if pd.notna(avg_r) else 0.0
    win_streak, loss_streak = _streaks(d["outcome"].tolist())

    return {
        "net_pnl": float(pnl.sum()),
        "trades": int(n),
        "win_rate": float(win_rate),
        "profit_factor": float(profit_factor),
        "expectancy": float(pnl.mean()) if n else 0.0,
        "avg_r": avg_r,
        "max_drawdown": _max_drawdown(pnl.cumsum()),
        "win_streak": int(win_streak),
        "loss_streak": int(loss_streak),
        "wins": int(len(wins)),
        "losses": int(len(losses)),
        "avg_win": float(wins["pnl_usd"].mean()) if len(wins) else 0.0,
        "avg_loss": float(losses["pnl_usd"].mean()) if len(losses) else 0.0,
    }


def equity_curve(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["date", "cum_pnl", "pnl_usd"])
    d = enrich(df).sort_values("date")
    d["cum_pnl"] = d["pnl_usd"].cumsum()
    return d[["date", "cum_pnl", "pnl_usd"]]


def daily_pnl(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["day", "pnl", "trades"])
    d = enrich(df)
    g = d.groupby("day").agg(pnl=("pnl_usd", "sum"), trades=("pnl_usd", "size")).reset_index()
    g["day"] = pd.to_datetime(g["day"])
    return g


def group_pnl(df: pd.DataFrame, by: str) -> pd.DataFrame:
    if df.empty or by not in df.columns:
        return pd.DataFrame(columns=[by, "pnl", "trades", "win_rate"])
    d = enrich(df)
    g = d.groupby(by).agg(
        pnl=("pnl_usd", "sum"),
        trades=("pnl_usd", "size"),
        wins=("outcome", lambda s: int((s == "win").sum())),
    ).reset_index()
    # Tipleri NumPy float'a sabitle (pandas 3.x PyArrow çakışmasını önler)
    g["pnl"] = pd.to_numeric(g["pnl"], errors="coerce").astype(float)
    g["trades"] = pd.to_numeric(g["trades"], errors="coerce").astype(float)
    g["wins"] = pd.to_numeric(g["wins"], errors="coerce").astype(float)
    g["win_rate"] = (g["wins"] / g["trades"].replace(0, float("nan")) * 100).fillna(0.0)
    return g.sort_values("pnl")
