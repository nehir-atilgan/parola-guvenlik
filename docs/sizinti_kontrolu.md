# Sızıntı Kontrolü Modülü (Hafta 9) — Harici API Entegrasyonu

Parolanın bilinen veri sızıntılarında görülüp görülmediği **Have I Been Pwned (HIBP) "Pwned Passwords"** servisiyle kontrol edilir. Servis ücretsizdir ve API anahtarı istemez; yalnızca her istekte bir `User-Agent` başlığı ister.

| | |
|---|---|
| Servis | `backend/app/servisler/sizinti_kontrol.py` |
| Uç nokta | `backend/app/api/sizinti_routes.py` → `GET /api/sizinti/<onek>` |
| Analiz entegrasyonu | `POST /api/analiz` gövdesinde `"sizinti_kontrol": true` |
| Sayfa | `frontend/sizinti.html` + `js/sizinti.js` |
| Şema | `migrations/007_sizinti_kontrolu.sql` (`analiz_kaydi.sizinti_durumu`) |
| Testler | `tests/test_sizinti.py` (26 test, gerçek HIBP'ye hiç bağlanmaz) |

## 1. Güvenli sorgu: k-anonimlik

Parola veya tam özeti **hiçbir zaman** dışarı gönderilmez.

```mermaid
sequenceDiagram
    participant T as Tarayıcı (sizinti.js)
    participant B as Backend (/api/sizinti)
    participant H as HIBP API
    T->>T: SHA-1("Parola123") = A719C | C488E1086A03AD79D4595DA9C62BBAFC913
    T->>B: GET /api/sizinti/A719C   (yalnızca 5 karakter)
    B->>H: GET /range/A719C   (Add-Padding: true)
    H-->>B: ~900 satır "SONEK:SAYI" (+ sayısı 0 olan sahte dolgu satırları)
    B-->>T: {"sonekler": {...}}   (dolgu satırları atıldı)
    T->>T: Kendi sonekini listede ara → 251.682 kez görülmüş
```

- SHA-1 özetinin ilk 5 karakteri 16⁵ ≈ 1 milyon olasılıktan biridir; aynı önek yüzlerce farklı parolaya aittir. HIBP ve bizim sunucumuz **hangi parolanın sorulduğunu bilemez**.
- `Add-Padding: true` başlığı yanıta sahte satırlar ekletir; yanıtın boyutu bile bilgi sızdırmaz. Bu satırların sayısı `0`'dır ve `_yaniti_ayristir` bunları atar.
- **İki yol:** `sizinti.html` özetini tarayıcıda (Web Crypto API) alır; parola bilgisayardan hiç çıkmaz. `analiz.html` ise parolayı zaten güç analizi için gönderdiğinden özet backend'de alınır; HIBP'ye yine yalnızca önek gider.
- Tarayıcıda SHA-1 için "güvenli bağlam" gerekir (`https://` veya `127.0.0.1`/`localhost`). Aksi hâlde sayfa açıklayıcı bir hata gösterir.

> **SHA-1 kırık bir algoritma değil mi?** Burada imza veya parola saklama için değil, HIBP veritabanındaki kayıtlarla **eşleştirme anahtarı** olarak kullanılıyor; HIBP veritabanı SHA-1 ile dizinlendiği için başka seçenek yok. Sitemize giriş parolaları scrypt ile saklanır (Hafta 5).

## 2. API çağrısı ve hata yönetimi

| Durum | Ne olur | Kullanıcıya |
|---|---|---|
| Zaman aşımı (`HIBP_ZAMAN_ASIMI`, varsayılan 5 sn) | `SizintiHatasi(504)` | "Sızıntı servisi zamanında yanıt vermedi…" |
| Bağlantı hatası (internet yok, DNS) | `SizintiHatasi(503)` | "Sızıntı servisine şu anda ulaşılamıyor…" |
| HIBP 429 (hız sınırı) | `SizintiHatasi(503)` | "Çok fazla istek… bir dakika sonra" |
| HIBP 5xx / beklenmeyen kod | `SizintiHatasi(502)` | "Beklenmeyen bir yanıt verdi (HTTP …)" |
| Bozuk / boş satırlar | Atlanır | — |
| Geçersiz önek (`abc`, 40 karakterlik tam özet, `ZZZZZ`) | `400`, dış servise hiç gidilmez | "Önek 5 karakterlik onaltılık…" |

**Zarif bozulma:** Analiz sayfasında sızıntı servisi çökerse analiz yine döner; yalnızca sızıntı bölümü `{"durum": "hata", "hata": "…"}` olur ve kayıt `sizinti_durumu = 'hata'` ile yazılır.

## 3. Hız sınırı ve önbellek

- **Bizim hız sınırımız (`HizSiniri`):** IP başına dakikada `SIZINTI_DAKIKA_SINIRI` (varsayılan 30) istek. Aşılırsa `429`. Amaç: sitemizin başkalarının HIBP'yi sorgulamak için kullanabileceği açık bir vekil sunucuya dönüşmesini engellemek. Kayan pencere yöntemi kullanılır (son 60 saniyedeki istek zamanları bir kuyrukta tutulur).
- **Canlı ortam:** Render isteği bir vekil sunucudan geçirir; `request.remote_addr` herkes için aynı olurdu. `PROXY_ARKASINDA=1` ile `ProxyFix` devreye girer ve gerçek ziyaretçi IP'si `X-Forwarded-For`'dan okunur. Yerelde bu ayar kapalıdır; aksi hâlde başlığı sahteleyerek sınır atlatılabilirdi (bkz. hata listesi H-07 ve testleri).
- **Önbellek (`OnBellek`):** Aynı önek 10 dakika içinde tekrar sorulursa HIBP'ye gidilmez. En fazla 1000 önek tutulur; dolarsa en eski atılır. Hatalı yanıtlar önbelleğe alınmaz.

## 4. İş kuralı ve veri modeli

**Kural:** Sızıntıda görülmüş parola, ne kadar uzun olursa olsun güvenli değildir (saldırganlar sızıntı listelerini ilk önce dener). `parola_analiz.sizinti_kuralini_uygula`:

- skor en fazla **10** (her zaman "zayıf"), kırılma süresi "anında",
- `sizinti` bulgusu eklenir ve **`SIZINTI_DEGISTIR`** önerisi ilk sıraya çıkar → "Veri sızıntıları" rehber konusuna bağlanır.

**Şema değişikliği (007):** Hafta 3'ten beri var olan `sizinti_sayisi = 0` hem "temiz" hem "hiç kontrol edilmedi" anlamına geliyordu. Skor modülü bu ikisini ayırmak zorunda olduğu için `sizinti_durumu` sütunu eklendi (`yapilmadi | temiz | sizmis | hata`, `CHECK` kısıtlı) ve sık sorgu için `ix_analiz_sizinti` indeksi oluşturuldu. Eski migration dosyaları değiştirilmedi.

## 5. Testler (ağ kullanılmadan)

`tests/conftest.py` içindeki `dis_servisleri_kapat` fikstürü **her testte** `_http_getir` fonksiyonunu "ağ yok" hatası veren bir sahtesiyle değiştirir; yanlışlıkla internete çıkan test olamaz. `sahte_hibp` fikstürü gerçek HIBP biçiminde yanıt üretir ve gönderilen URL'leri kaydeder. Böylece şu doğrulanır: yalnızca önek gönderiliyor, sonek ve parola URL'de yok, dolgu satırları atılıyor, önbellek ikinci isteği engelliyor, her hata kodu doğru mesaja dönüşüyor.
