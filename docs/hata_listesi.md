# Hata Listesi (Hafta 8–14)

Geliştirme ve test sırasında bulunan hatalar. Her düzeltilen hata için bir **regresyon testi** vardır: düzeltme geri alınırsa test kırmızıya döner.

| Kod | Hafta | Bulunduğu yer | Belirti | Kök neden | Düzeltme | Regresyon testi | Durum |
|---|---|---|---|---|---|---|---|
| H-01 | 8 | `quiz_repo.puan_hesapla` | 8 sorudan 1 doğru → 12 puan (13 olmalı) | Python `round(12.5) == 12` (çifte yuvarlama) | Tamsayı aritmetiğiyle yarım yukarı | `test_rehber_quiz.py` | ✅ |
| H-02 | 8 | `frontend/js/config.js` | Canlıda site API'ye ulaşamıyor | Backend adresi `127.0.0.1:5000` sabit | Adres sayfanın açıldığı yere göre seçiliyor | `test_frontend_ayni_adresten_sunulur` | ✅ |
| H-03 | 8 | `app/__init__.py` | Kişisel veriler ortak bilgisayarda önbellekte | `Cache-Control` yok | `/api/` yanıtlarına `no-store`, `nosniff` | `test_api_yanitlari_onbellege_alinmaz` | ✅ |
| H-04 | 8 | `js/app.js` | Canlıda ziyaretçiye "`python run.py` çalıştırın" yazıyor | Ortam ayrımı yok | Mesaj ortama göre | (arayüz) | ✅ |
| H-05 | 8 | `flask db-durum` | Hafta 7 tabloları listelenmiyor | Tablo listesi elle yazılmış | Liste güncellendi (Hafta 10-11 tabloları da eklendi) | `test_cli_komutlari` | ✅ |
| H-06 | 9 | Şema (`analiz_kaydi`) | Skor modülü "temiz" ile "hiç kontrol edilmedi"yi ayıramıyor | Hafta 3 tasarımında `sizinti_sayisi = 0` iki anlama geliyordu | `007`: `sizinti_durumu` sütunu + `CHECK` + indeks; eski migration'lar değiştirilmedi | `test_migration_durum_kisiti`, `test_kontrol_edilemeyen_sizinti_hata_olarak_kaydedilir` | ✅ |
| H-07 | 9 | Hız sınırı | Canlıda (Render) bir kullanıcı sınırı aşınca **herkes** 429 alırdı | Vekil sunucu arkasında `remote_addr` herkes için aynı | `PROXY_ARKASINDA=1` → `ProxyFix(x_for=1)`; yerelde kapalı (aksi hâlde başlık sahtelenerek sınır atlatılır) | `test_vekil_arkasinda_her_ziyaretci_ayri_sayilir`, `test_vekil_ayari_kapaliyken_baslik_yok_sayilir` | ✅ |
| H-08 | 11 | `ornek_veri._demo_quizleri` | Demo raporunda konu başarısı eksik; bazı sorular cevapsız (`dogru_mu IS NULL`) | Her **seçenek** için ayrı rastgele karar veriliyordu; hiçbir seçeneğin uymadığı sorular boş kaldı | Önce **soru** için doğru/yanlış kararı, sonra uygun seçenek | `test_ornek_veri_quiz_denemelerinde_cevapsiz_soru_yok` | ✅ |
| H-09 | 10 | `008_kisisel_oneri.sql` | `test_her_oneri_bir_rehber_konusuna_bagli` kırıldı | Yeni `FARKINDALIK_TEKRAR` önerisinin rehber bağlantısı `NULL` bırakılmıştı | Varsayılan konu bağlandı; kişisel öneride zorlanılan konuyla değiştiriliyor | aynı test | ✅ |
| H-10 | 12 | Rapor sorguları | Raporda ve CSV'de "Ortalama skor: 39.0" | SQLite `ROUND()` ondalıklı sayı döndürür | `CAST(ROUND(AVG(x)) AS INTEGER)` | `test_ortalamalar_tamsayi_doner` | ✅ |
| H-11 | 12 | CSV dışa aktarma | CSV'de "zayif", "gelismeli" gibi kodlar | Veritabanı kodları doğrudan yazılıyordu | Türkçe adlara çevrildi | `test_csv_seviye_adlari_turkce` | ✅ |
| H-12 | 12 | `stil.css` | Telefonda bildirim simgesi ayrı satıra düşüyor | `flex-wrap` simgeyi metinden ayırıyordu | Izgara (grid) düzeni | (görsel, 390 px ekranda denendi) | ✅ |
| H-13 | 12 | `grafik.js` | Skor trendinde son tarih etiketi kesik | Sağ kenar boşluğu etiketten dardı | Boşluk artırıldı | (görsel) | ✅ |
| H-15 | 13 | `ornek_veri._demo_skor_gecmisi` | Demo kullanıcının skor geçmişinde 15 yerine 14 gün; bugünün gerçek skoru sahte bir değerle ezilmiş | Geçmiş günler Python `date.today()` (**yerel saat**, Türkiye UTC+3) ile, bugünün skoru SQLite `date('now')` (**UTC**) ile yazılıyordu. Gece 00.00–03.00 arasında yerel tarih bir gün ileride olduğu için "dün" = UTC'ye göre "bugün" oldu ve UPSERT üzerine yazdı | Geçmiş günler de SQLite `date('now', '-N days')` ile hesaplanıyor (tek saat kaynağı) | `test_ornek_veri_skor_ve_rapor_verisi_uretir` | ✅ |
| H-14 | 9 | `test_sizinti.py` (testin kendisi) | "Güçlü parola" diye seçilen örnek orta çıktı | Örnek parola "Parola" kelimesini içeriyordu → yaygın kelime cezası | Test verisi değiştirildi; **analiz kodu doğruydu** | — | ✅ |

