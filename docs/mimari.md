# Mimari Şema — Frontend / Backend Ayrımı ve Katmanlı Mimari

Proje iki bağımsız parçadan oluşur:

- **Frontend** (`frontend/`): Tarayıcıda çalışan HTML, CSS ve JavaScript. Kullanıcının gördüğü web sitesi.
- **Backend** (`backend/`): Python/Flask ile yazılmış REST API. Frontend'e yalnızca **JSON** döndürür. Kendi içinde üç katmana ayrılır (API / İş / Veri).

```mermaid
flowchart TB
    K["👤 Kullanıcı"]

    subgraph F["FRONTEND — frontend/  (HTML · CSS · JavaScript)"]
        HTML["11 sayfa (index, analiz, sizinti,<br/>rehber, quiz, oneri, rapor, panel …)"]
        JS["js/*.js<br/>(sayfa mantığı, grafik.js)"]
        APIJS["js/api.js<br/>(backend ile konuşan tek dosya)"]
        SHA["sizinti.js: SHA-1<br/>tarayıcıda (Web Crypto)"]
    end

    subgraph B["BACKEND — backend/  (Python · Flask REST API)"]
        subgraph A["API KATMANI — app/api (35 uç nokta)"]
            R["*_routes.py · yetki.py (401/403)"]
        end
        subgraph I["İŞ (SERVİS) KATMANI — app/servisler"]
            KS["kimlik_servisi"]
            PA["parola_analiz"]
            SK["sizinti_kontrol<br/>(önbellek, hız sınırı)"]
            QS["quiz_servisi"]
            OS["oneri_servisi<br/>(yapay zekâ + yedek)"]
            SS["skor_servisi"]
            RS["rapor_servisi"]
        end
        subgraph V["VERİ KATMANI — app/veri"]
            M["repolar/ (CRUD, saf SQL)<br/>migrations/ (şema)"]
        end
    end

    DB[("SQLite<br/>instance/parola_guvenlik.db")]
    HIBP["Have I Been Pwned API<br/>(k-anonimlik)"]
    LLM["LLM API<br/>(kişisel öneriler)"]

    K --> HTML
    HTML --> JS --> APIJS
    JS --> SHA
    APIJS <-->|"HTTP + JSON (fetch)"| R
    R --> KS & PA & SK & QS & OS & SS & RS
    SK -->|"yalnızca SHA-1 öneki (5 karakter)"| HIBP
    OS -->|"anonim profil (sayılar)"| LLM
    RS --> SS & OS
    KS & PA & SK & QS & OS & SS & RS --> M
    M <--> DB
```

## Parçaların ve katmanların görevi

| Parça / Katman | Klasör | Ne yapar | Ne yapmaz |
|---|---|---|---|
| **Frontend** | `frontend/` | Sayfaları gösterir, kullanıcıdan veri alır, API'yi çağırır | Veritabanına erişmez, güvenlik kararı vermez |
| **API katmanı** | `backend/app/api/` | URL'leri karşılar, isteği doğrular, JSON döndürür | Hesap yapmaz |
| **İş (Servis) katmanı** | `backend/app/servisler/` | Parola skoru, sızıntı kontrolü, öneri, quiz puanı | HTTP / HTML bilmez |
| **Veri katmanı** | `backend/app/veri/` | Tabloları tanımlar, kayıt okur/yazar | İş kuralı içermez |

**Kural:** Bağımlılık yalnızca bir yönde akar: Frontend → API → İş → Veri. Frontend veritabanını hiç görmez.

## API uç noktaları

