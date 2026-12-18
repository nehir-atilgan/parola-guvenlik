# Yapay Zekâ Bileşeni: Kişisel Güvenlik Önerisi (Hafta 10)

Kullanıcının alışkanlıklarına, kaydettiği analizlere ve quiz sonuçlarına göre **kişisel güvenlik önerisi** üretir. Yapay zekâ bu bileşende çekirdek işlev olarak kullanılır; ancak tek başına karar vermez ve çalışmadığında sistem yine öneri üretir.

| | |
|---|---|
| Servis | `backend/app/servisler/oneri_servisi.py` |
| Uç noktalar | `backend/app/api/kisisel_routes.py` (`/api/aliskanlik`, `/api/oneri/kisisel`, `/api/ai-gunluk`) |
| Sayfa | `frontend/oneri.html` + `js/oneri.js`; yönetici sayfasında "Yapay zekâ günlüğü" sekmesi |
| Şema | `migrations/008_kisisel_oneri.sql` |
| Testler | `tests/test_kisisel_oneri.py` (31) + yapay zekâ istek biçimi testleri `test_sinir_durumlari.py` |

## 1. Akış

```mermaid
flowchart LR
    A["Alışkanlık formu<br/>(aliskanlik)"] --> P
    B["Analiz istatistikleri<br/>(SQL toplulaştırma)"] --> P
    C["Quiz konu başarısı"] --> P
    P["1. Anonim PROFİL<br/>(yalnızca sayılar,<br/>kategoriler)"] --> K["2. KURALLAR<br/>en fazla 5 aday öneri<br/>(öncelik sıralı)"]
    K --> I["3. İSTEM<br/>profil + adaylar"]
    I --> L{"LLM_API_KEY<br/>var mı?"}
    L -- evet --> Y["Yapay zekâ çağrısı"]
    Y --> D{"4. Çıktı<br/>doğrulama"}
    D -- geçerli --> S["Kayıt: kaynak = yapay_zeka"]
    D -- geçersiz --> F
    Y -- hata/zaman aşımı --> F
    L -- hayır --> F["5. YEDEK: kural<br/>açıklamaları"]
    F --> S2["Kayıt: kaynak = kural"]
    Y & F -.-> G["6. ai_gunluk"]
```

**İş bölümü:** *Hangi* önerilerin verileceğine **kurallar** karar verir (öngörülebilir, test edilebilir). Yapay zekâ yalnızca her önerinin **neden bu kişiye özel olduğunu** kullanıcının verisine bakarak açıklar ve kısa bir özet yazar. Bu sayede yapay zekâ yanlış bir şey söylese bile yanlış bir *öneri* veremez.

## 2. Alışkanlık verisi

`aliskanlik` tablosu (kullanıcı başına tek satır, **1-1** ilişki; UPSERT ile güncellenir):

| Alan | Değerler | Kullanıldığı yer |
|---|---|---|
| `iki_faktor` | `hepsi` · `bazilari` · `hicbiri` | Öneri (IKI_FAKTOR), skor (30 puan), skor kuralı K4 |
| `parola_yoneticisi` | evet/hayır | Öneri (PAROLA_YONETICI), skor (25) |
| `tekrar_kullanim` | `hic` · `bazen` · `sik` | Öneri (TEKRAR_KULLANMA), skor (25) |
| `sizintida_degistirir` | evet/hayır | Öneri (SIZINTI_DEGISTIR), skor (10) |
| `parola_paylasir` | evet/hayır | Öneri (PAROLA_PAYLASMA), skor (10) |

Girdi doğrulama `aliskanlik_dogrula` fonksiyonundadır: seçenekler sabit listedir, evet/hayır alanları gerçek `true/false` olmalıdır (`"evet"` metni reddedilir).

## 3. Kurallar (aday öneriler, öncelik sırasıyla)

| # | Koşul | Öneri kodu |
|---|---|---|
| 1 | Kaydedilen bir analizde sızmış parola var | `SIZINTI_DEGISTIR` |
| 2 | Parolayı bazen/sık tekrar kullanıyor | `TEKRAR_KULLANMA` |
| 3 | Parola yöneticisi yok | `PAROLA_YONETICI` |
| 4 | 2FA bazı hesaplarda veya hiçbirinde | `IKI_FAKTOR` |
| 5 | Analizlerin %50+'sı 12 karakterden kısa | `UZUNLUK_ARTIR` |
| 6 | Ortalama güç skoru < 70 | `PAROLA_CUMLESI` |
| 7 | Parolasını paylaşıyor | `PAROLA_PAYLASMA` |
| 8 | Quizde %60'ın altında kalan konu var | `FARKINDALIK_TEKRAR` (en zayıf konunun rehber sayfasına bağlanır) |
| 9 | Hiç sızıntı kontrolü yapmamış | `SIZINTI_KONTROL_ET` |
| 10 | Sızıntı haberinde parolasını değiştirmiyor | `SIZINTI_DEGISTIR` |

İlk 5 aday alınır. Hiç aday yoksa yapay zekâ çağrılmaz (`durum = 'atlandi'`) ve "alışkanlıklarınız iyi durumda" özeti gösterilir.

## 4. İstem (prompt) tasarımı

