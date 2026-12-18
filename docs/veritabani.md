# Veritabanı Tasarımı ve Veri Erişim Katmanı (Hafta 4)

## Kullanılan yaklaşım: saf SQL + SQLite

| Karar | Gerekçe |
|---|---|
| **SQLite** | Python ile birlikte gelir, sunucu kurulumu gerekmez, veritabanı tek dosyadır. Ders projesinin ölçeği için yeterlidir. Kullanıcı sayısı büyürse migration dosyaları küçük değişikliklerle PostgreSQL'e taşınabilir. |
| **Saf SQL (ORM yerine)** | Her sorgu açıkça görülür ve açıklanabilir. Ek kütüphane gerekmez. ORM (ör. SQLAlchemy) kodu kısaltır ama arka planda üretilen SQL'i gizler; öğrenme aşamasında SQL'i doğrudan yazmak tercih edildi. |
| **Parametreli sorgular (`?`)** | Kullanıcı girdisi SQL metnine asla birleştirilmez. Bu, SQL enjeksiyonunu engeller. |

## Migration nedir, neden kullanıldı?

Migration, veritabanı şemasındaki her değişikliğin **numaralı ve sıralı bir dosya** olarak saklanmasıdır. Kod Git'te nasıl sürümleniyorsa şema da migration'larla sürümlenir.

```
backend/app/veri/migrations/
├── 001_ilk_sema.sql        → 5 tablo, ilişkiler, kısıtlar, indeksler
└── 002_oneri_katalogu.sql  → öneri kataloğunun başlangıç kayıtları
```

- `migrator.py` dosyası uygulama her başladığında bekleyen migration'ları sırayla uygular.
- Uygulananlar `schema_surumu` tablosuna yazılır, bu yüzden hiçbir dosya iki kez çalışmaz.
- Her migration tek bir **işlem (transaction)** içinde çalışır. Ortada bir hata olursa o dosyanın hiçbir değişikliği kalmaz.
- Şema değişeceği zaman eski dosya düzenlenmez; yeni bir dosya eklenir (ör. `003_...sql`). Böylece ekipteki herkesin veritabanı aynı adımlardan geçer.

## Kısıtlar (constraints)

| Kısıt | Nerede | Ne sağlar |
|---|---|---|
| `PRIMARY KEY` | Tüm tablolarda `id`; `analiz_oneri`'de (`analiz_id`, `oneri_id`) | Her satır benzersiz tanımlanır; aynı öneri bir analize iki kez eklenemez. |
| `FOREIGN KEY ... REFERENCES` | `analiz_kaydi.kullanici_id`, `quiz_sonucu.kullanici_id`, `analiz_oneri.*` | Var olmayan bir kullanıcıya analiz eklenemez (referans bütünlüğü). |
| `ON DELETE CASCADE` | Kullanıcı → analiz, quiz; analiz → analiz_oneri | Kullanıcı silinince ona ait tüm kayıtlar da silinir; sahipsiz kayıt kalmaz. |
| `ON DELETE RESTRICT` | `analiz_oneri.oneri_id` | Bir analizde kullanılmış öneri katalogdan silinemez. |
| `UNIQUE` | `kullanici.eposta`, `oneri.kod` | Aynı e-postayla iki hesap açılamaz. |
| `NOT NULL` | Zorunlu alanlar | Eksik veri girilemez. |
| `CHECK` | `guc_skoru BETWEEN 0 AND 100`, `guc_seviyesi IN ('zayif','orta','guclu')`, `dogru_sayisi <= soru_sayisi` vb. | Mantıksız değerler veritabanı seviyesinde reddedilir. |

> SQLite'ta yabancı anahtar kontrolü **varsayılan olarak kapalıdır**. Bu yüzden her bağlantıda `PRAGMA foreign_keys = ON` çalıştırılır (`app/veri/__init__.py`).

## İndeksler

| İndeks | Hızlandırdığı sorgu |
|---|---|
| `ix_analiz_kullanici_tarih (kullanici_id, analiz_tarihi DESC)` | "Kullanıcının analizlerini en yeniden eskiye getir." Raporda ve geçmiş ekranında en sık çalışan sorgu budur. |
| `ix_analiz_oneri_oneri (oneri_id)` | "Bu öneri hangi analizlerde verildi?" Bileşik anahtar `analiz_id` ile başladığı için bu sorgu o anahtarı kullanamaz. |
| `ix_quiz_kullanici (kullanici_id)` | Kullanıcının quiz sonuçları. |

İndeks okumayı hızlandırır ama her eklemede güncellenmesi gerekir ve yer kaplar. Bu yüzden yalnızca sık çalışan `WHERE`/`ORDER BY` sorgularına indeks eklendi. `oneri` tablosuna indeks eklenmedi, çünkü yalnızca 9 satır var. `UNIQUE` sütunlara (eposta, kod) SQLite indeksi zaten otomatik oluşturur.

