"""
app.py — Sade premium işlem günlüğü (Streamlit).

Çalıştır:  streamlit run app.py

GÜVENLİK SINIRLARI:
- Emir gönderme / para transferi / hesap işlemi YOKTUR.
- Broker API anahtarı / private key / parola istenmez, saklanmaz.
- Yatırım tavsiyesi üretilmez; yalnızca nesnel istatistik ve grafik.
"""
from __future__ import annotations

from datetime import datetime, date, time

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import analytics
import db
from theme import COLORS, FONT_MONO, inject_css, plotly_layout

C = COLORS

st.set_page_config(page_title='Trading Journal', page_icon='📈', layout='wide')
st.markdown(inject_css(), unsafe_allow_html=True)
db.init_db()


# ------------------------------------------------------------------ helpers

def fmt_money(x, sign=True) -> str:
    x = float(x or 0)
    prefix = '+' if sign and x > 0 else ('-' if x < 0 else '')
    return f'{prefix}${abs(x):,.2f}'


def color_class(x) -> str:
    x = float(x or 0)
    if x > 0:
        return 'up'
    if x < 0:
        return 'down'
    return 'neutral'


def arrow(x) -> str:
    x = float(x or 0)
    if x > 0:
        return '▲'
    if x < 0:
        return '▼'
    return '–'


def metric_card(label, value, sub='', cls='neutral') -> str:
    sub_html = f'<div class="metric-sub {cls}">{sub}</div>' if sub else ''
    return f'''<div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>{sub_html}</div>'''


def alpha(hex_color, a) -> str:
    h = hex_color.lstrip('#')
    r = int(h[0:2], 16)
    g = int(h[2:4], 16)
    b = int(h[4:6], 16)
    return f'rgba({r},{g},{b},{a})'


def _idx(options, value):
    try:
        if value in options:
            return options.index(value)
        return 0
    except (ValueError, TypeError):
        return 0


def _split_dt(value):
    """Verilen değeri (date, time) çiftine ayırır; yoksa şimdiki zamanı döndürür."""
    if value is None or pd.isna(value):
        now = datetime.now()
        return now.date(), now.time().replace(microsecond=0)
    if isinstance(value, str):
        value = pd.to_datetime(value)
    if isinstance(value, pd.Timestamp):
        value = value.to_pydatetime()
    return value.date(), value.time().replace(microsecond=0)


# ------------------------------------------------------------------ header

st.markdown(f'''<div style="display:flex;align-items:center;gap:12px;margin-bottom:2px;">
        <span style="font-size:1.6rem;">📈</span>
        <h1 style="margin:0;">Trading Journal</h1>
    </div>
    <p style="color:{C['text_muted']};margin-top:2px;">
        Kapanmış işlemlerini gir, performansını gör. Sadece tarih, sembol, yön ve P&amp;L.
    </p>''', unsafe_allow_html=True)

df_all = db.load_trades()

with st.sidebar:
    st.markdown('### Filtreler')
    if df_all.empty:
        st.caption('Henüz işlem yok. “İşlemler” sekmesinden ekle.')
        flt = df_all.copy()
    else:
        min_d, max_d = df_all['date'].min().date(), df_all['date'].max().date()
        dr = st.date_input('Tarih aralığı', (min_d, max_d), min_value=min_d, max_value=max_d)
        sym = st.multiselect('Sembol', sorted(df_all['symbol'].dropna().unique()))
        stp = st.multiselect('Setup', sorted(df_all['setup_tag'].dropna().unique()))
        dirs = st.multiselect('Yön', db.DIRECTIONS)

        flt = df_all.copy()
        if isinstance(dr, (tuple, list)) and len(dr) == 2:
            flt = flt[(flt['date'].dt.date >= dr[0]) & (flt['date'].dt.date <= dr[1])]
        if sym:
            flt = flt[flt['symbol'].isin(sym)]
        if stp:
            flt = flt[flt['setup_tag'].isin(stp)]
        if dirs:
            flt = flt[flt['direction'].isin(dirs)]

    st.markdown('---')
    st.caption(f'Gösterilen: **{len(flt)}** / {len(df_all)} işlem')


# ------------------------------------------------------------------ dashboard

def empty_state():
    st.markdown('''<div class="empty-state">
            <div class="icon">🗂️</div>
            <h3>Henüz işlem yok</h3>
            <p>“İşlemler” sekmesine geçip ilk işlemini ekle.<br>
               Sadece tarih, sembol, yön ve P&amp;L girmen yeterli.</p>
        </div>''', unsafe_allow_html=True)


