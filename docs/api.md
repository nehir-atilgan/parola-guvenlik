# API Başvuru Belgesi — v1.0.0

Tüm uç noktalar `/api` altındadır ve **JSON** döndürür. Hata yanıtları her zaman `{"hata": "açıklama"}` biçimindedir.

**Kimlik doğrulama:** `POST /api/giris` ile alınan token her istekte `Authorization: Bearer <token>` başlığıyla gönderilir. Token 2 saat geçerlidir; veritabanında yalnızca SHA-256 özeti saklanır.

| Simge | Anlam |
|---|---|
| 🔒 | Giriş gerekli; yoksa veya süresi dolduysa **401** |
| 👑 | Yalnızca yönetici; kullanıcı rolü **403** alır |

| Kod | Ne zaman |
|---|---|
| 200 / 201 | Başarılı / kayıt oluşturuldu |
| 400 | Geçersiz girdi (mesaj neyin yanlış olduğunu söyler) |
| 401 / 403 | Giriş yok / yetki yok |
| 404 | Kayıt yok **veya başkasına ait** (var olup olmadığı açığa çıkmaz) |
| 409 | Çakışma (e-posta kayıtlı, deneme zaten gönderilmiş) |
| 429 | Hız sınırı (giriş denemesi, sızıntı sorgusu, öneri üretimi) |
| 502 / 503 / 504 | Dış servis (HIBP) hatalı yanıt / ulaşılamıyor / zaman aşımı |

---

## Genel

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/api/saglik` | `{"durum": "calisiyor", "veritabani": "bagli", "surum": "1.0.0"}` |
| GET | `/api/moduller` | Ana sayfa kartları: `[{kod, ad, aciklama, sayfa, giris}]` |
| GET | `/api/oneriler` | Öneri kataloğu (15 öneri) |

## Kimlik ve yönetici (Hafta 5)

| Yöntem | Yol | Gövde | Yanıt |
|---|---|---|---|
| POST | `/api/kayit` | `{ad_soyad, eposta, parola}` | 201 `{mesaj, kullanici}` · rol her zaman `kullanici` |
| POST | `/api/giris` | `{eposta, parola}` | `{token, kullanici}` · 5 hatalı denemede 15 dk kilit (429) |
| POST | `/api/cikis` 🔒 | — | Oturum sunucuda iptal edilir |
| GET | `/api/ben` 🔒 | — | `{kullanici, oturum_bitis, son_analizler, en_iyi_quiz_puani}` |
| GET | `/api/yonetici/kullanicilar` 🔒👑 | — | Kullanıcı listesi |
| PATCH | `/api/yonetici/kullanicilar/<id>/rol` 🔒👑 | `{rol}` | Kendi rolünü değiştiremez (400) |

## Parola Gücü Analizi (Hafta 6) + Sızıntı (Hafta 9)

### `POST /api/analiz`

```json
{ "parola": "Parola123", "kaydet": true, "sizinti_kontrol": true }
```

- `kaydet: true` için 🔒 gerekir (yoksa 401). Parola yanıtta, günlükte ve veritabanında **yer almaz**.
- `sizinti_kontrol: true` (yalnızca gerçek `true`): HIBP'ye özetin ilk 5 karakteri gönderilir. Servis çalışmazsa analiz yine döner.

```json
{
  "guc_skoru": 5, "guc_seviyesi": "zayif", "entropi_bit": 54, "kirilma_suresi": "anında",
  "uzunluk": 9, "buyuk_harf": true, "kucuk_harf": true, "rakam": true, "ozel_karakter": false,
  "olcutler": [{"ad": "Uzunluk", "puan": 22, "en_fazla": 40, "aciklama": "9 karakter"}, "…"],
  "cezalar": [{"neden": "Ardışık dizi içeriyor (ör. abc, 123)", "puan": -10}],
  "kurallar": ["En yaygın parolalar listesinde: skor en fazla 5.", "Bilinen veri sızıntılarında görülmüş: skor en fazla 10."],
  "bulgular": ["ardisik", "sizinti", "yaygin_parola"],
  "sizinti": {"durum": "sizmis", "sayi": 251682},
  "sizinti_durumu": "sizmis",
  "oneriler": [{"oncelik": 1, "kod": "SIZINTI_DEGISTIR", "baslik": "Parolanızı hemen değiştirin", "aciklama": "…", "rehber_slug": "veri-sizintilari"}],
  "analiz_id": 12
}
```

`sizinti.durum`: `yapilmadi` · `temiz` (`sayi: 0`) · `sizmis` (`sayi > 0`) · `hata` (`hata: "mesaj"`)

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/api/analizler` 🔒 | Kendi analiz geçmişi (son 50; `sizinti_durumu` dahil) |
| GET | `/api/analizler/<id>` 🔒 | Kendi analizi + önerileri (başkasınınki 404) |
| DELETE | `/api/analizler/<id>` 🔒 | Kendi analizini siler; bağlı öneriler CASCADE ile silinir |

