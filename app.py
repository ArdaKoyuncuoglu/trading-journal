"""
app.py — Sade premium işlem günlüğü (Streamlit).

Çalıştır:  streamlit run app.py

GÜVENLİK SINIRLARI:
- Emir gönderme / para transferi / hesap işlemi YOKTUR.
- Broker API anahtarı / private key / parola istenmez, saklanmaz.
- Yatırım tavsiyesi üretilmez; yalnızca nesnel istatistik ve grafik.
"""

from __future__ import annotations

import calendar as cal_mod
from datetime import datetime, time

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import analytics
import db
from theme import COLORS, FONT_MONO, inject_css, plotly_layout

C = COLORS

st.set_page_config(page_title="Trading Journal", page_icon="📈", layout="wide")
st.markdown(inject_css(), unsafe_allow_html=True)
db.init_db()


# ── Yardımcılar ─────────────────────────────────────────────────────────────
def fmt_money(x, sign=True):
    if x is None or pd.isna(x):
        return "—"
    if x == float("inf"):
        return "∞"
    s = "+" if (sign and x > 0) else ("-" if x < 0 else "")
    return f"{s}${abs(x):,.2f}"


def color_class(x):
    if x is None or pd.isna(x):
        return "neutral"
    return "up" if x > 0 else ("down" if x < 0 else "neutral")


def arrow(x):
    if x is None or pd.isna(x) or x == 0:
        return ""
    return "▲" if x > 0 else "▼"


def metric_card(label, value, sub="", cls="neutral"):
    sub_html = f'<div class="metric-sub {cls}">{sub}</div>' if sub else ""
    return f"""<div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>{sub_html}</div>"""


def alpha(hex_color, a):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{a})"


# ── Başlık ──────────────────────────────────────────────────────────────────
st.markdown(
    f"""<div style="display:flex;align-items:center;gap:12px;margin-bottom:2px;">
        <span style="font-size:1.6rem;">📈</span>
        <h1 style="margin:0;">Trading Journal</h1>
    </div>
    <p style="color:{C['text_muted']};margin-top:2px;">
        Kapanmış işlemlerini gir, performansını gör. Sadece tarih, sembol, yön ve P&amp;L.
    </p>""",
    unsafe_allow_html=True,
)

df_all = db.load_trades()

# ── Sidebar: filtreler ──────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### Filtreler")
    if df_all.empty:
        st.caption("Henüz işlem yok. “İşlemler” sekmesinden ekle.")
        flt = df_all.copy()
    else:
        min_d, max_d = df_all["date"].min().date(), df_all["date"].max().date()
        dr = st.date_input("Tarih aralığı", (min_d, max_d), min_value=min_d, max_value=max_d)
        sym = st.multiselect("Sembol", sorted(df_all["symbol"].dropna().unique()))
        stp = st.multiselect("Setup", sorted(df_all["setup_tag"].dropna().unique()))
        dirs = st.multiselect("Yön", db.DIRECTIONS)

        flt = df_all.copy()
        if isinstance(dr, (tuple, list)) and len(dr) == 2:
            flt = flt[(flt["date"].dt.date >= dr[0]) & (flt["date"].dt.date <= dr[1])]
        if sym:
            flt = flt[flt["symbol"].isin(sym)]
        if stp:
            flt = flt[flt["setup_tag"].isin(stp)]
        if dirs:
            flt = flt[flt["direction"].isin(dirs)]

    st.markdown("---")
    st.caption(f"Gösterilen: **{len(flt)}** / {len(df_all)} işlem")
    if db.using_persistent_db():
        st.caption("🟢 Kalıcı veritabanı bağlı — verilerin güvende.")
    else:
        st.caption("🟡 Yerel veritabanı (CSV yedek almayı unutma).")


# ── Boş durum ───────────────────────────────────────────────────────────────
def empty_state():
    st.markdown(
        """<div class="empty-state">
            <div class="icon">🗂️</div>
            <h3>Henüz işlem yok</h3>
            <p>“İşlemler” sekmesine geçip ilk işlemini ekle.<br>
               Sadece tarih, sembol, yön ve P&amp;L girmen yeterli.</p>
        </div>""",
        unsafe_allow_html=True,
    )


