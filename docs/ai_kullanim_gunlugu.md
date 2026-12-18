# Yapay Zekâ Kullanım Günlüğü

Ders kuralı: Yapay zekâdan alınan her kod parçası **öğrenci tarafından açıklanabilmelidir**. Bu günlük hangi işte yapay zekânın kullanıldığını, ne ürettiğini ve öğrencinin neyi doğrulaması ya da kendisi yapması gerektiğini kayıt altına alır.

- **Kullanılan araç:** Claude (Anthropic)
- **Kullanım biçimi:** Haftalık ders tablosu yapay zekâya verildi. Kod, test ve belgelerin ilk sürümü yapay zekâ tarafından üretildi, otomatik testlerle ve tarayıcıda denenerek doğrulandı, ardından GitHub'a yüklendi.

> ⚠️ **Öğrenciye not:** Ders tablosundaki "Öğrencinin Kendi Geliştireceği Bölümler" satırları, o bölümlerin öğrenci tarafından yazılmasını veya en azından satır satır anlaşılıp gerekçelendirilmesini bekler. Aşağıdaki "Öğrencinin yapması gerekenler" sütununu doldurup sözlüden önce ilgili dosyaları kendiniz açıklayabilecek hale gelin. Bu belgeyi dürüst tutmak, değerlendirmede sizin lehinizedir.

## Haftalık kayıt

| Hafta | Yapay zekânın ürettiği | Doğrulama | Öğrencinin yapması gerekenler / yaptıkları |
|---|---|---|---|
| 3 | Klasör yapısı, frontend/backend ayrımı, ER diyagramı, mimari şema, README, `.gitignore` | Uygulamanın açıldığı tarayıcıda görüldü | Varlıkları ve ilişkileri kendi cümleleriyle açıklayabilmek; klasör/katman yapısını gerekçelendirmek. _(doldurun)_ |
| 4 | Migration 001–002, migration çalıştırıcısı, CRUD repoları, örnek veri, 21 test | `pytest`, örnek sorgular çalıştırıldı | En az bir ilişkiyi (Analiz ↔ Öneri, N-N) elle açıklamak: `docs/veritabani.md`. _(doldurun)_ |
| 5 | Kimlik servisi, oturum tablosu, `@giris_gerekli` / `@rol_gerekli`, giriş/kayıt/panel/yönetici sayfaları | 42 test, tarayıcıda kayıt → giriş → yetkisiz erişim → çıkış | Hash + tuz akışını ve rol kontrolünü kendi başına anlatabilmek. _(doldurun)_ |
| 6 | Parola analiz servisi (ölçütler, desenler, skor), analiz sayfası, migration 004 | 82 test, tarayıcıda örnek parolalar | **Çekirdek mantık:** skor formülünü ve iş kurallarını satır satır açıklamak (`parola_analiz.py`). _(doldurun)_ |
| 7 | Rehber içeriği (7 konu, 21 soru), migration 005–006, quiz servisi, rehber/quiz sayfaları | 115 test, tarayıcıda tam quiz, yenileme sonrası devam, mobil görünüm | **Çekirdek mantık:** soru seçimi, cevap doğrulama ve puanlama (`quiz_servisi.py`). Rehber metinlerini okuyup gerekirse kendi ifadelerinizle düzenleyin. _(doldurun)_ |
| 8 | Entegrasyon testi, Render yayın dosyası, hata düzeltmeleri, `v0.8.0` etiketi, demo senaryosu, bu günlük, ilerleme raporu | 121 test, tarayıcıda uçtan uca senaryo | Demo senaryosunu kendiniz sunmak; canlı linki Render'da açmak. _(doldurun)_ |
| 9 | `sizinti_kontrol.py` (k-anonimlik, önbellek, hız sınırı, hata yönetimi), `/api/sizinti/<onek>`, `sizinti.html` (tarayıcıda SHA-1), migration 007, 26 test | Testler sahte HIBP ile; tarayıcıdaki SHA-1 öneki Python ile karşılaştırıldı (`A719C`) | **Kendi geliştirmesi gereken:** API çağrısını ve hata yönetimini açıklamak; anahtarın (LLM) ortam değişkeninde tutulduğunu göstermek. `_http_getir` ve `onek_sorgula`'yı satır satır anlatabilmek. _(doldurun)_ |
| 10 | `oneri_servisi.py` (profil, kurallar, istem, çıktı doğrulama, yedek), `aliskanlik` formu, `oneri.html`, migration 008, yönetici "Yapay zekâ günlüğü", 31 test | Sahte yapay zekâ ile geçerli/boş/bozuk/kısmi çıktılar denendi; istemde kişisel veri olmadığı test edildi | **Kendi geliştirmesi gereken:** istem tasarımı ve çıktı işleme. `istem_olustur` ve `ciktiyi_dogrula`'yı kendi cümlelerinizle açıklayın; istemi kendi üslubunuzla yeniden yazmayı deneyin. _(doldurun)_ |
| 11 | `skor_servisi.py` (ağırlıklar, K1–K4 kuralları), `skor_gecmisi` (migration 009), gösterge ve trend grafiği | 28 test (ağırlıklı ortalama elle hesaplanıp karşılaştırıldı) | **Çekirdek mantık:** ağırlıkları neden böyle seçtiğinizi savunmak; `skor_hesapla`'yı satır satır açıklamak. Ağırlıkları kendiniz değiştirip testlerin nasıl etkilendiğini görün. _(doldurun)_ |
| 12 | `rapor_servisi.py` (toplulaştırma, bildirimler, CSV/JSON), `rapor.html`, `grafik.js` (bağımlılıksız SVG grafikler) | CSV indirildi ve içeriği kontrol edildi; boş kullanıcıda çökmediği test edildi | **Kendi geliştirmesi gereken:** metrik/hesap mantığı (`ozet_istatistik` SQL'i) ve görselleştirme. Bir metriği kendiniz ekleyin. _(doldurun)_ |
| 13 | 41 yeni test (sınır durumları, regresyon, LLM istek biçimi, CLI), kapsam ölçümü, `test_raporu.md`, `hata_listesi.md` | 267 test, %97 kapsam | **Kendi geliştirmesi gereken:** birkaç anlamlı testi kendiniz yazmak; bir hatayı adım adım ayıklayıp raporlamak (H-08 örneğini kendi sözlerinizle anlatın). _(doldurun)_ |
| 14 | README, `api.md`, modül belgeleri, `.env.example`, `render.yaml` güncellemesi, erişilebilirlik (atlama bağlantısı, `aria-current`, odak çerçevesi), mobil düzen, yazdırma CSS'i | Kurulum adımları temiz klasörde denendi; 390 px ekranda görüntü alındı | **Kendi geliştirmesi gereken:** mimari ve modül açıklamalarını kendiniz yazmak (README'deki "Mimari" bölümünü kendi cümlelerinizle düzenleyin); kurulumu temiz bir bilgisayarda denemek. _(doldurun)_ |
| 15 | `v1.0.0`, final entegrasyon testi, `final_teknik_rapor.md`, `sozlu_sinav_hazirligi.md`, savunma sunumu, final demo senaryosu | 267 test; uçtan uca senaryo tarayıcıda | **Kendi geliştirmesi gereken:** tüm sistemi uçtan uca kendiniz anlatmak; sunumu ve demoyu kendiniz hazırlayıp prova etmek. _(doldurun)_ |

