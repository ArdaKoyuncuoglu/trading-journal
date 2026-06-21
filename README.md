# 📈 Trading Journal

Yerel çalışan, **premium görünümlü** kişisel işlem günlüğü ve analiz aracı.
Tradezella tarzı koyu fintech dashboard'u — tamamen **offline**.

> **Güvenlik sınırları (zorunlu):**
> - İşlem **açmaz**, brokera **bağlanmaz**, emir **göndermez**.
> - API anahtarı / private key / parola **istemez, saklamaz**.
> - Yalnızca **senin elle girdiğin kapanmış işlemleri** kaydeder ve nesnel
>   istatistik + grafik üretir. **Yatırım tavsiyesi vermez.**

---

## Kurulum

```bash
# 1) (önerilir) sanal ortam
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux

# 2) bağımlılıklar
pip install -r requirements.txt

# 3) (opsiyonel) dashboard dolu görünsün diye örnek veri
python seed_data.py

# 4) çalıştır
streamlit run app.py
```

Tarayıcı otomatik açılır (genelde http://localhost:8501).

---

## Özellikler

**Dashboard**
- Özet kartları: Net P&L, işlem sayısı, win rate, profit factor, expectancy,
  ortalama R, max drawdown, en uzun kazanç/kayıp serisi.
- **Sermaye eğrisi** — gradient dolgulu kümülatif P&L (ana grafik).
- **Günlük P&L takvimi** — gerçek aylık ızgara, her gün net P&L'e göre renkli kutu.
- Sembol / haftanın günü / seans / setup / long-vs-short / R dağılımı analizleri (sekmeler).

**İşlem yönetimi**
- Yeni işlem ekleme formu → `journal.db` (SQLite).
- Şık, kâr/zarar renkli işlem tablosu.
- Düzenle / sil, CSV içe & dışa aktar, tüm veriyi temizleme.

**Filtreler:** tarih aralığı, sembol, setup, yön (sol panel).

---

## Dosya yapısı

| Dosya | Görev |
|---|---|
| `theme.py` | Renk paleti, fontlar, CSS, Plotly template (tek kaynak) |
| `db.py` | SQLite CRUD, enstrüman config, P&L/seans türetme, CSV |
| `analytics.py` | Tüm metrikler ve işlem-başı hesaplar |
| `app.py` | Streamlit arayüzü |
| `seed_data.py` | Örnek veri üretici (`--clear` ile sıfırlar) |

---

## İşlem alanları

`open_date, close_date, symbol, direction, size, entry_price, exit_price,
stop_loss?, take_profit?, pnl_usd?, commission?, session, setup_tag,
mistake_tag, confidence (1-5), notes, screenshot_url?`

- **pnl_usd** boş bırakılırsa fiyatlardan hesaplanır (enstrüman kontrat
  çarpanına göre). Brokerdaki net realize P&L'i doğrudan girmen önerilir.
- **session** kapanış saatinden otomatik tahmin edilir, düzenlenebilir.
- **R-multiple** stop varsa: `R = pnl_usd / (|giriş − stop| × size × kontrat)`.

### Enstrüman ekleme
`db.py` içindeki `INSTRUMENTS` sözlüğüne yeni sembol + `contract_size` ekle:

```python
INSTRUMENTS["US30"] = {"contract_size": 5.0, "tick": 0.1}
```

---

## Veri

Tüm veriler tek bir yerel dosyada: `journal.db`. Yedeklemek için bu dosyayı
kopyalaman yeterli. Sıfırdan başlamak için silebilir veya arayüzden
"Tüm işlemleri temizle" diyebilirsin.
