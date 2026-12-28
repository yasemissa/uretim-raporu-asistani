import re

import pandas as pd
import plotly.express as px
import streamlit as st
from google import genai

# ---------- AYARLAR ----------
SUTUNLAR = ["Tarih", "Makine", "Ürün", "Vardiya", "Üretilen", "Fire", "Duruş (dk)"]
SAYILAR = ["Üretilen", "Fire", "Duruş (dk)"]
MODELLER = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]   # ilki olmazsa ikincisi denenir
MAVI, SOLUK, YAZI = "#1F5FA8", "#A9BFD8", "#1B2733"

st.set_page_config(page_title="Üretim Raporu Asistanı", page_icon="🏭", layout="wide")

st.markdown("""
<style>
.block-container {max-width: 1100px; padding-top: 3.5rem;}
.ust {background: #1F5FA8; color: white; padding: 2rem 2.2rem; border-radius: 14px;}
.ust .baslik {font-size: 2.1rem; font-weight: 700; line-height: 1.2;}
.ust .alt {font-size: 1.08rem; margin-top: .6rem; max-width: 46rem;}
</style>
""", unsafe_allow_html=True)


# ---------- YARDIMCI FONKSİYONLAR ----------
def sayi(x):
    """12345 -> 12.345"""
    return f"{x:,.0f}".replace(",", ".")


def yuzde(x):
    """0.0305 -> %3,1"""
    return "%" + f"{x * 100:.1f}".replace(".", ",")


def hatalari_bul(df):
    """Her satırın hata nedenlerini yazar. Hata yoksa boş kalır."""
    bugun = pd.Timestamp.now(tz="Europe/Istanbul").tz_localize(None)
    tarih = pd.to_datetime(df["Tarih"], errors="coerce")
    sayisal = df[SAYILAR].apply(pd.to_numeric, errors="coerce")
    neden = pd.Series("", index=df.index)

    def ekle(maske, metin):
        neden[maske] = neden[maske] + metin + "; "

    for s in SUTUNLAR:
        ekle(df[s].isna(), f"{s} boş")
    for s in SAYILAR:
        ekle(df[s].notna() & sayisal[s].isna(), f"{s} sayı değil")
        ekle(sayisal[s] < 0, f"{s} eksi değer")
    ekle(df["Tarih"].notna() & tarih.isna(), "Tarih okunamadı")
    ekle(tarih > bugun, "Tarih gelecekte")
    ekle((sayisal["Üretilen"] >= 0) & (sayisal["Fire"] > sayisal["Üretilen"]),
         "Fire üretilenden fazla")
    ekle(df.duplicated(), "Tekrar eden satır")
    return neden.str.removesuffix("; ")


def anahtar_al():
    """Gemini anahtarını Streamlit Secrets'tan okur. Anahtar koda yazılmaz."""
    try:
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return None


def ozet_yaz(sonuclar):
    """Gemini'den Türkçe özet alır. Uydurma sayı varsa en fazla 3 kez yazdırır."""
    prompt = f"""Aşağıdaki üretim sonuçlarını fabrika müdürüne Türkçe 4-5 cümleyle özetle.
Kurallar:
- En dikkat çeken sorunu en başta yaz.
- Yalnızca verilen rakamları aynen kullan, yeni hesap yapma.
- Neden tahmini yapma, neyin kontrol edilmesi gerektiğini söyle.
- Düz metin yaz; başlık, madde işareti veya kalın yazı kullanma.

Sonuçlar:
{sonuclar}"""
    metin = gemini_sor(prompt)
    for _ in range(2):
        fazla = yabanci_sayilar(metin, sonuclar)
        if not fazla:
            break
        metin = gemini_sor(prompt + "\n\nÖnceki denemende sonuçlarda olmayan şu sayıları "
                           "yazdın: " + ", ".join(fazla) + ". Rakamları aynen kopyala.")
    return metin


def gemini_sor(prompt):
    """Modelleri sırayla dener, ilk yanıtı döndürür."""
    istemci = genai.Client(api_key=anahtar_al())
    son_hata = None
    for model in MODELLER:
        try:
            metin = istemci.models.generate_content(model=model, contents=prompt).text
            if metin:
                return metin.strip()
        except Exception as hata:
            son_hata = hata
    raise RuntimeError("Gemini yanıt vermedi") from son_hata


def yabanci_sayilar(metin, sonuclar):
    """Özette olup sonuçlarda olmayan sayıları bulur."""
    def bul(t):
        return set(re.findall(r"\d+(?:[.,]\d+)*", t))
    return sorted(bul(metin) - bul(sonuclar))


def grafik_duzenle(fig):
    fig.update_layout(height=340, margin=dict(l=15, r=20, t=10, b=40),
                      separators=",.", font=dict(color=YAZI, size=14),
                      plot_bgcolor="white", paper_bgcolor="white", bargap=0.45)
    fig.update_xaxes(title=None, showgrid=False, automargin=True)
    fig.update_yaxes(title=None, gridcolor="#E6EBF1", zeroline=False, automargin=True)
    return fig