# ── Dashboard ───────────────────────────────────────────────────────────────
def render_dashboard(df):
    m = analytics.summary(df)
    pf = "∞" if m["profit_factor"] == float("inf") else f"{m['profit_factor']:.2f}"

    row = st.columns(4)
    cards = [
        ("NET P&L", fmt_money(m["net_pnl"]), f"{arrow(m['net_pnl'])} {m['trades']} işlem",
         color_class(m["net_pnl"])),
        ("WIN RATE", f"{m['win_rate']:.0f}%", f"{m['wins']}K / {m['losses']}Z", "neutral"),
        ("PROFIT FACTOR", pf, "kâr / zarar", "up" if m["profit_factor"] >= 1 else "down"),
        ("EXPECTANCY", fmt_money(m["expectancy"]), "işlem başına", color_class(m["expectancy"])),
    ]
    for col, (l, v, s, c) in zip(row, cards):
        col.markdown(metric_card(l, v, s, c), unsafe_allow_html=True)

    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)

    st.markdown('<div class="section-title">Sermaye Eğrisi</div>', unsafe_allow_html=True)
    render_equity(df)

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
    st.markdown('<div class="section-title">Günlük P&L Takvimi</div>', unsafe_allow_html=True)
    render_calendar(df)

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
    st.markdown('<div class="section-title">Analiz</div>', unsafe_allow_html=True)
    tabs = st.tabs(["Sembol", "Setup", "Long vs Short"])
    with tabs[0]:
        render_bar(df, "symbol")
    with tabs[1]:
        render_bar(df, "setup_tag")
    with tabs[2]:
        render_bar(df, "direction")


def render_equity(df):
    ec = analytics.equity_curve(df)
    if ec.empty:
        st.caption("Veri yok.")
        return
    final = ec["cum_pnl"].iloc[-1]
    col = C["profit"] if final >= 0 else C["loss"]
    fig = go.Figure(go.Scatter(
        x=ec["date"], y=ec["cum_pnl"], mode="lines",
        line=dict(color=col, width=2.5, shape="spline"),
        fill="tozeroy", fillcolor=alpha(col, 0.18),
        hovertemplate="%{x|%d.%m.%Y}<br>Kümülatif: $%{y:,.2f}<extra></extra>",
    ))
    fig.update_layout(**plotly_layout(height=340))
    fig.add_hline(y=0, line_color=C["border"], line_width=1)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_calendar(df):
    daily = analytics.daily_pnl(df)
    if daily.empty:
        st.caption("Veri yok.")
        return
    daily["ym"] = daily["day"].dt.to_period("M")
    months = sorted(daily["ym"].unique())
    labels = [p.strftime("%B %Y") for p in months]
    sel = st.selectbox("Ay", labels, index=len(months) - 1, key="cal_month")
    period = months[labels.index(sel)]
    year, month = period.year, period.month

    md = daily[daily["ym"] == period].copy()
    md = md.set_index(md["day"].dt.day)
    pnl_by_day = md["pnl"].to_dict()
    trades_by_day = md["trades"].to_dict()
    max_abs = max((abs(v) for v in pnl_by_day.values()), default=1) or 1

    total = sum(pnl_by_day.values())
    st.markdown(
        f"<div style='font-family:{FONT_MONO};margin-bottom:10px;'>"
        f"<span style='color:{C['text_muted']};font-size:.8rem;'>AY TOPLAMI&nbsp;</span>"
        f"<span class='{color_class(total)}' style='font-weight:700;font-size:1.1rem;'>"
        f"{fmt_money(total)}</span></div>",
        unsafe_allow_html=True,
    )

    weekdays = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
    head = "".join(f'<div class="cal-head">{w}</div>' for w in weekdays)
    cells = ""
    for week in cal_mod.Calendar(firstweekday=0).monthdayscalendar(year, month):
        for day in week:
            if day == 0:
                cells += '<div class="cal-cell cal-empty"></div>'
                continue
            pnl = pnl_by_day.get(day)
            if pnl is None:
                cells += (f'<div class="cal-cell"><div class="cal-day">{day}</div>'
                          f'<div class="cal-pnl" style="color:{C["text_dim"]};">·</div></div>')
                continue
            base = C["profit"] if pnl >= 0 else C["loss"]
            bg = alpha(base, 0.12 + 0.40 * (abs(pnl) / max_abs))
            n = int(trades_by_day.get(day, 0))
            cells += (
                f'<div class="cal-cell" style="background:{bg};border-color:{alpha(base,0.35)};">'
                f'<div class="cal-day">{day}</div>'
                f'<div class="cal-pnl" style="color:{base};">{fmt_money(pnl)}</div>'
                f'<div class="cal-trades">{n} işlem</div></div>'
            )
    st.markdown(f'<div class="cal-grid">{head}{cells}</div>', unsafe_allow_html=True)


