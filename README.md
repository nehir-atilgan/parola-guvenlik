# 🔐 Parola Güvenliği ve Sızıntı Farkındalık Aracı

Kullanıcıların parola gücünü analiz eden, parolanın bilinen veri sızıntılarında yer alıp almadığını kontrol eden, alışkanlıklarına göre **yapay zekâ destekli kişisel güvenlik önerileri** sunan, kişisel **güvenlik skoru** hesaplayan ve indirilebilir **farkındalık raporu** üreten bir web uygulaması.

> Bilgisayar Uygulamaları I — Proje Tabanlı Ders · Proje P25 (Siber Güvenlik – Savunma/Farkındalık) · **Sürüm 1.0.0**

## Problem

Kullanıcılar zayıf ve birden çok hesapta tekrar eden parolalar kullanıyor ve parolalarının sızıntılarda ele geçirildiğinden habersiz kalıyor. Zayıf parola en yaygın güvenlik açığıdır; farkındalık, savunmanın ilk adımıdır.

**Hedef kullanıcılar:** Bireysel kullanıcılar ve kurum çalışanları.

## 🌐 Canlı demo

| | |
|---|---|
| **Canlı site** | _Render'da yayınlandıktan sonra buraya eklenecek_ → kurulum: [docs/yayinlama.md](docs/yayinlama.md) |
| Yönetici hesabı | `yonetici@ornek.test` / `Yonetici123` |
| Kullanıcı hesabı | `kullanici@ornek.test` / `Kullanici123` |

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/nehir-atilgan/parola-guvenlik)

> Ücretsiz sunucu 15 dakika kullanılmayınca uyur; ilk açılış 30–60 saniye sürebilir.

## Modüller

