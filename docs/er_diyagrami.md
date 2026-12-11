# ER Diyagramı (Varlık–İlişki Modeli)

```mermaid
erDiagram
    KULLANICI ||--o{ ANALIZ_KAYDI : "yapar"
    KULLANICI ||--o{ QUIZ_SONUCU : "alır"
    KULLANICI ||--o{ OTURUM : "açar"
    REHBER_KONU ||--o{ QUIZ_SORU : "içerir"
    QUIZ_SORU ||--|{ QUIZ_SECENEK : "seçenekleri"
    REHBER_KONU ||--o{ ONERI : "anlatır"
    KULLANICI ||--o{ QUIZ_DENEME : "başlatır"
    QUIZ_DENEME ||--|{ QUIZ_DENEME_SORU : "soruları"
    QUIZ_SORU ||--o{ QUIZ_DENEME_SORU : "sorulur"
    QUIZ_DENEME |o--o| QUIZ_SONUCU : "sonucu"
    ANALIZ_KAYDI ||--o{ ANALIZ_ONERI : "içerir"
    ONERI ||--o{ ANALIZ_ONERI : "kullanılır"
    KULLANICI ||--o| ALISKANLIK : "beyan eder"
    KULLANICI ||--o{ KISISEL_ONERI : "alır"
    KISISEL_ONERI ||--|{ KISISEL_ONERI_MADDE : "maddeleri"
    ONERI ||--o{ KISISEL_ONERI_MADDE : "kullanılır"
    KULLANICI ||--o{ AI_GUNLUK : "tetikler"
    KULLANICI ||--o{ SKOR_GECMISI : "günlük skor"

    KULLANICI {
        int id PK
        string ad_soyad
        string eposta UK
        string sifre_hash
        string rol "kullanici | yonetici"
        int basarisiz_giris
        datetime kilit_bitis
        datetime kayit_tarihi
    }
    ANALIZ_KAYDI {
        int id PK
        int kullanici_id FK
        int uzunluk
        int guc_skoru
        string guc_seviyesi
        bool buyuk_harf
        bool kucuk_harf
        bool rakam
        bool ozel_karakter
        int sizinti_sayisi
        string sizinti_durumu "yapilmadi | temiz | sizmis | hata"
        int entropi_bit
        datetime analiz_tarihi
    }
    ALISKANLIK {
        int kullanici_id PK,FK
        string iki_faktor "hepsi | bazilari | hicbiri"
        bool parola_yoneticisi
        string tekrar_kullanim "hic | bazen | sik"
        bool sizintida_degistirir
        bool parola_paylasir
        datetime guncelleme_tarihi
    }
    KISISEL_ONERI {
        int id PK
        int kullanici_id FK
        string kaynak "yapay_zeka | kural"
        string model
        text ozet
        datetime olusturma_tarihi
    }
    KISISEL_ONERI_MADDE {
        int oneri_id PK,FK
        int katalog_id PK,FK
        int oncelik
        text aciklama
        string rehber_slug
    }
    AI_GUNLUK {
        int id PK
        int kullanici_id FK
        string amac
        string model
        text istem
        text yanit
        string durum "basarili | gecersiz_cikti | hata | atlandi"
        int sure_ms
        datetime tarih
    }
    SKOR_GECMISI {
        int id PK
        int kullanici_id FK
        date gun "UNIQUE (kullanici_id, gun)"
        int toplam
        int parola
        int sizinti
        int farkindalik
        int aliskanlik
    }
    ONERI {
        int id PK
        string kod UK
        string baslik
        text aciklama
        string kategori
    }
    ANALIZ_ONERI {
        int analiz_id PK,FK
        int oneri_id PK,FK
        int oncelik
        text kisisel_not
    }
    QUIZ_SONUCU {
        int id PK
        int kullanici_id FK
        int dogru_sayisi
        int soru_sayisi
        int puan
        datetime tamamlanma_tarihi
    }
    OTURUM {
        int id PK
        int kullanici_id FK
        string token_ozeti UK
        datetime olusturma
        datetime bitis
        bool iptal_edildi
    }
```

## Varlıklar