## Yapay zekâ önerisinin değiştirildiği / reddedildiği yerler

Bu bölüm, yapay zekânın ilk önerisinin neden değiştirildiğini gösterir. Sözlüde "yapay zekâya körü körüne güvenmedim" demenin kanıtıdır. Kendi örneklerinizi de ekleyin.

| Konu | İlk öneri / durum | Son karar | Neden |
|---|---|---|---|
| Veritabanı | PostgreSQL + SQLAlchemy ORM (Hafta 3) | SQLite + saf SQL (Hafta 4) | Kurulum gerektirmez; SQL açıkça görülür ve açıklanabilir. |
| Proje yapısı | Tek Flask uygulaması, sunucu tarafında HTML (Hafta 3) | `frontend/` + `backend/` ayrımı | Öğrencinin isteği; bağımsız katmanlar. |
| Quiz puanı | `round(d * 100 / n)` | `(d*200 + n) // (2n)` | `round()` 0,5'i çift sayıya yuvarlıyor; test bunu yakaladı (Hafta 8). |
| Canlı yayın | İki ayrı servis (frontend + backend) | Flask frontend'i de sunuyor, tek servis | Tek link, CORS gerekmez, ücretsiz planda tek servis yeterli. |
| Sızıntı kontrolü (H9) | Parolanın özetini her zaman backend'de almak | Sızıntı sayfasında özet **tarayıcıda**; analiz sayfasında backend'de | Hafta 8 planında "parola tarayıcıda özetlenecek" denmişti; ayrı sayfada parola bilgisayardan hiç çıkmıyor. Analizde parola zaten geldiği için ikinci yol da güvenli. |
| Yapay zekâ (H10) | Önerileri tamamen yapay zekâya seçtirmek | Kurallar seçer, yapay zekâ yalnızca açıklar | Yapay zekâ yanlış bir *öneri* veremesin; davranış test edilebilir olsun; anahtar yokken de çalışsın. |
| Yapay zekâ (H10) | Yanıtı olduğu gibi göstermek | JSON şeması + uzunluk + URL/HTML/e-posta yasağı + katalog kodu kontrolü | Boş/bozuk/uydurma çıktılar testte yakalandı (`test_gecersiz_ciktilar_reddedilir`). |
| Skor (H11) | Eksik bileşen = 0 puan | Ağırlıklar kalan bileşenlere oranlanır, en az 2 bileşen | Quiz çözmemiş birine 0 vermek skoru haksız yere düşürüyordu. |
| Skor geçmişi (H11) | Bileşenleri JSON metni olarak saklamak | Ayrı sütunlar + `CHECK` | SQL ile sorgulanabilir ve kısıtlanabilir (normalizasyon, 1NF). |
| Grafikler (H12) | Chart.js kütüphanesi | Kendi küçük SVG fonksiyonlarımız (`grafik.js`) | Dış bağımlılık yok, çevrimdışı çalışır, kod açıklanabilir. |
| Test kapsamı (H13) | `pytest-cov` | Geliştirme ortamında kurulamadığı için kapsam Python'un yerleşik izleme aracıyla ölçüldü; `requirements-dev.txt`'e `pytest-cov` eklendi | Öğrenci kendi bilgisayarında `pytest --cov=app` ile aynı ölçümü yapabilir. |

