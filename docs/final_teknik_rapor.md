# Final Teknik Rapor — v1.0.0

**Proje:** P25 · Parola Güvenliği ve Sızıntı Farkındalık Aracı
**Ders:** Bilgisayar Uygulamaları I — Proje Tabanlı Ders
**Öğrenci:** Nehir ATILGAN (251161007)
**Depo:** https://github.com/nehir-atilgan/parola-guvenlik · **Etiket:** `v1.0.0`

## 1. Özet

Kullanıcının parola gücünü ölçen, parolanın bilinen sızıntılarda yer alıp almadığını **parolayı açığa çıkarmadan** kontrol eden, alışkanlıklarına göre **yapay zekâ destekli kişisel öneri** üreten, dört bileşenli **güvenlik skoru** hesaplayan ve indirilebilir **farkındalık raporu** sunan bir web uygulaması. Planlanan tüm modüller tamamlandı, birbirine entegre edildi ve 267 otomatik testle (%97 kapsam) doğrulandı.

| | Vize (v0.8.0) | Final (v1.0.0) |
|---|---|---|
| Modül | 4 | **8** (+ sızıntı, kişisel öneri, skor, rapor) |
| Migration / tablo | 6 / 11 | **9 / 16** |
| API uç noktası | 19 | **35** |
| Sayfa | 8 | **11** |
| Otomatik test | 121 | **267** (%97 kapsam) |
| Harici servis | — | HIBP, LLM (isteğe bağlı) |

## 2. Sistem uçtan uca

```mermaid
flowchart TB
    U["👤 Kullanıcı"] --> F["Frontend<br/>11 sayfa · saf JS"]
    F -->|"fetch + JSON<br/>Bearer token"| A["API katmanı<br/>35 uç nokta · 401/403"]
    A --> S1["kimlik"] & S2["parola_analiz"] & S3["sizinti_kontrol"] & S4["quiz"] & S5["oneri (YZ)"] & S6["skor"] & S7["rapor"]
    S3 -->|"5 karakter önek"| HIBP[("HIBP")]
    S5 -->|"anonim profil"| LLM[("LLM")]
    S1 & S2 & S3 & S4 & S5 & S6 & S7 --> V["Veri katmanı<br/>saf SQL repolar"]
    V --> DB[("SQLite<br/>16 tablo")]
```

**Bir kullanıcının yolculuğu** (`tests/test_final_entegrasyon.py` bu akışı adım adım doğrular):

1. **Kayıt/giriş** — parola scrypt+tuz; token'ın SHA-256 özeti `oturum` tablosunda.
2. **Sızıntı kontrolü** — tarayıcı SHA-1 alır, `/api/sizinti/A719C` ile yalnızca öneki gönderir; sunucu HIBP'den listeyi getirir; tarayıcı karşılaştırır.
3. **Analiz** — güç skoru, desen cezaları, iş kuralları; sızıntı kontrolü istenirse sızmış parola ≤10 puan, ilk öneri "değiştir". Kayıtta parola değil ölçümler + `sizinti_durumu`.
4. **Rehber** — her öneri ilgili rehber konusuna bağlı.
5. **Quiz** — sorular sunucuda seçilir, cevaplar sunucuda puanlanır.
6. **Alışkanlık formu** — 1-1 `aliskanlik` kaydı (UPSERT).
7. **Kişisel öneri** — anonim profil → kurallar (en fazla 5 aday) → istem → YZ → doğrulama → (gerekirse) kural yedeği → `kisisel_oneri` + `ai_gunluk`.
8. **Güvenlik skoru** — 4 bileşen ağırlıklı ortalama + K1–K4 kuralları; günlük fotoğraf `skor_gecmisi`'ne.
9. **Rapor** — skor, trend, toplulaştırma metrikleri, öneriler, bildirimler; CSV/JSON/PDF.
10. **Parola değişikliği** — sızmış analiz silinip yeni parola kontrol edilince sızıntı kuralı kalkar, skor yükselir.

## 3. Modüller ve sorumlulukları

| Modül | Servis | Okur | Yazar | Belge |
|---|---|---|---|---|
| Kimlik | `kimlik_servisi` | `kullanici`, `oturum` | aynı | guvenlik_notu.md |
| Parola Analizi | `parola_analiz` | `oneri` | `analiz_kaydi`, `analiz_oneri` | parola_gucu_analizi.md |
| Rehber/Quiz | `quiz_servisi`, `soru_bankasi_servisi` | `rehber_konu`, `quiz_*` | `quiz_deneme*`, `quiz_sonucu` | rehber_quiz.md |
| Sızıntı | `sizinti_kontrol` | HIBP | `analiz_kaydi.sizinti_*` | sizinti_kontrolu.md |
| Kişisel Öneri | `oneri_servisi` | alışkanlık, analiz ist., quiz ist., katalog, LLM | `aliskanlik`, `kisisel_oneri*`, `ai_gunluk` | kisisel_oneri.md |
| Skor | `skor_servisi` | analiz, quiz, alışkanlık | `skor_gecmisi` | guvenlik_skoru.md |
| Rapor | `rapor_servisi` | hepsi | — | farkindalik_raporu.md |