### `GET /api/sizinti/<onek>` (Hafta 9)

`<onek>`: SHA-1 özetinin ilk 5 onaltılık karakteri (küçük harf kabul edilir). Parola veya tam özet **kabul edilmez** (400). IP başına dakikada 30 istek (429).

```json
{ "onek": "A719C", "kayit_sayisi": 912,
  "sonekler": { "C488E1086A03AD79D4595DA9C62BBAFC913": 251682, "…": 3 } }
```

Tarayıcı kendi sonekini (özetin kalan 35 karakteri) bu sözlükte arar.

## Rehber ve Quiz (Hafta 7)

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/api/rehber` | 7 konu |
| GET | `/api/rehber/<slug>` | Konu içeriği, anahtar noktalar, bağlı öneriler, önceki/sonraki |
| POST | `/api/quiz/baslat` 🔒 | 10 soru, 30 dk; açık deneme varsa onu döndürür. Doğru cevaplar gönderilmez |
| GET | `/api/quiz/<id>` 🔒 | Açık deneme veya sonuç (başkasınınki 404) |
| POST | `/api/quiz/<id>/gonder` 🔒 | `{"cevaplar": {"<soru_id>": <secenek_id>}}` → puan, soru soru değerlendirme |
| GET | `/api/quiz/gecmis` 🔒 | Quiz sonuçları |
| GET/POST | `/api/yonetici/quiz/sorular` 🔒👑 | Soru bankası / yeni soru |
| DELETE | `/api/yonetici/quiz/sorular/<id>` 🔒👑 | Kaldır (kullanılmışsa pasif yapılır) |
| POST | `/api/yonetici/quiz/sorular/<id>/etkinlestir` 🔒👑 | Pasif soruyu geri al |

## Kişisel Güvenlik Önerisi (Hafta 10)

### `PUT /api/aliskanlik` 🔒

```json
{ "iki_faktor": "bazilari", "parola_yoneticisi": false, "tekrar_kullanim": "bazen",
  "sizintida_degistirir": true, "parola_paylasir": false }
```

`iki_faktor`: `hepsi | bazilari | hicbiri` · `tekrar_kullanim`: `hic | bazen | sik` · diğerleri gerçek `true/false`. Yanıt: kaydedilen değerler + `guncelleme_tarihi`. `GET /api/aliskanlik` 🔒 doldurulmadıysa `null` döner.

### `POST /api/oneri/kisisel` 🔒 → 201

Alışkanlık, analiz istatistikleri ve quiz sonuçlarından öneri üretir. Hiç veri yoksa 400; saatte 10'dan fazla üretimde 429.

```json
{
  "id": 3, "tarih": "2026-12-10 21:48:13",
  "kaynak": "yapay_zeka", "model": "claude-haiku-5-5",
  "ozet": "Parolalarınız genelde kısa ve bazı hesaplarda tekrar ediyor; …",
  "maddeler": [{"oncelik": 1, "kod": "TEKRAR_KULLANMA", "baslik": "Her hesapta farklı parola kullanın",
                "aciklama": "…", "rehber_slug": "tekrar-kullanim"}],
  "seffaflik": "Açıklamalar yapay zekâ (claude-haiku-5-5) ile kişiselleştirildi; hangi önerilerin verileceğini kurallar belirledi. …"
}
```

`kaynak: "kural"` ise `model: null` ve açıklamalar kural tabanlıdır (anahtar yok, servis hatası veya geçersiz çıktı). `GET /api/oneri/kisisel` 🔒 son öneriyi döndürür (`null` olabilir).

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/api/ai-gunluk` 🔒 | Kendi yapay zekâ çağrıları (istem, yanıt, durum, süre) |
| GET | `/api/yonetici/ai-gunluk` 🔒👑 | Tüm çağrılar (`kullanici_id` dahil) |