def render_dashboard(df):
    m = analytics.summary(df)
    pf = '∞' if m['profit_factor'] == float('inf') else f"{m['profit_factor']:.2f}"

    cards = [
        ('NET P&L', fmt_money(m['net_pnl']), f"{arrow(m['net_pnl'])} {m['trades']} işlem", color_class(m['net_pnl'])),
        ('WIN RATE', f"{m['win_rate']:.0f}%", f"{m['wins']}K / {m['losses']}Z", 'neutral'),
        ('PROFIT FACTOR', pf, 'kâr / zarar', 'up' if m['profit_factor'] >= 1 else 'down'),
        ('EXPECTANCY', fmt_money(m['expectancy']), 'işlem başına', color_class(m['expectancy'])),
    ]
    row = st.columns(4)
    for col, (l, v, s, c) in zip(row, cards):
        with col:
            st.markdown(metric_card(l, v, s, c), unsafe_allow_html=True)

    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
    st.markdown('<div class="section-title">Sermaye Eğrisi</div>', unsafe_allow_html=True)
    render_equity(df)

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
    st.markdown('<div class="section-title">Günlük P&L Takvimi</div>', unsafe_allow_html=True)
    render_calendar(df)

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
    st.markdown('<div class="section-title">Analiz</div>', unsafe_allow_html=True)
    tabs = st.tabs(['Sembol', 'Setup', 'Long vs Short'])
    with tabs[0]:
        render_bar(df, 'symbol')
    with tabs[1]:
        render_bar(df, 'setup_tag')
    with tabs[2]:
        render_bar(df, 'direction')


def render_equity(df):
    ec = analytics.equity_curve(df)
    if ec.empty:
        st.caption('Veri yok.')
        return
    final = ec['cum_pnl'].iloc[-1]
    col = C['profit'] if final >= 0 else C['loss']
    fig = go.Figure(go.Scatter(
        x=ec['date'], y=ec['cum_pnl'], mode='lines',
        line=dict(color=col, width=2.5, shape='spline'),
        fill='tozeroy', fillcolor=alpha(col, 0.18),
        hovertemplate='%{x|%d.%m.%Y}<br>Kümülatif: $%{y:,.2f}<extra></extra>',
    ))
    fig.update_layout(**plotly_layout(height=280))
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


def render_calendar(df):
    daily = analytics.daily_pnl(df)
    if daily.empty:
        st.caption('Veri yok.')
        return
    daily['ym'] = daily['day'].dt.to_period('M')
    months = sorted(daily['ym'].unique())
    labels = [m.strftime('%B %Y') for m in months]
    idx = st.selectbox('Ay', range(len(months)), format_func=lambda i: labels[i], index=len(months) - 1)
    ym = months[idx]

    month_data = {row['day'].date(): row for _, row in daily[daily['ym'] == ym].iterrows()}
    first_day = ym.to_timestamp()
    days_in_month = ym.to_timestamp('M').days_in_month if hasattr(ym.to_timestamp('M'), 'days_in_month') else pd.Period(ym, freq='M').days_in_month

    weekday_names = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz']
    head_html = ''.join(f'<div class="cal-head">{w}</div>' for w in weekday_names)

    lead_blanks = first_day.weekday()  # 0 = Pazartesi
    cells = ['<div class="cal-empty"></div>'] * lead_blanks

    for day_num in range(1, days_in_month + 1):
        d = date(ym.year, ym.month, day_num)
        row = month_data.get(d)
        if row is not None:
            pnl = row['pnl']
            trades_n = int(row['trades'])
            cls = color_class(pnl)
            cells.append(f'''<div class="cal-cell">
                <div class="cal-day">{day_num}</div>
                <div class="cal-pnl {cls}">{fmt_money(pnl)}</div>
                <div class="cal-trades">{trades_n} işlem</div>
            </div>''')
        else:
            cells.append(f'''<div class="cal-cell">
                <div class="cal-day">{day_num}</div>
            </div>''')

    st.markdown(f'<div class="cal-grid">{head_html}{"".join(cells)}</div>', unsafe_allow_html=True)


def render_bar(df, by):
    g = analytics.group_pnl(df, by)
    g = g[g[by].notna() & (g[by].astype(str) != '')]
    if g.empty:
        st.caption('Bu kırılım için veri yok.')
        return
    labels = g[by].astype(str).str.upper() if by == 'direction' else g[by].astype(str)
    colors = [C['profit'] if v >= 0 else C['loss'] for v in g['pnl']]
    fig = go.Figure(go.Bar(
        x=labels, y=g['pnl'], marker_color=colors,
        hovertemplate='%{x}<br>P&L: $%{y:,.2f}<extra></extra>',
        text=[f'{wr:.0f}%' for wr in g['win_rate']],
        textposition='outside',
    ))
    fig.update_layout(**plotly_layout(height=280))
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


