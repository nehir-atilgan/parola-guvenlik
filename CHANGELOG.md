# Değişiklik Günlüğü

Sürümler [Semantic Versioning](https://semver.org/lang/tr/) kuralına göre numaralanır: **MAJOR.MINOR.PATCH**

- **MAJOR (1.x.x):** Geriye uyumsuz değişiklik. `1.0.0`, dönem sonu sürümü olacak.
- **MINOR (x.8.x):** Yeni özellik. Bu projede MINOR numarası ders haftasıyla eşleşir.
- **PATCH (x.x.1):** Yalnızca hata düzeltmesi.

`1.0.0`'dan önceki `0.x` sürümleri geliştirme aşamasını gösterir.

## [1.0.0] — Hafta 15 · Dönem sonu sürümü (Git etiketi: `v1.0.0`)

İlk kararlı sürüm. Planlanan tüm modüller tamamlandı ve uçtan uca entegre edildi.

### Eklenenler
- Final uçtan uca entegrasyon testi (`tests/test_final_entegrasyon.py`): kayıt → sızıntı kontrolü → analiz → rehber → quiz → alışkanlık → yapay zekâ önerisi → skor → rapor/CSV → parola değişikliği sonrası skor artışı → çıkış.
- `docs/final_teknik_rapor.md`, `docs/sozlu_sinav_hazirligi.md`, `docs/sunum/savunma_sunumu.pptx`, final demo senaryosu.

### Değişenler
- Sürüm `1.0.0`; `/api/saglik` ve ana sayfa yeni sürümü gösteriyor.

## [0.14.0] — Hafta 14 · Dokümantasyon, arayüz ve dağıtım hazırlığı

### Eklenenler
- README baştan yazıldı (kurulum, yapılandırma, modüller, mimari, testler, sorun giderme).
- `docs/api.md` (tüm uç noktalar, istek/yanıt örnekleri, hata kodları); modül belgeleri: `sizinti_kontrolu.md`, `kisisel_oneri.md`, `guvenlik_skoru.md`, `farkindalik_raporu.md`.
- Erişilebilirlik: her sayfada "İçeriğe geç" bağlantısı, menüde `aria-current`, görünür odak çerçevesi, `prefers-reduced-motion` desteği, grafiklerde metin alternatifi.
- Mobil düzen (720 px altı) ve yazdırma CSS'i (rapor → PDF).
- `backend/.env.example` tüm değişkenlerle; `requirements-dev.txt` (`pytest-cov`); `render.yaml`'a `PROXY_ARKASINDA` ve `LLM_API_KEY` (`sync: false`, depoya yazılmaz).

### Kaldırılanlar
- Kök klasördeki Hafta 3 iskeletinden kalan kullanılmayan `app/`, `tests/`, `run.py`, `requirements.txt` ve `.env.example` (asıl uygulama `backend/` içinde).

## [0.13.0] — 2026-12-10 · Hafta 13 · Test ve hata ayıklama

### Eklenenler
- `tests/test_sinir_durumlari.py` (39 test): sınır değerleri, bozuk istekler, regresyon testleri, yapay zekâ istek biçimi, API anahtarının sızmadığı, CLI komutları, yeni uç noktaların yetkilendirmesi.
- `docs/test_raporu.md` (test piramidi, kapsam %97, sınır senaryoları) ve `docs/hata_listesi.md` (H-01 … H-15, adım adım hata ayıklama örneği).

### Düzeltilenler
- **H-15:** Demo skor geçmişi yerel tarih (UTC+3) ile, bugünün skoru UTC ile yazılıyordu; gece 00–03 arası bugünün gerçek skoru eziliyordu. Tüm gün hesapları SQLite UTC'ye taşındı.
- **H-10:** Rapor ortalamaları "39.0" görünüyordu (`CAST(ROUND(…) AS INTEGER)`).
- **H-11:** CSV'de seviye kodları yerine Türkçe adlar.

## [0.12.0] — 2026-12-03 · Hafta 12 · Farkındalık Raporu ve bildirimler

### Eklenenler
- `rapor_servisi.py`: durum özeti, toplulaştırma sorguları (COUNT/AVG/MIN/MAX/SUM, GROUP BY seviye ve ay, 4 tablolu JOIN ile quiz konu başarısı), öneri listesi, bildirim kuralları.
- Uç noktalar: `GET /api/rapor`, `GET /api/rapor/disari-aktar?bicim=csv|json`, `GET /api/bildirimler`.
- `rapor.html` + `grafik.js` (bağımlılıksız SVG/CSS grafikler); panelde bildirimler, skor kartı ve son öneri.
- CSV: `;` ayırıcı ve UTF-8 BOM (Türkçe Excel uyumu).

### Düzeltilenler
- **H-12** mobilde bildirim düzeni, **H-13** trend grafiğinde kesik etiket.

## [0.11.0] — 2026-11-26 · Hafta 11 · Kişisel Güvenlik Skoru

### Eklenenler
- `skor_servisi.py`: 4 bileşen (parola %35, alışkanlık %25, sızıntı %20, farkındalık %20), eksik bileşen oranlaması, K2–K4 iş kuralları, seviyeler.
- Migration `009_guvenlik_skoru.sql`: `skor_gecmisi` (günde bir kayıt, UPSERT).
- `GET /api/skor`, `GET /api/skor/gecmis`; gösterge, bileşen çubukları ve trend grafiği.
- Örnek veri: alışkanlıklar, sızıntı durumları, 5 aya yayılmış analiz tarihleri, demo kullanıcıya gerçek quiz denemeleri ve 14 günlük skor geçmişi.

### Düzeltilenler
- **H-08:** Örnek veri quiz denemelerinde bazı sorular cevapsız kalıyordu.

## [0.10.0] — 2026-11-19 · Hafta 10 · Yapay zekâ bileşeni: Kişisel Güvenlik Önerisi

### Eklenenler
- `oneri_servisi.py`: anonim profil → kural tabanlı aday öneriler → istem → yapay zekâ → çıktı doğrulama → yedek yöntem.
- Migration `008_kisisel_oneri.sql`: `aliskanlik` (1-1), `kisisel_oneri`, `kisisel_oneri_madde`, `ai_gunluk`; 3 yeni katalog önerisi.
- Uç noktalar: `/api/aliskanlik` (GET/PUT), `/api/oneri/kisisel` (GET/POST), `/api/ai-gunluk`, `/api/yonetici/ai-gunluk`.
- `oneri.html` (alışkanlık formu, öneri, şeffaflık notu, kendi istem kayıtları); yönetici sayfasında "Yapay zekâ günlüğü" sekmesi.
- Anthropic Messages API ve OpenAI uyumlu servis desteği; anahtar yalnızca `LLM_API_KEY` ortam değişkeninde; saatte 10 üretim sınırı.

### Düzeltilenler
- **H-09:** Yeni önerinin rehber bağlantısı boş kalmıştı (bütünlük testi yakaladı).

## [0.9.0] — 2026-11-12 · Hafta 9 · Harici API: Sızıntı Kontrolü (HIBP)

### Eklenenler
- `sizinti_kontrol.py`: SHA-1 k-anonimlik sorgusu (yalnızca 5 karakterlik önek), `Add-Padding`, önbellek (10 dk), IP başına hız sınırı, zaman aşımı/bağlantı/429/5xx yönetimi.
- `GET /api/sizinti/<onek>` ve `sizinti.html` (özet tarayıcıda Web Crypto ile alınır; parola bilgisayardan çıkmaz).
- Analizde `"sizinti_kontrol": true`: sızmış parola en fazla 10 puan, `SIZINTI_DEGISTIR` ilk öneri; servis yoksa analiz yine döner.
- Migration `007_sizinti_kontrolu.sql`: `analiz_kaydi.sizinti_durumu` (`yapilmadi|temiz|sizmis|hata`) + indeks.
- `PROXY_ARKASINDA` ayarı (`ProxyFix`).
- **Quiz soru bankası yönetimi** (Hafta 8 sonrası eklenmişti): yönetici quize soru ekleyebilir, kaldırabilir, geri alabilir; kullanılmış soru silinmez, pasif yapılır; banka 10 aktif sorunun ve her konuda 1 sorunun altına düşmez.

### Düzeltilenler
- **H-06:** `sizinti_sayisi = 0` "temiz" ile "kontrol edilmedi"yi ayıramıyordu.
- **H-07:** Canlıda vekil sunucu nedeniyle hız sınırı tüm kullanıcıları tek kişi sayardı.

## [0.8.0] — 2026-11-05 · Vize ara sürümü (Git etiketi: `v0.8.0`)

### Eklenenler
- **Farkındalık Rehberi** (Hafta 7): 7 konu, konu sayfaları, önceki/sonraki gezinme.
- **Farkındalık Quizi** (Hafta 7): 21 soruluk banka, her quizde 10 soru, 30 dakika süre, soru soru geri bildirim, sayfa yenilenince kaldığı yerden devam.
- Analiz önerilerinden ilgili rehber konusuna bağlantı (Hafta 6 ↔ 7 entegrasyonu).
- **Canlı yayın:** `render.yaml`. Flask frontend'i de sunar ve site tek adresten çalışır.
- `ORNEK_VERI=1` ortam değişkeni: veritabanı boşsa açılışta demo hesaplarını yükler.
- `/api/saglik` yanıtında sürüm numarası; ana sayfada sürüm gösterimi.
- Uçtan uca entegrasyon testi (`tests/test_entegrasyon.py`).
- Belgeler: `rehber_quiz.md`, `yayinlama.md`, `demo_senaryosu.md`, `ai_kullanim_gunlugu.md`, `ilerleme_raporu.md`.

### Düzeltilenler (entegrasyonda bulunan hatalar)
- **Quiz puanı yanlış yuvarlanıyordu:** Python'un `round()` fonksiyonu 0,5'i çift sayıya yuvarlar (`round(12.5) == 12`). 8 sorudan 1 doğru 13 yerine 12 puan veriyordu. Bunun yerine tamsayı aritmetiğiyle "yarım yukarı" yuvarlayan `puan_hesapla` eklendi.
- **Backend adresi sabit yazılmıştı:** `config.js` her zaman `127.0.0.1:5000` adresine bağlanıyordu ve canlı sunucuda site çalışmazdı. Adres artık sayfanın açıldığı yere göre seçiliyor.
- **API yanıtları tarayıcı önbelleğine alınabiliyordu:** Panel ve analiz geçmişi gibi kişisel veriler ortak bilgisayarda önbellekte kalabilirdi. `/api/` yanıtlarına `Cache-Control: no-store` ve `X-Content-Type-Options: nosniff` başlıkları eklendi.
- **Ana sayfadaki hata mesajı** canlı sitede ziyaretçiye "`python run.py` çalıştırın" diyordu. Mesaj artık ortama göre değişiyor (canlıda "sunucu uyanıyor olabilir").
- `flask db-durum` komutu Hafta 7 tablolarını göstermiyordu.

### Değişenler
- `quiz_repo.kullanici_sonuclari` artık sonucu üreten deneme numarasını da döndürüyor.

## [0.6.0] — 2026-11-05 · Hafta 6
- Parola Gücü Analizi modülü: ölçütler, desen tespiti, skor, kırılma süresi, öneriler, analiz geçmişi.

## [0.5.0] — 2026-11-01 · Hafta 5
- Kayıt, giriş, çıkış; scrypt ile parola hash'leme; sunucu tarafında oturum; rol tabanlı erişim; hesap kilitleme.

## [0.4.0] — 2026-11-01 · Hafta 4
- Sürümlü migration'lar, kısıtlar, indeksler, CRUD repoları, KVKK uyumlu örnek veri.

## [0.3.0] — 2026-11-01 · Hafta 3
- Proje iskeleti, frontend/backend ayrımı, katmanlı mimari, ER diyagramı.