| Varlık | Açıklama | Birincil anahtar |
|---|---|---|
| **Kullanıcı** | Siteye kayıtlı kişi | `id` |
| **Analiz Kaydı** | Bir parola analizinin sonucu (parolanın kendisi değil, ölçümleri) | `id` |
| **Öneri** | Tekrar kullanılabilir öneri kataloğu (ör. "Parolayı 12+ karakter yap") | `id` |
| **Analiz–Öneri** | Bir analize hangi önerilerin verildiğini tutan ara tablo | (`analiz_id`, `oneri_id`) bileşik |
| **Quiz Sonucu** | Kullanıcının farkındalık quizindeki puanı | `id` |
| **Oturum** | Giriş yapan kullanıcının oturumu; token'ın yalnızca özeti saklanır (Hafta 5) | `id` |
| **Rehber Konusu** | Farkındalık rehberindeki bir konu (Hafta 7) | `id` (`slug` benzersiz) |
| **Quiz Sorusu / Seçeneği** | Soru bankası; her sorunun 4 seçeneği ve tek doğru cevabı vardır (Hafta 7) | `id` |
| **Quiz Denemesi** | Başlatılmış bir quiz; süre sınırı ve sonucu (Hafta 7) | `id` |
| **Deneme–Soru** | Denemede sorulan sorular ve verilen cevaplar (ara tablo, Hafta 7) | (`deneme_id`, `soru_id`) bileşik |
| **Alışkanlık** | Kullanıcının beyan ettiği güvenlik alışkanlıkları (Hafta 10) | `kullanici_id` (aynı zamanda FK → **1-1**) |
| **Kişisel Öneri** | Bir öneri üretimi: kaynak (yapay zekâ/kural), model, özet (Hafta 10) | `id` |
| **Kişisel Öneri Maddesi** | Üretimdeki her madde; katalogdaki bir öneriye bağlıdır (Hafta 10) | (`oneri_id`, `katalog_id`) bileşik |
| **AI Günlüğü** | Her yapay zekâ çağrısının istemi, yanıtı, durumu ve süresi (Hafta 10) | `id` |
| **Skor Geçmişi** | Kullanıcının günlük güvenlik skoru ve bileşenleri (Hafta 11) | `id` (`kullanici_id`+`gun` benzersiz) |

> Hafta 7 tablolarının sütunları ve kısıtları: [rehber_quiz.md](rehber_quiz.md) · `migrations/005_rehber_quiz.sql`

## İlişkiler

| İlişki | Tür | Açıklama |
|---|---|---|
| Kullanıcı → Analiz Kaydı | **1-N** | Bir kullanıcı çok sayıda analiz yapabilir; her analiz tek kullanıcıya aittir. |
| Kullanıcı → Quiz Sonucu | **1-N** | Bir kullanıcı quizi birden çok kez çözebilir. |
| Kullanıcı → Oturum | **1-N** | Bir kullanıcı farklı cihazlardan birden çok oturum açabilir. |
| Analiz Kaydı ↔ Öneri | **N-N** | Bir analize birden çok öneri verilir; aynı öneri birçok analizde kullanılır. `analiz_oneri` ara tablosuyla çözülür. |

| Kullanıcı → Alışkanlık | **1-1** | Hafta 3'te öngörülen "güvenlik profili" Hafta 10'da `aliskanlik` tablosu olarak eklendi. Birincil anahtar aynı zamanda yabancı anahtar olduğu için bir kullanıcının en fazla bir alışkanlık satırı olabilir; kayıt UPSERT ile güncellenir. |
| Kişisel Öneri ↔ Öneri (katalog) | **N-N** | `kisisel_oneri_madde` ara tablosu. Yapay zekâ katalog dışında öneri "uyduramaz": madde mutlaka var olan bir katalog satırına bağlanır. |
| Kullanıcı → Skor Geçmişi | **1-N** | Günde en fazla bir satır (`UNIQUE (kullanici_id, gun)`). |

## Normalizasyon

- **1NF:** Her sütun tek (atomik) değer tutar. Karakter türleri tek bir metin alanına ("ABc1!") yazılmadı; `buyuk_harf`, `kucuk_harf`, `rakam`, `ozel_karakter` ayrı sütunlardır. Öneriler bir analiz satırına virgüllerle yazılmadı; ara tabloya taşındı.
- **2NF:** Bileşik anahtarlı tek tablo `analiz_oneri`'dir; `oncelik` ve `kisisel_not` anahtarın tamamına (analiz + öneri) bağlıdır. Öneri başlığı/açıklaması yalnızca `oneri_id`'ye bağlı olduğundan `oneri` tablosuna ayrıldı.
- **3NF:** Kullanıcı bilgileri (ad, e-posta) analiz veya quiz tablolarında tekrar edilmez; yalnızca `kullanici_id` yabancı anahtarı tutulur.

> Tabloların SQL karşılığı, kısıtlar ve indeksler: [veritabani.md](veritabani.md) · `backend/app/veri/migrations/001_ilk_sema.sql`

## Güvenlik kararı

Analiz edilen parola **veya hash'i veritabanına yazılmaz**. Sızıntı kontrolü HIBP'nin k-anonimlik yöntemiyle yapılır (SHA-1 özetinin yalnızca ilk 5 karakteri gönderilir); sonuçtan sadece `sizinti_sayisi` ve `sizinti_durumu` saklanır. `ai_gunluk.istem` yapay zekâya giden metnin birebir kopyasıdır ve kişisel veri içermediği denetlenebilir. `kullanici.sifre_hash` ise siteye giriş parolasıdır ve tuzlu hash ile saklanır.