# ------------------------------------------------------------------ trade form

def trade_form(existing=None):
    e = existing or {}
    is_edit = bool(existing)
    p = f"edit_{e.get('id')}" if is_edit else 'new'

    with st.form(f'{p}_form', clear_on_submit=not is_edit):
        c1, c2, c3 = st.columns(3)
        d_def, t_def = _split_dt(e.get('date'))
        the_date = c1.date_input('Tarih', d_def, key=f'{p}_d')
        the_time = c1.time_input('Saat', t_def, key=f'{p}_t')
        symbol = c2.selectbox('Sembol', db.DEFAULT_SYMBOLS, index=_idx(db.DEFAULT_SYMBOLS, e.get('symbol')), key=f'{p}_sym')
        direction = c2.selectbox('Yön', db.DIRECTIONS, index=_idx(db.DIRECTIONS, e.get('direction')), key=f'{p}_dir')
        pnl = c3.number_input('Net P&L ($)', value=float(e['pnl_usd']) if e.get('pnl_usd') not in (None, '') else 0.0, step=10.0, format='%.2f', key=f'{p}_pnl')
        setup_tag = c3.text_input('Setup (ops.)', e.get('setup_tag') or '', key=f'{p}_setup')

        with st.expander('Ek detaylar (opsiyonel)'):
            cc1, cc2, cc3 = st.columns(3)
            size = cc1.number_input('Size / lot', min_value=0.0, value=float(e.get('size') or 0), step=0.1, format='%.2f', key=f'{p}_size')
            r_mult = cc2.number_input('R-multiple', value=float(e.get('r_multiple') or 0), step=0.1, format='%.2f', key=f'{p}_r')
            session = cc3.selectbox('Seans', ['(otomatik)'] + db.SESSIONS, index=_idx(['(otomatik)'] + db.SESSIONS, e.get('session')), key=f'{p}_sess')
            confidence = st.slider('Güven (1-5)', 1, 5, int(e.get('confidence') or 3), key=f'{p}_conf')
            notes = st.text_area('Notlar', e.get('notes') or '', key=f'{p}_notes')

        st.markdown('##### 🖼️ Grafik ekran görüntüsü (opsiyonel)')
        if is_edit and e.get('has_screenshot'):
            st.caption('Mevcut bir görsel kayıtlı. Yeni dosya seçersen üzerine yazılır.')
            remove_shot = st.checkbox('Mevcut görseli sil', key=f'{p}_rmshot')
        else:
            remove_shot = False
        shot_file = st.file_uploader('Görsel (png/jpg)', type=['png', 'jpg', 'jpeg'], key=f'{p}_shot', label_visibility='collapsed')

        submit = st.form_submit_button('💾 Kaydet' if is_edit else '➕ İşlem ekle', use_container_width=True)

    if submit:
        dt = datetime.combine(the_date, the_time)
        sess = None if session == '(otomatik)' else session
        if sess is None:
            hour = dt.hour
            if 0 <= hour < 8:
                sess = 'Asya'
            elif 8 <= hour < 13:
                sess = 'Londra'
            else:
                sess = 'New York'
        row = dict(
            date=dt.isoformat(), symbol=symbol, direction=direction,
            pnl_usd=pnl, size=size or None, r_multiple=r_mult or None,
            session=sess, setup_tag=setup_tag or None,
            confidence=int(confidence), notes=notes or None,
        )
        if is_edit:
            db.update_trade(e['id'], row)
            trade_id = e['id']
            st.success('İşlem güncellendi.')
        else:
            trade_id = db.insert_trade(row)
            st.success('İşlem eklendi.')

        if shot_file is not None:
            db.set_screenshot(trade_id, shot_file.getvalue())
        elif remove_shot:
            db.delete_screenshot(trade_id)

        st.rerun()