| Yöntem | Adres | Yanıt |
|---|---|---|
| GET | `/api/saglik` | `{"durum": "calisiyor", "veritabani": "bagli", "surum": "1.0.0"}` |
| GET | `/api/moduller` | Sitedeki modüllerin listesi |
| GET | `/api/oneriler` | Veritabanındaki öneri kataloğu (Hafta 4) |
| POST | `/api/kayit` | Yeni hesap (rol her zaman `kullanici`) |
| POST | `/api/giris` | Token + kullanıcı bilgisi |
| POST | `/api/cikis` | 🔒 Oturumu sunucuda iptal eder |
| GET | `/api/ben` | 🔒 Giriş yapan kullanıcı ve özet bilgileri |
| GET | `/api/yonetici/kullanicilar` | 🔒👑 Tüm kullanıcılar |
| PATCH | `/api/yonetici/kullanicilar/<id>/rol` | 🔒👑 Rol değiştirir |
| POST | `/api/analiz` | Parola gücü analizi (`kaydet: true` için 🔒) |
| GET | `/api/analizler` | 🔒 Kendi analiz geçmişi |
| GET | `/api/analizler/<id>` | 🔒 Kendi analizi + önerileri (başkasınınki 404) |
| DELETE | `/api/analizler/<id>` | 🔒 Kendi analizini siler (başkasınınki 404) |
| GET | `/api/rehber` | Rehber konuları (Hafta 7) |
| GET | `/api/rehber/<slug>` | Konu içeriği, önceki/sonraki konu, bağlı öneriler |
| POST | `/api/quiz/baslat` | 🔒 Yeni quiz (açık deneme varsa onu döndürür) |
| GET | `/api/quiz/<id>` | 🔒 Açık denemenin soruları veya bitmiş denemenin sonucu (başkasınınki 404) |
| POST | `/api/quiz/<id>/gonder` | 🔒 Cevapları gönderir; puan sunucuda hesaplanır |
| GET | `/api/quiz/gecmis` | 🔒 Kendi quiz sonuçları |
| GET/POST/DELETE | `/api/yonetici/quiz/sorular[/<id>]` | 🔒👑 Soru bankası yönetimi |
| GET | `/api/sizinti/<onek>` | **Hafta 9:** 5 karakterlik SHA-1 önekiyle başlayan sızmış özetler (IP başına hız sınırı) |
| GET / PUT | `/api/aliskanlik` | 🔒 **Hafta 10:** Alışkanlık formu |
| GET / POST | `/api/oneri/kisisel` | 🔒 **Hafta 10:** Son kişisel öneri / yeni öneri üret (yapay zekâ veya yedek) |
| GET | `/api/ai-gunluk` | 🔒 Kendi yapay zekâ çağrılarının kaydı |
| GET | `/api/yonetici/ai-gunluk` | 🔒👑 Tüm yapay zekâ çağrıları |
| GET | `/api/skor` · `/api/skor/gecmis` | 🔒 **Hafta 11:** Güvenlik skoru ve son 30 gün |
| GET | `/api/bildirimler` | 🔒 **Hafta 12:** Dikkat edilmesi gereken durumlar |
| GET | `/api/rapor` | 🔒 **Hafta 12:** Farkındalık raporu |
| GET | `/api/rapor/disari-aktar?bicim=csv\|json` | 🔒 **Hafta 12:** Raporu dosya olarak indir |

İstek ve yanıt örnekleriyle tam liste: [api.md](api.md)

🔒 giriş gerekli (`Authorization: Bearer <token>`, yoksa `401`) · 👑 yalnızca yönetici (değilse `403`)

## Modüller arası veri akışı ("Hangi modül hangi veriyi nereden alıyor?")

