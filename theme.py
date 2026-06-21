"""
theme.py — Tüm görsel sabitler tek yerde.

Renkler, fontlar, kart stilleri ve Plotly template'i burada toplanır.
Uygulamanın hiçbir yerinde "elle" renk kodu yazılmaz; her şey buradan gelir.
"""

# ─────────────────────────────────────────────────────────────────────────────
# RENK PALETİ
# ─────────────────────────────────────────────────────────────────────────────
COLORS = {
    "bg":          "#0B0E14",   # derin lacivert-siyah arka plan
    "bg_soft":     "#0E121A",   # hafif farklı zemin (sidebar vb.)
    "surface":     "#151A23",   # kart yüzeyi
    "surface_2":   "#1B2230",   # ikincil yüzey / hover
    "border":      "#222936",   # ince kenarlık
    "profit":      "#3DDC97",   # kâr — buz yeşili/teal
    "profit_soft": "#1E3A30",   # kâr için soluk dolgu
    "loss":        "#FF5C7C",   # zarar — pembe-kırmızı
    "loss_soft":   "#3A1F28",   # zarar için soluk dolgu
    "accent":      "#3DDC97",   # ana vurgu (kârla aynı teal)
    "text":        "#E6E9EF",   # nötr metin
    "text_muted":  "#8B93A7",   # soluk metin
    "text_dim":    "#5A6175",   # çok soluk (eksen/ızgara)
    "neutral":     "#8B93A7",   # breakeven
}

# Grafik paletleri (kategorik seriler için)
CHART_PALETTE = ["#3DDC97", "#5AB3FF", "#C792EA", "#FFB454", "#FF5C7C", "#73DACA", "#82AAFF"]

# ─────────────────────────────────────────────────────────────────────────────
# TİPOGRAFİ
# ─────────────────────────────────────────────────────────────────────────────
FONT_SANS = "'Inter', -apple-system, BlinkMacSystemFont, sans-serif"
FONT_MONO = "'JetBrains Mono', 'SF Mono', Menlo, monospace"

RADIUS = "14px"


# ─────────────────────────────────────────────────────────────────────────────
# GLOBAL CSS — Streamlit'in varsayılan görünümünü tamamen ezer
# ─────────────────────────────────────────────────────────────────────────────
def inject_css() -> str:
    c = COLORS
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

/* ---- Genel zemin ---- */
.stApp {{
    background: {c['bg']};
    color: {c['text']};
    font-family: {FONT_SANS};
}}
#MainMenu, footer, header {{ visibility: hidden; }}
.block-container {{ padding-top: 2rem; padding-bottom: 3rem; max-width: 1380px; }}

/* ---- Tipografi ---- */
h1, h2, h3, h4 {{
    font-family: {FONT_SANS};
    color: {c['text']};
    letter-spacing: -0.02em;
    font-weight: 700;
}}
h1 {{ font-size: 1.9rem; font-weight: 800; }}
.stMarkdown, p, label, span {{ color: {c['text']}; }}

/* ---- Sidebar ---- */
section[data-testid="stSidebar"] {{
    background: {c['bg_soft']};
    border-right: 1px solid {c['border']};
}}
section[data-testid="stSidebar"] .block-container {{ padding-top: 1.5rem; }}

/* ---- Inputlar ---- */
.stTextInput input, .stNumberInput input, .stDateInput input,
.stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div,
.stMultiSelect div[data-baseweb="select"] > div {{
    background: {c['surface']} !important;
    color: {c['text']} !important;
    border: 1px solid {c['border']} !important;
    border-radius: 10px !important;
    font-family: {FONT_MONO};
}}
.stTextInput input:focus, .stNumberInput input:focus {{
    border-color: {c['accent']} !important;
    box-shadow: 0 0 0 2px {c['accent']}33 !important;
}}
.stSelectbox label, .stNumberInput label, .stTextInput label,
.stDateInput label, .stTextArea label, .stMultiSelect label, .stSlider label {{
    color: {c['text_muted']} !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}}

/* ---- Butonlar ---- */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {{
    background: {c['surface_2']};
    color: {c['text']};
    border: 1px solid {c['border']};
    border-radius: 10px;
    font-weight: 600;
    font-family: {FONT_SANS};
    padding: 0.5rem 1.1rem;
    transition: all .15s ease;
}}
.stButton button:hover, .stDownloadButton button:hover {{
    border-color: {c['accent']};
    color: {c['accent']};
}}
.stFormSubmitButton button {{
    background: {c['accent']};
    color: {c['bg']};
    border: none;
    font-weight: 700;
}}
.stFormSubmitButton button:hover {{ filter: brightness(1.08); color: {c['bg']}; }}