## 4. Mimari kararlar: artılar ve eksiler

| Karar | Artı | Eksi | Değerlendirme |
|---|---|---|---|
| **Frontend / backend ayrımı** | Bağımsız katmanlar; API başka istemcilerce kullanılabilir; gizli bilgiler tarayıcıya gitmez | İki ayrı kod tabanı; CORS ve adres yönetimi | Doğru karar. Tek servisten sunarak (Hafta 8) yayın karmaşası giderildi |
| **Backend'de 3 katman** | İş kuralları HTTP'siz test edilir (%97 kapsamın temeli); hata yeri kolay bulunur | Küçük işler için birden fazla dosya | Doğru karar; skor ve öneri servisleri saf fonksiyonlarla test edildi |
| **SQLite + saf SQL** | Kurulum yok; her sorgu görünür ve açıklanabilir; migration'lar sürümlü | Eşzamanlı yazma sınırlı; canlıda kalıcı değil; elle SQL hataya açık | Ders ölçeği için doğru; ölçeklenmede PostgreSQL gerekir |
| **Kurallar seçer, YZ açıklar** | Öngörülebilir, test edilebilir; YZ yanlış öneri veremez; anahtarsız da çalışır | YZ'nin "yaratıcılığı" sınırlı | Güvenlik uygulaması için doğru denge |
| **k-anonimlik + tarayıcıda SHA-1** | Parola bilgisayardan çıkmaz; HIBP hangi parolanın sorulduğunu bilemez | Web Crypto güvenli bağlam ister (https/localhost) | Gizlilik vaadinin temeli |
| **Bellek içi önbellek ve hız sınırı** | Ek servis gerektirmez | Tek işlemde geçerli; yeniden başlatmada sıfırlanır | Tek işlemli ücretsiz sunucuya uygun; ölçeklenmede Redis |
| **Bağımlılıksız SVG grafikler** | Dış kütüphane yok, çevrimdışı çalışır, kod açıklanabilir | Etkileşim (yakınlaştırma vb.) sınırlı | Rapor ihtiyacı için yeterli |
| **Skor her seferinde yeniden hesaplanır** | Tek doğru kaynak; veri değişince skor hemen güncel | Her istekte birkaç sorgu | Veri boyutu küçük; geçmiş için günlük fotoğraf yeterli |

## 5. Güvenlik ve gizlilik özeti

Parola hiçbir yerde saklanmaz · dışarıya yalnızca 5 karakterlik önek · YZ'ye yalnızca anonim sayılar · tüm SQL parametreli · yetki backend'de (401/403, başkasının kaydı 404) · token özeti saklanır · hesap kilitleme · IP bazlı sızıntı sorgu sınırı · saatlik YZ sınırı · gizli anahtarlar yalnızca ortam değişkeninde · `Cache-Control: no-store` · kullanıcı silinince tüm kayıtları CASCADE ile silinir. Ayrıntı: [guvenlik_notu.md](guvenlik_notu.md)

## 6. Test ve kalite

267 test (birim + API + uçtan uca), %97 satır kapsamı, dış servisler testlerde taklit edilir. 15 hata kayıt altında ve her biri için regresyon testi var. Ayrıntı: [test_raporu.md](test_raporu.md) · [hata_listesi.md](hata_listesi.md)

## 7. Yapay zekânın rolü

| Nerede | Ne için | Nasıl denetlendi |
|---|---|---|
| **Ürün içinde** — kişisel öneri açıklamaları | Kişiselleştirilmiş, bağlamı birleştiren açıklama | Kurallar seçer; çıktı şema/uzunluk/içerik doğrulaması; yedek yöntem; her çağrı `ai_gunluk`'ta; kullanıcıya kaynak gösterilir |
| **Geliştirme sürecinde** — kod, test, belge taslakları | Hız | Her değişiklik otomatik testlerle ve tarayıcıda doğrulandı; reddedilen/değiştirilen öneriler kayıtlı: [ai_kullanim_gunlugu.md](ai_kullanim_gunlugu.md) |

## 8. Bilinen sınırlamalar

Ücretsiz sunucu uykusu (ilk açılış 30–60 sn) · canlı SQLite kalıcı değil · bellek içi sayaçlar tek işlem için · skor günleri UTC · e-posta bildirimi yok · YZ açıklamalarının dil kalitesi seçilen modele bağlıdır.

## 9. Gelecek çalışma

1. PostgreSQL ve kalıcı veri; Redis ile ortak önbellek ve hız sınırı.
2. Kurum yöneticisi için anonim toplu istatistikler (çalışanların ortalama skoru, en zayıf konu).
3. Tarayıcı eklentisi: parola belirlenirken anlık güç ve sızıntı uyarısı.
4. E-posta ile periyodik farkındalık raporu (zamanlanmış görev).
5. Quiz soru bankasının yönetici tarafından YZ ile taslak üretilip insan onayıyla eklenmesi.

## 10. Sürüm

`1.0.0` — semantic versioning; `0.x` sürümleri haftalık geliştirme (MINOR = hafta). Değişiklikler: [CHANGELOG.md](../CHANGELOG.md). Etiketleme: [yayinlama.md](yayinlama.md#sürüm-etiketi).