| Modül | Okuduğu veri | Yazdığı veri | Bağlı olduğu modül |
|---|---|---|---|
| Kimlik (H5) | `kullanici`, `oturum` | `kullanici`, `oturum` | Diğer tüm modüller `@giris_gerekli` ile bunu kullanır |
| Parola Analizi (H6) | `oneri` (katalog), oturumdaki kullanıcının adı ve e-postası | `analiz_kaydi`, `analiz_oneri` | Kimlik (kişisel bilgi kuralı, kayıt sahibi), Rehber (öneri → konu) |
| Rehber (H7) | `rehber_konu`, `oneri` | — | Analiz önerileri buraya bağlanır |
| Quiz (H7) | `quiz_soru`, `quiz_secenek`, `rehber_konu` | `quiz_deneme`, `quiz_deneme_soru`, `quiz_sonucu` | Kimlik (sahiplik), Rehber (yanlış cevap → konu) |
| Panel (H5→H12) | `kullanici`, `analiz_kaydi`, `quiz_sonucu`, skor, bildirimler, son öneri | — | Tüm modüllerin özeti |
| Yönetici (H5, H7, H10) | `kullanici`, `quiz_soru`, `ai_gunluk` | `kullanici.rol`, `oturum` (iptal), `quiz_soru` | Kimlik |
| Sızıntı Kontrolü (H9) | HIBP API (yalnızca önek) | `analiz_kaydi.sizinti_sayisi`, `sizinti_durumu` | Analiz (skor sınırı, SIZINTI_DEGISTIR önerisi) |
| Kişisel Öneri (H10) | `aliskanlik`, `analiz_kaydi` istatistikleri, quiz konu başarısı, `oneri` kataloğu | `aliskanlik`, `kisisel_oneri`, `kisisel_oneri_madde`, `ai_gunluk` | Analiz + Sızıntı + Quiz + Rehber |
| Güvenlik Skoru (H11) | `analiz_kaydi`, `quiz_sonucu`, `aliskanlik` | `skor_gecmisi` (günde 1) | Analiz + Sızıntı + Quiz + Alışkanlık |
| Farkındalık Raporu (H12) | Yukarıdakilerin hepsi (toplulaştırma sorguları) | — (yalnızca skor fotoğrafı) | Skor + Öneri + tüm modüller |

```mermaid
flowchart LR
    AN["Parola Analizi"] -->|analiz_kaydi| SK["Güvenlik Skoru"]
    SZ["Sızıntı Kontrolü"] -->|sizinti_durumu| AN
    QZ["Quiz"] -->|quiz_sonucu, konu başarısı| SK
    AL["Alışkanlık formu"] -->|aliskanlik| SK
    AN & QZ & AL -->|anonim profil| OS["Kişisel Öneri (YZ)"]
    OS -->|rehber_slug| RH["Rehber"]
    SK & OS --> RP["Farkındalık Raporu + Bildirimler"]
```

## Canlı sürüm: tek adres

Canlıda (Render) Flask, API'nin yanında `frontend/` klasörünü de sunar: `/` → `index.html`, `/quiz.html`, `/js/...`. `/api/...` istekleri her zaman API'ye gider. Böylece hoca tek bir link açar ve CORS gerekmez. Yerelde frontend ayrı sunucudan da (`:8000`) açılabilir; `config.js` hangisi olduğunu algılar. Ayrıntılar: [yayinlama.md](yayinlama.md).

## Neden frontend ve backend ayrıldı?

- **Bağımsız geliştirme:** Arayüz değişse de backend aynen kalır; ileride bir mobil uygulama aynı API'yi kullanabilir.
- **Güvenlik:** Veritabanı ve API anahtarları yalnızca backend'de durur, tarayıcıya hiç gitmez. CORS ayarı sadece izin verilen frontend adresinin API'yi çağırmasına izin verir.
- **Esnek yayınlama:** Frontend istenirse ayrı bir statik sunucudan (ör. GitHub Pages) yayınlanabilir. Bu projede kolaylık için backend tarafından aynı adresten sunuluyor; kod yine iki ayrı klasörde ve birbirinden bağımsız.

## Neden backend içinde katmanlı mimari?

- **Sorumlulukların ayrılması:** Her dosyanın tek bir işi vardır; hata bulmak kolaylaşır.
- **Test edilebilirlik:** Parola analizi gibi iş kuralları web isteği olmadan tek başına test edilebilir.
- **Proje ölçeğine uygunluk:** Mikroservis gibi daha karmaşık yapılar bu boyutta bir proje için gereksiz yük getirir.