/* ---- Tabs ---- */
.stTabs [data-baseweb="tab-list"] {{
    gap: 4px; border-bottom: 1px solid {c['border']};
}}
.stTabs [data-baseweb="tab"] {{
    background: transparent; color: {c['text_muted']};
    border-radius: 8px 8px 0 0; padding: 0.5rem 1.1rem;
    font-weight: 600; font-size: 0.9rem;
}}
.stTabs [aria-selected="true"] {{
    background: {c['surface']}; color: {c['text']};
    border-bottom: 2px solid {c['accent']};
}}

/* ---- Metric kartı (custom) ---- */
.metric-card {{
    background: {c['surface']};
    border: 1px solid {c['border']};
    border-radius: {RADIUS};
    padding: 18px 20px;
    box-shadow: 0 6px 22px rgba(0,0,0,0.35);
    height: 100%;
}}
.metric-label {{
    color: {c['text_muted']};
    font-size: 0.72rem; font-weight: 600;
    text-transform: uppercase; letter-spacing: 0.06em;
    margin-bottom: 6px;
}}
.metric-value {{
    font-family: {FONT_MONO};
    font-size: 1.65rem; font-weight: 700;
    color: {c['text']}; line-height: 1.1;
    letter-spacing: -0.01em;
}}
.metric-sub {{
    font-family: {FONT_MONO};
    font-size: 0.8rem; margin-top: 6px; color: {c['text_muted']};
}}
.up   {{ color: {c['profit']}; }}
.down {{ color: {c['loss']}; }}
.neutral {{ color: {c['text_muted']}; }}

/* ---- Section başlığı ---- */
.section-title {{
    font-size: 1.05rem; font-weight: 700; color: {c['text']};
    margin: 6px 0 14px 0; letter-spacing: -0.01em;
}}

/* ---- Boş durum ---- */
.empty-state {{
    background: {c['surface']};
    border: 1px dashed {c['border']};
    border-radius: {RADIUS};
    padding: 64px 32px; text-align: center;
    box-shadow: 0 6px 22px rgba(0,0,0,0.25);
}}
.empty-state .icon {{ font-size: 3rem; margin-bottom: 12px; opacity: .85; }}
.empty-state h3 {{ margin: 0 0 6px 0; }}
.empty-state p {{ color: {c['text_muted']}; margin: 0; }}

/* ---- Takvim ---- */
.cal-grid {{ display: grid; grid-template-columns: repeat(7, 1fr); gap: 8px; }}
.cal-head {{
    color: {c['text_muted']}; font-size: 0.72rem; font-weight: 700;
    text-align: center; text-transform: uppercase; letter-spacing: 0.05em;
    padding-bottom: 4px;
}}
.cal-cell {{
    border-radius: 10px; min-height: 74px; padding: 8px 10px;
    border: 1px solid {c['border']}; background: {c['surface']};
    display: flex; flex-direction: column; justify-content: space-between;
}}
.cal-empty {{ background: transparent; border: 1px solid transparent; }}
.cal-day {{ font-size: 0.72rem; color: {c['text_muted']}; font-weight: 600; }}
.cal-pnl {{ font-family: {FONT_MONO}; font-size: 0.84rem; font-weight: 700; }}
.cal-trades {{ font-size: 0.62rem; color: {c['text_dim']}; font-family: {FONT_MONO}; }}

/* ---- Dataframe ---- */
[data-testid="stDataFrame"] {{ border-radius: {RADIUS}; overflow: hidden; }}

/* ---- Divider ---- */
hr {{ border-color: {c['border']}; }}
</style>
"""


# ─────────────────────────────────────────────────────────────────────────────
# PLOTLY TEMPLATE — tüm grafikler koyu temayla tutarlı
# ─────────────────────────────────────────────────────────────────────────────
def plotly_layout(height: int = 340, **kwargs) -> dict:
    c = COLORS
    base = dict(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT_SANS, color=c["text_muted"], size=12),
        margin=dict(l=10, r=10, t=30, b=10),
        hoverlabel=dict(
            bgcolor=c["surface_2"], bordercolor=c["border"],
            font=dict(family=FONT_MONO, color=c["text"], size=12),
        ),
        xaxis=dict(
            gridcolor=c["border"], zerolinecolor=c["border"],
            linecolor=c["border"], tickfont=dict(family=FONT_MONO, size=11),
            showgrid=False,
        ),
        yaxis=dict(
            gridcolor=c["border"], zerolinecolor=c["border"],
            linecolor=c["border"], tickfont=dict(family=FONT_MONO, size=11),
            gridwidth=1,
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)", font=dict(color=c["text_muted"], size=11),
            orientation="h", yanchor="bottom", y=1.02, x=0,
        ),
        colorway=CHART_PALETTE,
    )
    base.update(kwargs)
    return base