| Modül | Ne yapar | Hafta | Belge |
|---|---|---|---|
| Kullanıcı yönetimi | Kayıt, giriş, oturum, rol tabanlı erişim, hesap kilitleme | 5 | [guvenlik_notu.md](docs/guvenlik_notu.md) |
| Parola Gücü Analizi | Uzunluk, çeşitlilik, desenler, kişisel bilgi; 0–100 skor, kırılma süresi, öneriler | 6 | [parola_gucu_analizi.md](docs/parola_gucu_analizi.md) |
| Farkındalık Rehberi + Quiz | 7 konu, 21+ soruluk banka, 10 soru / 30 dk, sunucu tarafı puanlama | 7 | [rehber_quiz.md](docs/rehber_quiz.md) |
| **Sızıntı Kontrolü** | Have I Been Pwned, **k-anonimlik** (yalnızca SHA-1'in ilk 5 karakteri gönderilir) | 9 | [sizinti_kontrolu.md](docs/sizinti_kontrolu.md) |
| **Kişisel Öneriler (Yapay Zekâ)** | Alışkanlık + analiz + quiz verisinden kişisel öneri; çıktı doğrulama, yedek yöntem, şeffaflık günlüğü | 10 | [kisisel_oneri.md](docs/kisisel_oneri.md) |
| **Kişisel Güvenlik Skoru** | 4 bileşenli ağırlıklı skor, iş kuralları, günlük trend | 11 | [guvenlik_skoru.md](docs/guvenlik_skoru.md) |
| **Farkındalık Raporu** | Metrikler, grafikler, bildirimler; CSV / JSON / PDF dışa aktarma | 12 | [farkindalik_raporu.md](docs/farkindalik_raporu.md) |

## Teknolojiler

- **Backend:** Python 3.12+, Flask (REST API, JSON), gunicorn (canlı)
- **Frontend:** HTML, CSS, saf JavaScript (`fetch`); grafikler harici kütüphane olmadan SVG ile
- **Veritabanı:** SQLite, saf SQL, 9 sürümlü migration dosyası
- **Harici servisler:** Have I Been Pwned Pwned Passwords (anahtar gerekmez) · LLM API (Anthropic veya OpenAI uyumlu; **isteğe bağlı**)
- **Test:** pytest — 267 test, %97 satır kapsamı
- **Yayın:** Render.com (`render.yaml`)

## Kurulum ve çalıştırma (yerel)

Gerekli: Python 3.12 veya üstü.

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # macOS/Linux: cp .env.example .env
flask --app run ornek-veri     # demo hesapları ve sentetik örnek veriyi yükler (bir kez)
python run.py
```

Tarayıcıda **http://127.0.0.1:5000** adresini açın. Backend site sayfalarını da sunar; tek terminal yeterlidir. Ana sayfada "● Backend bağlı · sürüm 1.0.0" yazısı görünmelidir.

> Frontend'i ayrı bir sunucudan açmak isterseniz ikinci terminalde `cd frontend` → `python -m http.server 8000` → **http://127.0.0.1:8000**. `js/config.js` backend adresini kendisi bulur. Dosyayı çift tıklayarak (`file://`) açmak çalışmaz.

### Yapılandırma (`backend/.env`)

| Değişken | Gerekli mi? | Açıklama |
|---|---|---|
| `SECRET_KEY` | Canlıda evet | Uzun rastgele bir değer |
| `LLM_API_KEY` | **Hayır** | Yapay zekâ anahtarı. Boşsa kişisel öneriler kural tabanlı üretilir; site yine tam çalışır |
| `LLM_API_URL`, `LLM_MODEL` | Hayır | Varsayılan Anthropic. OpenAI uyumlu bir servis de kullanılabilir |
| `PROXY_ARKASINDA` | Canlıda `1` | Vekil sunucu arkasında gerçek IP (hız sınırı için). Yerelde `0` |
| `ORNEK_VERI` | Hayır | `1` ise boş veritabanına açılışta demo verisi yüklenir |

Tam liste: [docs/yayinlama.md](docs/yayinlama.md#ortam-değişkenleri-tam-liste). **Gerçek anahtarları depoya koymayın;** `.env` dosyası `.gitignore`'dadır.

### Demo hesapları

| Rol | E-posta | Parola |
|---|---|---|
| Yönetici | `yonetici@ornek.test` | `Yonetici123` |
| Kullanıcı | `kullanici@ornek.test` | `Kullanici123` |

Kullanıcı demo hesabında hazır analizler, quiz denemeleri ve 14 günlük skor geçmişi vardır; rapor sayfası ilk açılışta dolu görünür.

### Komutlar

```bash
pytest                                  # 267 otomatik test (backend klasöründe)
pip install -r requirements-dev.txt
pytest --cov=app --cov-report=term-missing   # kapsam raporu
flask --app run db-durum                # uygulanan migration'lar, tablo satır sayıları
flask --app run yonetici-yap e@ornek.test   # bir kullanıcıyı yönetici yapar
```

Veritabanı ilk çalıştırmada `backend/instance/parola_guvenlik.db` olarak oluşur. İçini görmek için [DB Browser for SQLite](https://sqlitebrowser.org/).

## Mimari

```
Tarayıcı (frontend/)  ──HTTP+JSON──▶  API katmanı (app/api)  ──▶  İş katmanı (app/servisler)  ──▶  Veri katmanı (app/veri)  ──▶  SQLite
   sizinti.js: SHA-1                    yetki.py: 401/403          sizinti_kontrol ──önek──▶ HIBP          migrations/ + repolar/
                                                                   oneri_servisi ──anonim profil──▶ LLM
```

- **Frontend ve backend ayrı:** frontend veritabanını hiç görmez, yalnızca `js/api.js` üzerinden API'yi çağırır.
- **Backend'de üç katman:** API (istek/yanıt), iş kuralları (HTTP bilmez, tek başına test edilir), veri (saf SQL, iş kuralı yok).
- **Bağımlılık tek yönlü:** Frontend → API → İş → Veri.

Ayrıntılı şema, modüller arası veri akışı ve tüm uç noktalar: [docs/mimari.md](docs/mimari.md) · [docs/api.md](docs/api.md) · [docs/er_diyagrami.md](docs/er_diyagrami.md)

## Gizlilik ve güvenlik ilkeleri

- Analiz edilen parolalar **hiçbir zaman saklanmaz**; veritabanına yalnızca ölçümler yazılır.
- Sızıntı kontrolünde dışarıya yalnızca **SHA-1 özetinin ilk 5 karakteri** gider (k-anonimlik). Sızıntı sayfasında özet tarayıcıda alınır; parola bilgisayardan hiç çıkmaz.
- Yapay zekâya **ad, e-posta, parola gönderilmez**; yalnızca yuvarlanmış istatistikler. Gönderilen her istem kayıtlıdır ve kullanıcı tarafından görülebilir.
- Site parolaları scrypt + tuz ile, oturum token'ları SHA-256 özetiyle saklanır; tüm SQL parametrelidir; yetki kontrolü backend'dedir.

Ayrıntılar: [docs/guvenlik_notu.md](docs/guvenlik_notu.md)

## Klasör yapısı

```
parola-guvenlik/
├── backend/
│   ├── app/
│   │   ├── __init__.py            Uygulama fabrikası, frontend'i sunma, güvenlik başlıkları, CLI
│   │   ├── config.py              Ayarlar (.env'den), sürüm
│   │   ├── api/                   analiz, kimlik, rehber_quiz, sizinti, kisisel, skor_rapor _routes.py + yetki.py
│   │   ├── servisler/             kimlik, parola_analiz, quiz, soru_bankasi, sizinti_kontrol,
│   │   │                          oneri (yapay zekâ), skor, rapor _servisi.py
│   │   └── veri/                  migrations/ (001–009), repolar/ (CRUD), migrator.py, ornek_veri.py
│   ├── tests/                     12 test dosyası (267 test)
│   ├── .env.example · requirements.txt · requirements-dev.txt · run.py
├── frontend/
│   ├── index, giris, kayit, panel, yonetici, analiz, sizinti, rehber, quiz, oneri, rapor .html
│   ├── css/stil.css
│   └── js/  config, api, oturum, app, analiz, sizinti, quiz, oneri, rapor, grafik .js
├── docs/                          Mimari, API, modül belgeleri, test raporu, hata listesi,
│   └── sunum/                     final teknik rapor, sözlü sınav hazırlığı, savunma sunumu
├── Haftalik-Raporlar/             Haftalık ilerleme raporları ve yapay zekâ kullanım günlükleri
├── render.yaml · CHANGELOG.md · README.md
```

## Belgeler

| Konu | Belge |
|---|---|
| Mimari, veri akışı | [mimari.md](docs/mimari.md) · [er_diyagrami.md](docs/er_diyagrami.md) · [veritabani.md](docs/veritabani.md) |
| API | [api.md](docs/api.md) |
| Modüller | [parola_gucu_analizi.md](docs/parola_gucu_analizi.md) · [rehber_quiz.md](docs/rehber_quiz.md) · [sizinti_kontrolu.md](docs/sizinti_kontrolu.md) · [kisisel_oneri.md](docs/kisisel_oneri.md) · [guvenlik_skoru.md](docs/guvenlik_skoru.md) · [farkindalik_raporu.md](docs/farkindalik_raporu.md) |
| Güvenlik | [guvenlik_notu.md](docs/guvenlik_notu.md) |
| Test | [test_raporu.md](docs/test_raporu.md) · [hata_listesi.md](docs/hata_listesi.md) |
| Yayın | [yayinlama.md](docs/yayinlama.md) |
| Final | [final_teknik_rapor.md](docs/final_teknik_rapor.md) · [demo_senaryosu.md](docs/demo_senaryosu.md) · [sozlu_sinav_hazirligi.md](docs/sozlu_sinav_hazirligi.md) · [sunum/savunma_sunumu.pptx](docs/sunum/savunma_sunumu.pptx) |
| Süreç | [ai_kullanim_gunlugu.md](docs/ai_kullanim_gunlugu.md) · [ilerleme_raporu.md](docs/ilerleme_raporu.md) (vize) · [CHANGELOG.md](CHANGELOG.md) |

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| "Backend'e ulaşılamadı" | `backend` klasöründe `python run.py` çalışıyor mu? Adres `http://127.0.0.1:5000` mi? |
| Sızıntı kontrolü "servise ulaşılamıyor" | İnternet bağlantısı yok veya kurum ağı `api.pwnedpasswords.com`'u engelliyor. Analiz yine çalışır. |
| Sızıntı sayfası "güvenli özet hesaplamayı desteklemiyor" | Sayfayı `https://` veya `127.0.0.1` / `localhost` adresinden açın (Web Crypto API güvenli bağlam ister). |
| Öneriler hep "📋 Kural tabanlı" | `LLM_API_KEY` boş veya geçersiz. Yönetici → Yapay zekâ günlüğü sekmesinde hata nedeni görünür. |
| `ModuleNotFoundError: flask` | Sanal ortam etkin değil: `venv\Scripts\activate` |
| Demo hesapları yok | `flask --app run ornek-veri` (veritabanı boşken çalışır) |

## Haftalık ilerleme

| Hafta | Konu | Sürüm | Durum |
|---|---|---|---|
| 3 | Kurulum, mimari ve veri modeli | 0.3.0 | ✅ |
| 4 | Veritabanı tasarımı ve veri erişim katmanı | 0.4.0 | ✅ |
| 5 | Kullanıcı yönetimi ve kimlik doğrulama | 0.5.0 | ✅ |
| 6 | Çekirdek Modül A: Parola Gücü Analizi | 0.6.0 | ✅ |
| 7 | Çekirdek Modül B: Farkındalık Rehberi ve Quiz + Entegrasyon | (0.8.0) | ✅ |
| 8 | **Vize:** Ara sürüm, entegrasyon, canlı yayın | 0.8.0 | ✅ |
| 9 | Harici API: Sızıntı Kontrolü (HIBP, k-anonimlik) | 0.9.0 | ✅ |
| 10 | Yapay zekâ bileşeni: Kişisel Güvenlik Önerisi | 0.10.0 | ✅ |
| 11 | İleri modül: Kişisel Güvenlik Skoru | 0.11.0 | ✅ |
| 12 | Raporlama/Bildirim: Farkındalık Raporu | 0.12.0 | ✅ |
| 13 | Test ve hata ayıklama | 0.13.0 | ✅ |
| 14 | Dokümantasyon, arayüz iyileştirme, dağıtım hazırlığı | 0.14.0 | ✅ |
| 15 | **Final:** Entegrasyon ve savunma hazırlığı | **1.0.0** | ✅ |