## Satır satır açıklama örneği (Hafta 8 sözlü sorusu 4)

`backend/app/veri/repolar/quiz_repo.py`:

```python
def puan_hesapla(dogru_sayisi, soru_sayisi):
    if soru_sayisi <= 0:          # 1
        return 0                  # 2
    return (dogru_sayisi * 200 + soru_sayisi) // (2 * soru_sayisi)   # 3
```

1. Sıfıra bölme hatasını önler. Soru yoksa puan 0'dır.
2. Erken dönüş yapılır.
3. Puan normalde `d / n × 100` formülüyle hesaplanır. "Yarım yukarı" yuvarlamak için sonuca 0,5 eklenip aşağı yuvarlanır: `⌊d×100/n + 0,5⌋`. Kesirden kurtulmak için pay ve payda 2 ile çarpılır: `⌊(d×200 + n) / 2n⌋`. `//` tamsayı bölmesidir (aşağı yuvarlar). Örnek: d=1, n=8 → (200+8)//16 = 208//16 = **13** (12,5 → 13).


## Satır satır açıklama örneği (Hafta 11: skor hesabı)

`backend/app/servisler/skor_servisi.py`:

```python
def skor_hesapla(bilesenler, sizmis_var=False, iki_faktor_yok=False):
    mevcut = {ad: p for ad, p in bilesenler.items() if p is not None}          # 1
    kurallar = []
    if len(mevcut) < EN_AZ_BILESEN:                                             # 2
        return None, kurallar
    agirlik_toplami = sum(AGIRLIKLAR[ad] for ad in mevcut)                      # 3
    toplam = round(sum(AGIRLIKLAR[ad] * p for ad, p in mevcut.items()) / agirlik_toplami)  # 4
    if len(mevcut) < len(AGIRLIKLAR):
        kurallar.append("Eksik bileşenlerin ağırlığı diğer bileşenlere oranlandı.")
    if sizmis_var and toplam > SIZINTI_UST_SINIR:                               # 5
        toplam = SIZINTI_UST_SINIR
        kurallar.append(...)
    if iki_faktor_yok and toplam > IKI_FAKTOR_UST_SINIR:                        # 6
        toplam = IKI_FAKTOR_UST_SINIR
        kurallar.append(...)
    return max(0, min(100, toplam)), kurallar                                   # 7
```

1. Verisi olmayan (None) bileşenler atılır (kural K1).
2. İkiden az bileşen varsa skor hesaplanmaz (K2).
3. Yalnızca mevcut bileşenlerin ağırlıkları toplanır. Örnek: quiz yoksa 35 + 20 + 25 = 80.
4. Ağırlıklı ortalama: her puan kendi ağırlığıyla çarpılır, toplam ağırlığa bölünür. Böylece eksik bileşenin payı diğerlerine **oranlı** dağılmış olur.
5. Sızmış parola varsa üst sınır 49 (K3). `toplam > …` kontrolü, zaten düşük olan skorun yükseltilmemesi içindir.
6. 2FA hiç yoksa üst sınır 74 (K4).
7. Güvenlik için 0–100 aralığına sıkıştırılır.

## Satır satır açıklama örneği (Hafta 9: k-anonimlik)

```python
def parola_sizinti_sayisi(parola):
    onek, sonek = sha1_parcala(parola)          # 1
    return onek_sorgula(onek).get(sonek, 0)     # 2
```

1. `hashlib.sha1(parola.encode("utf-8")).hexdigest().upper()` → 40 karakterlik özet; ilk 5'i önek, kalan 35'i sonek.
2. Dışarıya yalnızca önek gider (`onek_sorgula`). Dönen sözlükte bizim sonekimiz varsa görülme sayısı, yoksa 0 döner. Karşılaştırma bizim sunucumuzda yapılır; HIBP sonekimizi hiç görmez.
