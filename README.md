# Üretim Raporu Asistanı

Excel'deki üretim tablosunu kontrol eden, grafiklere ve kısa bir Türkçe özete dönüştüren web uygulaması.

**Canlı uygulama:** https://uretim-raporu-asistani.streamlit.app
Denemek için dosya gerekmez, **Örnek veriyle dene** düğmesine basmak yeterli.

## Hangi işi kolaylaştırıyor?
Üretim kayıtları çoğu zaman Excel'de elle tutulur. Rapor için birinin hataları araması, toplamları hesaplaması, grafik çizmesi ve özet yazması gerekir. Bu uygulama o adımları tek ekranda yapar.

## Neler yapıyor?
- Boş, eksi, tekrar eden, gelecek tarihli veya mantıksız satırları nedeniyle listeler
- Hatalı satırları ayırıp temiz veriyle fire oranını ve duruşları hesaplar
- Makineye, vardiyaya ve güne göre grafik çizer
- Gemini ile sonuçları 4-5 cümlelik bir özete dönüştürür

## Yapay zekayı nasıl kontrol ediyorum?
Hesapları pandas yapar, Gemini yalnızca sonuçları anlatır. Tablonun kendisi Gemini'ye gönderilmez.

Denerken Gemini %3,1 olan fire oranını özete %1,1 diye yazdı. Uygulama özetteki her sayıyı hesaplanan sonuçlarla karşılaştırdığı için bunu yakaladı. Artık böyle bir durumda özeti yeniden yazdırıyor, düzelmezse kullanıcıyı uyarıyor.

**Sınırı:** Bu kontrol, sonuçlarda hiç geçmeyen sayıları bulur. Doğru bir sayının yanlış makineye yazılmasını yakalayamaz, bu yüzden özet paylaşılmadan önce okunmalıdır.

## Test
Örnek tabloda 264 satır ve bilerek yerleştirilmiş 12 hata var. Uygulama 12 hatanın 12'sini buldu, sağlam satırları hatalı saymadı. Veriler örnektir, gerçek bir firmaya ait değildir.

## Kullanılan araçlar
Python, pandas, Plotly, Streamlit, Gemini API

## Bilgisayarda çalıştırma
```
pip install -r requirements.txt
streamlit run app.py
```
Özet için `.streamlit/secrets.toml` dosyasına `GEMINI_API_KEY = "anahtar"` eklenir. Bu dosya GitHub'a yüklenmez.