def render_bar(df, by):
    g = analytics.group_pnl(df, by)
    g = g[g[by].notna() & (g[by].astype(str) != "")]
    if g.empty:
        st.caption("Bu kırılım için veri yok.")
        return
    labels = g[by].astype(str).str.upper() if by == "direction" else g[by].astype(str)
    colors = [C["profit"] if v >= 0 else C["loss"] for v in g["pnl"]]
    fig = go.Figure(go.Bar(
        x=g["pnl"], y=labels, orientation="h",
        marker=dict(color=colors), text=[fmt_money(v) for v in g["pnl"]],
        textposition="outside", textfont=dict(family=FONT_MONO, color=C["text"]),
        customdata=g[["trades", "win_rate"]],
        hovertemplate="<b>%{y}</b><br>P&L: $%{x:,.2f}<br>İşlem: %{customdata[0]}"
                      "<br>Win: %{customdata[1]:.0f}%<extra></extra>",
    ))
    fig.update_layout(**plotly_layout(height=max(240, 46 * len(g) + 60)))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# ── İşlem formu (sade) ──────────────────────────────────────────────────────
def trade_form(existing=None):
    e = existing or {}
    is_edit = bool(existing)
    p = f"edit_{e.get('id')}" if is_edit else "new"

    with st.form(f"{p}_form", clear_on_submit=not is_edit):
        c1, c2, c3 = st.columns(3)
        d_def, t_def = _split_dt(e.get("date"))
        the_date = c1.date_input("Tarih", d_def, key=f"{p}_d")
        the_time = c1.time_input("Saat", t_def, key=f"{p}_t")
        symbol = c2.selectbox("Sembol", db.DEFAULT_SYMBOLS,
                              index=_idx(db.DEFAULT_SYMBOLS, e.get("symbol")), key=f"{p}_sym")
        direction = c2.selectbox("Yön", db.DIRECTIONS,
                                 index=_idx(db.DIRECTIONS, e.get("direction")), key=f"{p}_dir")
        pnl = c3.number_input("Net P&L ($)",
                              value=float(e["pnl_usd"]) if e.get("pnl_usd") not in (None, "") else 0.0,
                              step=10.0, format="%.2f", key=f"{p}_pnl")
        setup_tag = c3.text_input("Setup (ops.)", e.get("setup_tag") or "", key=f"{p}_setup")

        with st.expander("Ek detaylar (opsiyonel)"):
            cc1, cc2, cc3 = st.columns(3)
            size = cc1.number_input("Size / lot", min_value=0.0,
                                    value=float(e.get("size") or 0.0), step=0.1,
                                    format="%.2f", key=f"{p}_size")
            r_mult = cc2.number_input("R-multiple", value=float(e.get("r_multiple") or 0.0),
                                      step=0.1, format="%.2f", key=f"{p}_r")
            session = cc3.selectbox("Seans", ["(otomatik)"] + db.SESSIONS,
                                    index=_idx(["(otomatik)"] + db.SESSIONS, e.get("session")),
                                    key=f"{p}_sess")
            confidence = st.slider("Güven (1-5)", 1, 5, int(e.get("confidence") or 3), key=f"{p}_conf")
            notes = st.text_area("Notlar", e.get("notes") or "", key=f"{p}_notes")

        submit = st.form_submit_button("💾 Kaydet" if is_edit else "➕ İşlem ekle",
                                       use_container_width=True)

    if submit:
        trade = {
            "date": datetime.combine(the_date, the_time).isoformat(),
            "symbol": symbol, "direction": direction, "pnl_usd": pnl,
            "size": size or None, "r_multiple": r_mult or None,
            "session": None if session == "(otomatik)" else session,
            "setup_tag": setup_tag or None, "confidence": confidence,
            "notes": notes or None,
        }
        if is_edit:
            db.update_trade(e["id"], trade)
            st.success("İşlem güncellendi.")
        else:
            db.add_trade(trade)
            st.success("İşlem eklendi.")
        st.rerun()