## Güvenlik Skoru (Hafta 11)

### `GET /api/skor` 🔒

Güncel skoru hesaplar ve bugünün skorunu geçmişe yazar (günde bir satır, UPSERT).

```json
{
  "toplam": 36, "seviye": "riskli", "eksik_veri": false, "mesaj": null,
  "kurallar": ["Eksik bileşenlerin ağırlığı diğer bileşenlere oranlandı."],
  "bilesenler": [
    {"kod": "parola", "ad": "Parola gücü", "agirlik": 35, "etkin_agirlik": 58, "puan": 30,
     "aciklama": "Son 1 analizin ortalama güç skoru.", "tamamla": null},
    {"kod": "sizinti", "ad": "Sızıntı durumu", "agirlik": 20, "etkin_agirlik": 0, "puan": null,
     "aciklama": "…", "tamamla": {"metin": "Bir analizi sızıntı kontrolüyle birlikte kaydedin.", "sayfa": "analiz.html"}}
  ],
  "aliskanlik_dokumu": [{"alan": "iki_faktor", "puan": 15, "en_fazla": 30}, "…"]
}
```

`seviye`: `riskli` (0–49) · `gelismeli` (50–74) · `iyi` (75–100) · `null` (en az 2 bileşen yoksa).

`GET /api/skor/gecmis` 🔒 → `[{"gun": "2026-12-10", "toplam": 36, "parola": 30, "sizinti": null, "farkindalik": null, "aliskanlik": 45}]` (son 30 gün, eskiden yeniye)

## Farkındalık Raporu (Hafta 12)

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/api/bildirimler` 🔒 | `[{"tur": "tehlike|uyari|bilgi", "metin": "…", "baglanti": "sayfa.html"}]` |
| GET | `/api/rapor` 🔒 | `{olusturma_tarihi, surum, kullanici, skor, skor_gecmisi, analiz, quiz, oneriler, bildirimler}` |
| GET | `/api/rapor/disari-aktar?bicim=csv` 🔒 | `text/csv`, `;` ayırıcı, UTF-8 BOM, `Content-Disposition: attachment` |
| GET | `/api/rapor/disari-aktar?bicim=json` 🔒 | Raporun JSON dosyası; diğer biçimler 400 |

`analiz` alanı: `sayi, ortalama, en_dusuk, en_yuksek, ortalama_uzunluk, kisa_sayisi, buyuk_harf_orani, kucuk_harf_orani, rakam_orani, ozel_karakter_orani, sizmis_sayisi, kontrol_edilen_sayisi, son_tarih, seviye_dagilimi{zayif, orta, guclu}, aylik_trend[{ay, sayi, ortalama}]`

`quiz` alanı: `sayi, ortalama, en_iyi, son_tarih, konu_basarisi[{slug, baslik, soru_sayisi, dogru_sayisi, basari}]`

---

## Terminal komutları

```bash
flask --app run ornek-veri           # demo hesapları ve sentetik örnek veri
flask --app run db-durum             # uygulanan migration'lar ve tablo satır sayıları
flask --app run yonetici-yap e@ornek # kullanıcıya yönetici rolü
```
