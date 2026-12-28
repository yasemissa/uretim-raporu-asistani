import streamlit as st
import pandas as pd

st.set_page_config(page_title="Üretim Raporu Asistanı", layout="wide")
st.title("Üretim Raporu Asistanı")
st.write("Üretim tablonu yükle, kontrol edip rapora dönüştürelim.")

SUTUNLAR = ["Tarih", "Makine", "Ürün", "Vardiya", "Üretilen", "Fire", "Duruş (dk)"]

dosya = st.file_uploader("Excel dosyanı yükle", type="xlsx")

if dosya is None:
    st.info("Başlamak için bir Excel dosyası seç.")
    st.stop()

df = pd.read_excel(dosya)

# Beklediğimiz sütunlar var mı?
eksik = [s for s in SUTUNLAR if s not in df.columns]
if eksik:
    st.error("Dosyada şu sütunlar yok: " + ", ".join(eksik))
    st.stop()

st.success(f"{len(df)} satır okundu.")
st.dataframe(df)