def _idx(options, value):
    try:
        return options.index(value) if value in options else 0
    except (ValueError, TypeError):
        return 0


def _split_dt(value):
    if value is not None and not (isinstance(value, float) and pd.isna(value)) and not pd.isna(value):
        dt = pd.to_datetime(value).to_pydatetime()
        return dt.date(), dt.time()
    now = datetime.now()
    return now.date(), now.time().replace(second=0, microsecond=0)


def render_table(df):
    if df.empty:
        st.caption("Filtreye uyan işlem yok.")
        return
    d = analytics.enrich(df).sort_values("date", ascending=False)
    show = d[["id", "date", "symbol", "direction", "pnl_usd", "r_multiple",
              "session", "setup_tag", "confidence"]].copy()
    show["date"] = show["date"].dt.strftime("%d.%m.%Y %H:%M")
    show.columns = ["ID", "Tarih", "Sembol", "Yön", "P&L $", "R", "Seans", "Setup", "Güven"]
    st.dataframe(
        show, use_container_width=True, hide_index=True, height=380,
        column_config={
            "P&L $": st.column_config.NumberColumn(format="$%.2f"),
            "R": st.column_config.NumberColumn(format="%.2f"),
        },
    )


def render_management(df_filtered, df_all):
    st.markdown('<div class="section-title">Yeni İşlem Ekle</div>', unsafe_allow_html=True)
    with st.expander("➕ Form", expanded=df_all.empty):
        trade_form()

    st.markdown('<div class="section-title">İşlemler</div>', unsafe_allow_html=True)
    c1, c2, _ = st.columns([1.6, 1.6, 4])
    c1.download_button("⬇️ CSV yedek indir", db.export_csv(),
                       file_name="trades_backup.csv", mime="text/csv",
                       use_container_width=True, disabled=df_all.empty)
    up = c2.file_uploader("⬆️ CSV içe aktar", type=["csv"], label_visibility="collapsed")
    if up is not None:
        added, skipped = db.import_csv(up)
        st.toast(f"{added} işlem eklendi, {skipped} atlandı.")
        st.rerun()

    render_table(df_filtered)

    if not df_all.empty:
        ids = df_all.sort_values("date", ascending=False)["id"].tolist()
        c1, c2 = st.columns([2, 6])
        sel_id = c1.selectbox("İşlem seç (düzenle/sil)", ids, key="manage_sel")
        row = df_all[df_all["id"] == sel_id].iloc[0].to_dict()

        cc1, cc2 = st.columns(2)
        with cc1:
            with st.expander("✏️ Seçili işlemi düzenle"):
                trade_form(existing=row)
        with cc2:
            st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
            if st.button("🗑️ Seçili işlemi sil", use_container_width=True):
                db.delete_trade(sel_id)
                st.toast("İşlem silindi.")
                st.rerun()

        with st.expander("⚠️ Tüm işlemleri temizle"):
            st.caption("Bu işlem geri alınamaz.")
            if st.button("Tüm verileri sil"):
                db.clear_all()
                st.rerun()


# ── Ana akış ────────────────────────────────────────────────────────────────
tabs = st.tabs(["📊  Dashboard", "📒  İşlemler"])
with tabs[0]:
    empty_state() if df_all.empty else render_dashboard(flt)
with tabs[1]:
    render_management(flt, df_all)

st.markdown(
    f"<p style='color:{C['text_dim']};font-size:0.72rem;text-align:center;margin-top:30px;'>"
    "Tamamen offline mantık · Broker bağlantısı, emir veya API anahtarı yok · "
    "Yalnızca nesnel istatistik.</p>",
    unsafe_allow_html=True,
)