- **Sistem istemi:** rol (farkındalık asistanı), dil ve üslup (Türkçe, sade, korkutmayan), yasaklar (veride olmayanı uydurma, URL/marka/HTML yok), biçim (yalnızca JSON).
- **Kullanıcı istemi:** görev tanımı + anonim profil (JSON) + aday öneriler ve *neden seçildikleri* + kesin çıktı biçimi ve uzunluk sınırı.
- **Sıcaklık 0.3:** tutarlı, az "yaratıcı" yanıtlar.
- Yapay zekâya kural gerekçesi de verilir ("Analiz edilen parolaların %100'ü 12 karakterden kısa") → açıklama somut veriye dayanır.

Gönderilen istemin tam bir örneği yönetici sayfasındaki "Yapay zekâ günlüğü" sekmesinde ve kullanıcının kendi öneri sayfasında görülebilir.

## 5. Çıktı doğrulama (`ciktiyi_dogrula`)

| Kontrol | Başarısızsa |
|---|---|
| Yanıtta JSON nesnesi var mı? (```` ```json ```` çiti ve öndeki/arkadaki metin ayıklanır) | Tümü reddedilir → yedek |
| `ozet` metin mi, 20–400 karakter mi? | Tümü reddedilir → yedek |
| Madde kodu aday listesinde mi? (uydurulan kod) | O madde atılır |
| Aynı kod ikinci kez geldi mi? | İkincisi atılır |
| Açıklama 20–400 karakter mi; URL, HTML etiketi, e-posta adresi içeriyor mu? | O madde atılır, yerine kural açıklaması konur |
| Hiç geçerli madde kalmadı mı? | Tümü reddedilir → yedek |

Ek savunma: Frontend yapay zekâ metnini `textContent` ile ekler (HTML olarak işlenmez); veritabanında `aciklama` uzunluğu `CHECK` ile sınırlıdır; madde `katalog_id` yabancı anahtarıyla gerçek bir katalog önerisine bağlanmak zorundadır.

## 6. Hata ve boş çıktı yönetimi

| Durum | `ai_gunluk.durum` | Kullanıcı ne görür? |
|---|---|---|
| `LLM_API_KEY` tanımlı değil | `atlandi` | Kural tabanlı öneri + "yapay zekâ kullanılmadı" notu |
| Zaman aşımı / bağlantı / 401 / 5xx | `hata` | Kural tabanlı öneri |
| Boş veya bozuk çıktı | `gecersiz_cikti` | Kural tabanlı öneri |
| Kısmen geçerli çıktı | `basarili` | Geçerli maddeler yapay zekâdan, eksikler kuraldan |
| Saatte 10'dan fazla üretim | — | `429` "Bir saatte en fazla 10 öneri…" (maliyet sınırı) |

## 7. Gizlilik, etik ve şeffaflık

- **Hassas veri gönderilmez:** Profilde ad, e-posta, parola, parola özeti ve tarih **yoktur**; yalnızca yuvarlanmış sayılar ve sabit kategoriler vardır. `test_istem_kisisel_veri_icermez` testi, adı "Zeynep Yıldız" olan ve "Zeynep2001!" parolasını analiz eden bir kullanıcının isteminde bu değerlerin hiçbirinin geçmediğini doğrular.
- **API anahtarı** yalnızca ortam değişkenindedir (`LLM_API_KEY`); depoda, yanıtlarda ve günlükte görünmez (test edilir).
- **Şeffaflık:** Her önerinin yanında kaynağı ("🤖 Yapay zekâ ile kişiselleştirildi (model)" / "📋 Kural tabanlı") ve ne gönderildiği yazılır. Kullanıcı kendi istemlerini, yönetici tüm çağrıları görebilir.
- **İnsan denetimi:** Önerilerin kapsamını kurallar ve katalog belirler; yapay zekâ yalnızca dil üretir.

## 8. Yapılandırma

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `LLM_API_KEY` | (boş) | Boşsa yapay zekâ kullanılmaz, uygulama yine çalışır |
| `LLM_API_URL` | `https://api.anthropic.com/v1/messages` | `anthropic.com` içermiyorsa OpenAI uyumlu `/chat/completions` biçimi kullanılır (OpenAI, Gemini'nin OpenAI uyumlu ucu, Groq, Ollama…) |
| `LLM_MODEL` | `claude-haiku-5-5` | Model adı |
| `LLM_ZAMAN_ASIMI` | `20` | Saniye |

## 9. Bu işlevi yapay zekâ olmadan yapabilir miydik?

Evet, yedek yöntem tam olarak budur: kural gerekçesi + katalog açıklaması. Fark **kişiselleştirme ve bağlamdır**: yedek açıklama "Parola yöneticisi kullanmıyor. Parola yöneticisi her site için güçlü ve benzersiz parola üretip saklar." gibi iki ayrı cümleyi yan yana koyar. Yapay zekâ ise birden çok veriyi birleştirerek tek bir anlamlı açıklama yazabilir ("Parolalarınız kısa ve bazı hesaplarda tekrar ediyor; parola yöneticisi bu iki sorunu birden çözer."). Bedeli: dış servise bağımlılık, maliyet, gecikme ve doğrulama ihtiyacı; bu yüzden yapay zekâ "olmazsa olmaz" değil, "olursa daha iyi" katmanı olarak tasarlandı.