def render_table(df):
    if df.empty:
        st.caption('Filtreye uyan işlem yok.')
        return
    d = analytics.enrich(df).sort_values('date', ascending=False)
    show = d[['id', 'date', 'symbol', 'direction', 'pnl_usd', 'r_multiple', 'session', 'setup_tag', 'confidence']].copy()
    show['date'] = show['date'].dt.strftime('%d.%m.%Y %H:%M')
    show.columns = ['ID', 'Tarih', 'Sembol', 'Yön', 'P&L $', 'R', 'Seans', 'Setup', 'Güven']
    st.dataframe(
        show, use_container_width=True, hide_index=True, height=380,
        column_config={
            'P&L $': st.column_config.NumberColumn(format='$%.2f'),
            'R': st.column_config.NumberColumn(format='%.2f'),
        },
    )

    with st.expander('🗑️ İşlem sil'):
        if len(d):
            options = {f"#{r['id']} · {r['date'].strftime('%d.%m.%Y')} · {r['symbol']} · {fmt_money(r['pnl_usd'])}": r['id'] for _, r in d.iterrows()}
            choice = st.selectbox('Silinecek işlem', list(options.keys()))
            if st.button('Sil', type='primary'):
                db.delete_trade(options[choice])
                st.success('İşlem silindi.')
                st.rerun()

    with st.expander('✏️ İşlem düzenle / görsel ekle'):
        if len(d):
            options = {f"#{r['id']} · {r['date'].strftime('%d.%m.%Y')} · {r['symbol']} · {fmt_money(r['pnl_usd'])}": r['id'] for _, r in d.iterrows()}
            choice = st.selectbox('Düzenlenecek işlem', list(options.keys()), key='edit_pick')
            edit_id = options[choice]
            row = d[d['id'] == edit_id].iloc[0].to_dict()
            trade_form(existing=row)
        else:
            st.caption('Düzenlenecek işlem yok.')

    render_trade_detail(d)


def render_trade_detail(d):
    st.markdown('<div class="section-title">🔍 İşlem Detayı</div>', unsafe_allow_html=True)
    if d.empty:
        st.caption('Henüz işlem yok.')
        return

    options = {f"#{r['id']} · {r['date'].strftime('%d.%m.%Y')} · {r['symbol']} · {fmt_money(r['pnl_usd'])}": r['id'] for _, r in d.iterrows()}
    choice = st.selectbox('İncelemek istediğin işlem', list(options.keys()), key='detail_pick')
    trade_id = options[choice]
    row = d[d['id'] == trade_id].iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(metric_card('TARİH', row['date'].strftime('%d.%m.%Y %H:%M')), unsafe_allow_html=True)
    c2.markdown(metric_card('SEMBOL / YÖN', f"{row['symbol']} · {row['direction'].upper()}"), unsafe_allow_html=True)
    c3.markdown(metric_card('NET P&L', fmt_money(row['pnl_usd']), cls=color_class(row['pnl_usd'])), unsafe_allow_html=True)
    r_val = row.get('r_multiple')
    c4.markdown(metric_card('R-MULTIPLE', f"{r_val:.2f}R" if pd.notna(r_val) else '—'), unsafe_allow_html=True)

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    st.markdown('##### 📝 Notlar')
    notes = row.get('notes')
    if notes and str(notes).strip():
        st.markdown(f'''<div class="metric-card" style="white-space:pre-wrap;line-height:1.5;">{notes}</div>''', unsafe_allow_html=True)
    else:
        st.caption('Bu işlem için not girilmemiş.')

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

    st.markdown('##### 🖼️ Grafik Görseli')
    if row.get('has_screenshot'):
        data = db.get_screenshot(trade_id)
        if data:
            st.image(data, use_container_width=True)
        else:
            st.caption('Görsel bulunamadı.')
    else:
        st.caption('Bu işlem için görsel eklenmemiş. Yukarıdaki "✏️ İşlem düzenle" bölümünden ekleyebilirsin.')


def render_management(df_filtered, df_all):
    st.markdown('<div class="section-title">Yeni İşlem Ekle</div>', unsafe_allow_html=True)
    with st.expander('➕ Form', expanded=df_all.empty):
        trade_form()

    st.markdown('<div class="section-title">İşlemler</div>', unsafe_allow_html=True)
    c1, c2, _ = st.columns([1.6, 1.6, 4])
    c1.download_button('⬇️ CSV yedek indir', db.export_csv(), file_name='trades_backup.csv', mime='text/csv', use_container_width=True, disabled=df_all.empty)
    up = c2.file_uploader('⬆️ CSV içe aktar', type=['csv'], label_visibility='collapsed')
    if up is not None:
        n = db.import_csv(up)
        st.success(f'{n} işlem içe aktarıldı.')
        st.rerun()

    render_table(df_filtered)


# ------------------------------------------------------------------ layout

tabs = st.tabs(['📊  Dashboard', '📒  İşlemler'])
with tabs[0]:
    if df_all.empty:
        empty_state()
    else:
        render_dashboard(flt)
with tabs[1]:
    render_management(flt, df_all)

st.markdown(
    f"<p style='color:{C['text_dim']};font-size:0.72rem;text-align:center;margin-top:30px;'>"
    "Tamamen offline mantık · Broker bağlantısı, emir veya API anahtarı yok · Yalnızca nesnel istatistik.</p>",
    unsafe_allow_html=True,
)