def cubuk(seri, metinler, ipucu):
    """En yüksek çubuğu koyu, diğerlerini açık renkle gösterir."""
    renkler = [MAVI if d == seri.max() else SOLUK for d in seri]
    fig = px.bar(x=seri.index, y=seri.values)
    fig.update_traces(marker_color=renkler, marker_cornerradius=4, text=metinler,
                      textposition="outside", cliponaxis=False,
                      hovertemplate=ipucu + ": %{text}<extra>%{x}</extra>")
    fig = grafik_duzenle(fig)
    fig.update_yaxes(visible=False, range=[0, max(seri.max() * 1.15, 0.001)])
    return fig


# ---------- ÜST BÖLÜM ----------
st.markdown("""
<div class="ust">
  <div class="baslik">Üretim Raporu Asistanı</div>
  <div class="alt">Üretim tablonu yükle; hatalı satırları bulsun, fire ve duruşları
  hesaplasın, sonuçları grafik ve kısa bir özetle göstersin.</div>
</div>
""", unsafe_allow_html=True)
st.write("")

with st.expander("Bu uygulama ne işe yarar, nasıl kullanılır?", expanded=True):
    sol, sag = st.columns(2, gap="large")
    with sol:
        st.markdown("""
**Ne işe yarar?**

Üretim kayıtları çoğu zaman Excel'de elle tutulur. Haftalık rapor için birinin hataları
araması, toplamları hesaplaması ve grafik çizmesi gerekir. Bu uygulama o işi dosya
yüklendiği anda yapar.

- Boş, eksi, tekrar eden veya mantıksız kayıtları **nedeniyle** gösterir
- Hatalı satırları ayırıp **temiz veriyle** hesap yapar
- En çok fire veren makineyi ve en uzun duruşlu vardiyayı öne çıkarır
- İstersen sonuçları **yapay zekayla** kısa bir Türkçe özete dönüştürür
""")
    with sag:
        st.markdown("""
**Nasıl kullanılır?**

1. Excel dosyanı yükle. Dosyan yoksa **Örnek veriyle dene**'ye bas.
2. **Özet** sekmesinde sonuçlara ve grafiklere bak.
3. **Hatalı satırlar** sekmesinden listeyi indir, Excel'inde düzelt.

**Tabloda bulunması gereken sütunlar**

Tarih, Makine, Ürün, Vardiya, Üretilen, Fire, Duruş (dk)
""")

# ---------- DOSYA SEÇİMİ ----------
dosya = st.file_uploader("Excel dosyanı yükle (.xlsx)", type="xlsx")
if dosya is None and st.button("Örnek veriyle dene", type="primary"):
    st.session_state["ornek"] = True

if dosya is not None:
    st.session_state["ornek"] = False
    kaynak = dosya
elif st.session_state.get("ornek"):
    kaynak = "uretim_verisi.xlsx"
    st.info("Örnek veri gösteriliyor. Bu tablo gerçek bir firmaya ait değildir, "
            "içine bilerek 12 hata yerleştirilmiştir.")
else:
    st.stop()

try:
    df = pd.read_excel(kaynak)
except Exception:
    st.error("Dosya okunamadı. Geçerli bir .xlsx dosyası olduğundan emin ol.")
    st.stop()

eksik = [s for s in SUTUNLAR if s not in df.columns]
if eksik:
    st.error("Dosyada şu sütunlar yok: " + ", ".join(eksik))
    st.stop()

# ---------- KONTROL ----------
df = df[SUTUNLAR]
neden = hatalari_bul(df)
hatali = df[neden != ""].copy()
hatali.insert(0, "Excel satırı", hatali.index + 2)   # 1. satır başlık
hatali.insert(1, "Hata nedeni", neden[neden != ""])
temiz = df[neden == ""].copy()
temiz["Tarih"] = pd.to_datetime(temiz["Tarih"])
temiz[SAYILAR] = temiz[SAYILAR].apply(pd.to_numeric)

ozet, hatalar, veriler = st.tabs(
    ["Özet", f"Hatalı satırlar ({len(hatali)})", f"Temiz veri ({len(temiz)})"])