Doğrulama: `EXPLAIN QUERY PLAN` çıktısında `USING INDEX ix_analiz_kullanici_tarih` görülür (`docs/ornek_sorgular.sql`, sorgu 8).

## Elle yazılmış ilişki açıklaması: Analiz ↔ Öneri (N-N)

Bir analize birden çok öneri verilir (ör. "uzunluğu artır" + "2FA aç"). Aynı öneri de birçok analizde kullanılır. Bu, **çoka-çok (N-N)** ilişkidir.

İlişkisel veritabanında N-N doğrudan kurulamaz. Önerileri analiz tablosunda `"UZUNLUK_ARTIR,IKI_FAKTOR"` gibi tek bir metin alanına yazmak **1NF'yi bozar** (sütun atomik olmaz, sorgulanamaz). Bu yüzden ilişki, iki adet 1-N ilişkiye bölünür ve arada bir **ara tablo** kurulur:

```sql
CREATE TABLE analiz_oneri (
    analiz_id    INTEGER NOT NULL REFERENCES analiz_kaydi(id) ON DELETE CASCADE,
    oneri_id     INTEGER NOT NULL REFERENCES oneri(id)        ON DELETE RESTRICT,
    oncelik      INTEGER NOT NULL DEFAULT 1 CHECK (oncelik BETWEEN 1 AND 5),
    kisisel_not  TEXT,
    PRIMARY KEY (analiz_id, oneri_id)
);
```

- Her satır "şu analize şu öneri verildi" bilgisidir.
- `PRIMARY KEY (analiz_id, oneri_id)` bileşik anahtardır ve aynı eşleşmenin iki kez eklenmesini engeller.
- `oncelik` ve `kisisel_not` ne yalnızca analize ne de yalnızca öneriye aittir; **eşleşmenin kendisine** aittir. Bu yüzden ara tabloda durur (2NF).
- Analiz silinirse eşleşmeler de silinir (`CASCADE`). Öneri ise kullanımdayken silinemez (`RESTRICT`), çünkü geçmiş raporlar bozulmasın.

Okurken iki `JOIN` ile birleştirilir:

```sql
SELECT o.baslik, ao.oncelik
FROM analiz_oneri ao
JOIN oneri o ON o.id = ao.oneri_id
WHERE ao.analiz_id = ?;
```

## CRUD veri erişim fonksiyonları

`backend/app/veri/repolar/` klasöründe her tablo için bir modül vardır:

| Modül | Create | Read | Update | Delete |
|---|---|---|---|---|
| `kullanici_repo` | `olustur` | `getir`, `eposta_ile_getir`, `listele` | `guncelle` | `sil` |
| `analiz_repo` | `olustur`, `oneri_ekle` | `getir`, `kullanici_analizleri`, `analiz_onerileri` | `sizinti_guncelle` | `sil` |
| `oneri_repo` | `olustur` | `listele`, `kod_ile_getir` | `guncelle` | `sil` |
| `quiz_repo` | `olustur` | `kullanici_sonuclari`, `en_iyi_puan` | – | `sil` |

### Örnek: bir CRUD işleminin SQL'i (kullanıcı ekleme)

```python
con.execute(
    "INSERT INTO kullanici (ad_soyad, eposta, sifre_hash) VALUES (?, ?, ?)",
    (ad_soyad, eposta.strip().lower(), sifre_hash),
)
con.commit()
```

1. `INSERT INTO kullanici (...)` komutu hangi tabloya ve hangi sütunlara yazılacağını belirtir. `id` ve `kayit_tarihi` yazılmaz, çünkü veritabanı bunları kendisi üretir (`AUTOINCREMENT`, `DEFAULT`).
2. `VALUES (?, ?, ?)` yer tutucudur. Değerler ayrı bir parametre olarak gönderilir ve SQL metnine eklenmez. Bu sayede `eposta` alanına zararlı SQL yazılsa bile komut olarak çalışmaz.
3. E-posta küçük harfe çevrilir; `UNIQUE` kısıtı aynı adresin büyük harfli bir kopyasını da yakalar.
4. `commit()` işlemi kalıcı hale getirir. Kısıtlardan biri bozulursa (ör. e-posta zaten varsa) `IntegrityError` oluşur ve kayıt eklenmez.

## Örnek (sentetik) veri — KVKK uyumu