## Adım adım hata ayıklama örneği: H-08

1. **Belirti:** Demo hesabının raporundaki "Quiz: konu bazında başarı" verisi kontrol edilirken, iki tamamlanmış denemede (20 soru) bazı soruların hiç sayılmadığı fark edildi.
2. **Yeniden üretme:** Örnek veri boş bir veritabanına yüklendi ve şu sorgu çalıştırıldı:
   ```sql
   SELECT deneme_id, soru_id, secilen_secenek_id, dogru_mu FROM quiz_deneme_soru;
   ```
   Bazı satırlarda `secilen_secenek_id` ve `dogru_mu` `NULL`'dı.
3. **Hipotez:** Cevap üreten döngü bazı sorulara hiç cevap atamıyor.
4. **Kod incelemesi:** Döngü seçenekler üzerinde dönüyor ve **her seçenek için** `rnd.random() < oran` ile yeni bir doğru/yanlış kararı veriyordu; seçenek o kararla uyuşursa atanıyordu. 4 seçeneğin hiçbiri tutmazsa soru boş kalıyordu (olasılık ≈ %10–20).
5. **Düzeltme:** Karar soru başına **bir kez** verilip o karara uyan seçeneklerden biri seçildi.
6. **Doğrulama:** Aynı sorgu `0` boş satır döndürdü; regresyon testi eklendi; 267 testin tamamı geçti.
7. **Ders:** Gerçek quiz akışı (`quiz_servisi`) tüm soruların cevaplanmasını zorunlu tutuyor; örnek veri bu kuralı atlayıp doğrudan repoya yazdığı için hata yalnızca örnek veride çıktı. Örnek veri de gerçek kurallarla aynı kısıtlara uymalı.

## Bilinen sınırlamalar (hata değil, bilinçli kapsam dışı)

| Konu | Açıklama |
|---|---|
| Ücretsiz sunucu uykusu | Render ücretsiz planı 15 dk sonra uyur; ilk açılış 30–60 sn sürer. |
| Kalıcı veritabanı | Canlıdaki SQLite yeniden başlatmada sıfırlanır (demo hesapları otomatik yüklenir). Kalıcılık için PostgreSQL'e geçiş gerekir. |
| Hız sınırı bellekte | Sınır sayaçları tek işlem içinde tutulur; birden çok sunucu işleminde ortak sayaç (Redis vb.) gerekir. |
| Tarih dilimi | Skor günleri UTC'ye göre belirlenir; İstanbul'da gece 00.00–03.00 arası hesaplanan skor bir önceki güne yazılır. Tutarlılık için tüm gün hesapları tek kaynaktan (SQLite UTC) yapılır (bkz. H-15). |
| E-posta bildirimi | Kapsam dışı (bkz. farkindalik_raporu.md). |