# ---------- ÖZET ----------
with ozet:
    if temiz.empty or temiz["Üretilen"].sum() == 0:
        st.warning("Hesap yapılacak temiz satır kalmadı.")
    else:
        toplam = temiz["Üretilen"].sum()
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Toplam üretim (adet)", sayi(toplam), border=True)
        k2.metric("Fire oranı", yuzde(temiz["Fire"].sum() / toplam), border=True)
        k3.metric("Toplam duruş (saat)", sayi(temiz["Duruş (dk)"].sum() / 60), border=True)
        k4.metric("Hatalı satır", f"{len(hatali)} / {len(df)}", border=True)

        makine = temiz.groupby("Makine")[["Üretilen", "Fire"]].sum()
        fire = (makine["Fire"] / makine["Üretilen"]).dropna()
        durus = temiz.groupby("Vardiya")["Duruş (dk)"].mean()
        sira = [v for v in ["Sabah", "Akşam", "Gece"] if v in durus.index]
        durus = durus.reindex(sira + [v for v in durus.index if v not in sira])
        gunluk = temiz.groupby(temiz["Tarih"].dt.normalize())["Üretilen"].sum()

        sol, sag = st.columns(2, gap="large")
        with sol:
            st.subheader("Makineye göre fire oranı")
            st.caption(f"En yüksek: {fire.idxmax()}, {yuzde(fire.max())}")
            st.plotly_chart(cubuk(fire, [yuzde(v) for v in fire], "Fire oranı"),
                            theme=None, config={"displayModeBar": False})
        with sag:
            st.subheader("Vardiyaya göre ortalama duruş")
            st.caption(f"En yüksek: {durus.idxmax()}, kayıt başına {sayi(durus.max())} dk")
            st.plotly_chart(cubuk(durus, [sayi(v) + " dk" for v in durus], "Ortalama duruş"),
                            theme=None, config={"displayModeBar": False})

        st.subheader("Günlük üretim (adet)")
        st.caption("Hatalı satırlar hesaba katılmaz, bu yüzden bazı günlerin toplamı "
                   "gerçekte olduğundan düşük görünebilir.")
        fig = px.line(x=gunluk.index, y=gunluk.values, markers=True)
        fig.update_traces(line=dict(color=MAVI, width=2), marker=dict(size=8),
                          hovertemplate="%{x|%d.%m.%Y}: %{y:,.0f} adet<extra></extra>")
        fig = grafik_duzenle(fig)
        fig.update_xaxes(tickformat="%d.%m")
        fig.update_layout(margin_l=60)
        fig.update_yaxes(tickformat=",.0f", rangemode="tozero")
        st.plotly_chart(fig, theme=None, config={"displayModeBar": False})

        # Yapay zeka özeti: hesabı pandas yapar, Gemini yalnızca anlatır
        st.subheader("Yapay zeka özeti")
        sonuclar = "\n".join([
            f"Dönem: {gunluk.index.min():%d.%m.%Y} - {gunluk.index.max():%d.%m.%Y}",
            f"Toplam üretim: {sayi(toplam)} adet",
            f"Genel fire oranı: {yuzde(temiz['Fire'].sum() / toplam)}",
            "Makineye göre fire oranı: " + ", ".join(f"{m} {yuzde(v)}" for m, v in fire.items()),
            f"Toplam duruş: {sayi(temiz['Duruş (dk)'].sum() / 60)} saat",
            "Vardiyaya göre kayıt başına ortalama duruş: "
            + ", ".join(f"{v} {sayi(d)} dk" for v, d in durus.items()),
            f"Hesaba katılmayan hatalı satır: {len(hatali)} (toplam {len(df)} satır)",
        ])
        st.caption("Gemini'ye tablonun kendisi değil, yalnızca hesaplanan sonuçlar gönderilir.")
        with st.expander("Gönderilecek sonuçları gör"):
            st.markdown(sonuclar.replace("\n", "  \n"))

        if not anahtar_al():
            st.info("Özet için Gemini anahtarı henüz eklenmemiş.")
        elif st.button("Özet yaz", type="primary"):
            try:
                with st.spinner("Özet yazılıyor..."):
                    st.session_state["ozet"] = (sonuclar, ozet_yaz(sonuclar))
            except Exception as hata:
                print("Gemini hatası:", repr(hata.__cause__ or hata))   # Manage app > Logs
                st.error("Özet şu anda yazılamadı. Biraz sonra tekrar dene.")

        kayit = st.session_state.get("ozet")
        if kayit and kayit[0] == sonuclar:
            with st.container(border=True):
                st.write(kayit[1])
            fazla = yabanci_sayilar(kayit[1], sonuclar)
            if fazla:
                st.warning("Özette, hesaplanan sonuçlarda bulunmayan sayılar var: "
                           + ", ".join(fazla) + ". Kullanmadan önce kontrol et.")
            else:
                st.caption("Özetteki tüm sayılar hesaplanan sonuçlarda bulunuyor. "
                           "Metni yapay zeka yazdı, paylaşmadan önce oku.")

# ---------- HATALI SATIRLAR ----------
tarih_ayari = {"Tarih": st.column_config.DateColumn(format="DD.MM.YYYY")}
with hatalar:
    if hatali.empty:
        st.success("Hatalı satır bulunamadı.")
    else:
        st.write("Aşağıdaki satırlar hesaplara katılmadı. "
                 "Excel satırı numarasıyla kendi dosyanda bulup düzeltebilirsin.")
        st.dataframe(hatali, hide_index=True, column_config=tarih_ayari)
        st.download_button("Listeyi indir (CSV)",
                           hatali.to_csv(index=False, sep=";").encode("utf-8-sig"),
                           "hatali_satirlar.csv", "text/csv")

# ---------- TEMİZ VERİ ----------
with veriler:
    st.dataframe(temiz, hide_index=True, column_config=tarih_ayari)

st.divider()
st.caption("Yasemin Ulus · Aydın Adnan Menderes Üniversitesi, Yapay Zeka Operatörlüğü · "
           "[GitHub](https://github.com/yasemissa)")