`flask --app run ornek-veri` komutu 10 kullanıcı (2 demo hesabı + 8 test kullanıcısı), 26 analiz (son 5 aya yayılmış, sızıntı durumlarıyla), 109 analiz–öneri eşleşmesi, 11 quiz sonucu (demo kullanıcının 2'si gerçek deneme akışıyla), 5 alışkanlık kaydı ve demo kullanıcı için 15 günlük skor geçmişi üretir.

- Adlar "Test Kullanıcı N" şeklindedir; e-postalar `@ornek.test` alan adındadır. `.test` alan adı internette ayrılmıştır ve gerçek posta alamaz.
- Analiz kayıtları gerçek parolalardan değil, rastgele üretilmiş ölçümlerden oluşur.
- Sabit tohum (`seed=42`) kullanıldığı için her çalıştırmada aynı veri oluşur.
- Veri dökümü `docs/ornek_veri_dokumu.sql` dosyasındadır.

## DDL / DML

- **DDL** (Data Definition Language), yapıyı tanımlar: `CREATE TABLE`, `CREATE INDEX`, `ALTER`, `DROP`. Migration 001 baştan sona DDL'dir.
- **DML** (Data Manipulation Language), veriyi işler: `INSERT`, `SELECT`, `UPDATE`, `DELETE`. Migration 002 ve repo fonksiyonlarının hepsi DML'dir.


## Hafta 9–11 şema değişiklikleri

Eski migration dosyaları **hiç değiştirilmedi**; her değişiklik yeni bir dosyadır.

| Migration | Hafta | DDL | Neden |
|---|---|---|---|
| `007_sizinti_kontrolu.sql` | 9 | `ALTER TABLE analiz_kaydi ADD COLUMN sizinti_durumu … CHECK (… IN ('yapilmadi','temiz','sizmis','hata'))`, `UPDATE` ile eski kayıtların durumu, `ix_analiz_sizinti (kullanici_id, sizinti_durumu)` | `sizinti_sayisi = 0` "temiz" ile "kontrol edilmedi"yi ayıramıyordu |
| `008_kisisel_oneri.sql` | 10 | `aliskanlik` (**1-1**: PK = FK), `kisisel_oneri`, `kisisel_oneri_madde` (N-N ara tablo), `ai_gunluk`; 3 yeni katalog önerisi | Yapay zekâ bileşeni ve şeffaflık |
| `009_guvenlik_skoru.sql` | 11 | `skor_gecmisi` + `UNIQUE (kullanici_id, gun)` + bileşen sütunlarında `CHECK (0–100)` + `gun` biçim `GLOB` kısıtı | Günlük skor trendi |

### Dikkat çeken kısıtlar

| Kısıt | Nerede | Ne sağlar |
|---|---|---|
| `kullanici_id INTEGER PRIMARY KEY REFERENCES kullanici(id)` | `aliskanlik` | Kullanıcı başına en fazla bir satır (1-1) |
| `CHECK ((kaynak = 'yapay_zeka') = (model IS NOT NULL))` | `kisisel_oneri` | Yapay zekâ kaydında model adı zorunlu, kural kaydında yasak |
| `katalog_id REFERENCES oneri(id) ON DELETE RESTRICT` | `kisisel_oneri_madde` | Yapay zekâ katalog dışında öneri uyduramaz; kullanımdaki öneri silinemez |
| `UNIQUE (oneri_id, oncelik)` | `kisisel_oneri_madde` | Aynı öncelik iki maddeye verilemez |
| `UNIQUE (kullanici_id, gun)` | `skor_gecmisi` | Günde bir skor; `ON CONFLICT DO UPDATE` ile güncellenir |
| `ON DELETE CASCADE` | tüm yeni tablolar | Kullanıcı silinince alışkanlık, öneri, günlük ve skor kayıtları da silinir (KVKK: unutulma hakkı) |

### UPSERT örneği (alışkanlık kaydı)

```sql
INSERT INTO aliskanlik (kullanici_id, iki_faktor, parola_yoneticisi, tekrar_kullanim, sizintida_degistirir, parola_paylasir)
VALUES (?, ?, ?, ?, ?, ?)
ON CONFLICT (kullanici_id) DO UPDATE SET
    iki_faktor = excluded.iki_faktor, …, guncelleme_tarihi = datetime('now');
```

Satır yoksa eklenir, varsa güncellenir. `excluded`, eklenmeye çalışılan (çakışan) satırın değerleridir. Önce `SELECT` yapıp sonra `INSERT`/`UPDATE` seçmeye göre tek komuttur ve iki istek aynı anda gelse bile ikinci satır oluşamaz.

### Yeni CRUD repoları

| Repo | Create | Read | Update | Delete |
|---|---|---|---|---|
| `aliskanlik_repo` | `kaydet` (UPSERT) | `getir` | `kaydet` | `sil` |
| `kisisel_oneri_repo` | `kaydet` (öneri + maddeler tek işlemde), `gunluk_yaz` | `son_oneri`, `maddeler`, `gunluk_listele`, `son_bir_saatteki_cagri_sayisi` | – | (CASCADE) |
| `skor_repo` | `gunluk_kaydet` (UPSERT) | `gecmis`, `onceki` | `gunluk_kaydet` | (CASCADE) |
| `analiz_repo` (ek) | – | `son_kontrol_edilenler`, `ozet_istatistik`, `seviye_dagilimi`, `aylik_trend` | `sizinti_guncelle` | – |
| `quiz_repo` (ek) | – | `konu_basarisi`, `son_puanlar`, `ozet` | – | – |

Toplulaştırma sorgularının açıklaması: [farkindalik_raporu.md](farkindalik_raporu.md)
