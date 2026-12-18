# Test Raporu (Hafta 13) — v1.0.0

**Sonuç:** 267 otomatik testin **tamamı geçiyor** · satır kapsamı **%97** (backend `app/`) · çalışma süresi ≈ 30 sn · testler internete hiç bağlanmaz.

```bash
cd backend
pytest                       # tüm testler
pytest tests/test_sizinti.py # tek dosya
pip install -r requirements-dev.txt
pytest --cov=app --cov-report=term-missing   # kapsam raporu
```

## 1. Test piramidi

```
                 ▲   Uçtan uca (2 senaryo testi + frontend sunumu)     ~10
                ▲▲▲  API / entegrasyon (Flask test istemcisi, gerçek SQLite) ~150
              ▲▲▲▲▲▲ Birim (saf fonksiyonlar: analiz, skor, doğrulama, kurallar) ~105
```

- **Birim testleri** web isteği olmadan iş kurallarını dener: `parola_analiz.analiz_et`, `skor_servisi.skor_hesapla`, `oneri_servisi.ciktiyi_dogrula`, `aday_oneriler`, `HizSiniri`, `OnBellek`.
- **API/entegrasyon testleri** her test için **boş, geçici bir veritabanı** oluşturur (tüm migration'lar uygulanır) ve uç noktaları gerçek HTTP isteği gibi çağırır.
- **Uçtan uca:** `test_entegrasyon.py` (Hafta 8) ve `test_final_entegrasyon.py` (Hafta 15): bir kullanıcının kayıttan çıkışa kadar 9 modülü sırayla kullandığı senaryo.

## 2. Dosyalara göre testler

| Dosya | Test | Kapsam |
|---|---|---|
| `test_veri.py` | 16 | Migration'lar, kısıtlar, CRUD, CASCADE/RESTRICT, örnek veri (KVKK) |
| `test_kimlik.py` | 21 | Kayıt, giriş, hesap kilitleme, token, 401/403, rol değişikliği |
| `test_parola_analiz.py` | 40 | Ölçütler, desen cezaları, iş kuralları, kırılma süresi, sahiplik |
| `test_rehber_quiz.py` | 33 | Rehber, quiz akışı, süre, hile önleme, puanlama |
| `test_soru_bankasi.py` | 20 | Yönetici soru ekleme/kaldırma, bankanın alt sınırları |
| `test_api.py` | 5 | Sağlık, modüller, CORS |
| `test_entegrasyon.py` | 6 | Hafta 8 uçtan uca, tek adresten sunum, dizin dışına çıkma |
| **`test_sizinti.py`** | **26** | **H9:** k-anonimlik, dolgu, önbellek, zaman aşımı/bağlantı/429/5xx, hız sınırı, analiz entegrasyonu |
| **`test_kisisel_oneri.py`** | **31** | **H10:** alışkanlık doğrulama, kurallar, istemde kişisel veri yok, çıktı doğrulama, yedek yöntem, saatlik sınır |
| **`test_skor_rapor.py`** | **28** | **H11-12:** ağırlıklar, eksik bileşen, K2-K4 kuralları, UPSERT, bildirimler, toplulaştırmalar, CSV/JSON |
| **`test_sinir_durumlari.py`** | **39** | **H13:** sınır değerleri, bozuk istekler, regresyon testleri (H-07…H-11, H-15), LLM istek biçimi, API anahtarı sızmıyor, CLI, yetkilendirme |
| **`test_final_entegrasyon.py`** | **2** | **H15:** sürüm 1.0.0 ve tüm modüllerin uçtan uca senaryosu |
| **Toplam** | **267** | |

## 3. Kapsam (coverage)

| Katman | Kapsam | Kapsanmayan satırlar |
|---|---|---|
| API (`app/api/`) | %99–100 | — |
| Servisler (`app/servisler/`) | %94–100 | `kimlik_servisi`, `quiz_servisi`, `soru_bankasi_servisi`'nde nadir hata dalları |
| Veri (`app/veri/`) | %65–100 | Hiçbir uç noktanın kullanmadığı yardımcı CRUD fonksiyonları (`oneri_repo.guncelle/sil`, `aliskanlik_repo.sil`) |
| **Toplam** | **%97,2** (1512 / 1556 satır) | |

### Neden %100 kapsam hedeflenmez?

- Kapsam yalnızca "bu satır en az bir kez çalıştı mı?" sorusunu yanıtlar; **doğru sonucu verdiğini** göstermez. %100 kapsamlı ama hiçbir şeyi doğrulamayan test yazılabilir.
- Son %3'ü kapatmak için kullanılmayan CRUD fonksiyonlarına veya "olamaz" denilen savunma dallarına (ör. migration ortasında disk hatası) yapay testler yazmak gerekir; bakım maliyeti artar, güven artmaz.
- Bu yüzden öncelik **kritik iş kuralları** (skor, sızıntı kuralı, quiz puanı, yetkilendirme), **sınır değerleri** ve **hata senaryoları**dır.

## 4. Sınır ve hata senaryoları (örnekler)

| Senaryo | Beklenen | Test |
|---|---|---|
| 128 karakterlik parola / 129 karakter | 200 / 400 | `test_tam_sinirda_128_karakter_kabul_129_red` |
| Parola yerine sayı, dizi, `null`, boş gövde | 400 + açıklayıcı mesaj | `test_bozuk_analiz_istekleri_400` |
| Emoji, Türkçe İ/ı, yalnızca boşluk | Çökmez, skor 0–100 | `test_sira_disi_karakterlerde_analiz_cokmez` (+ 20.000 rastgele girdiyle elle bulanık test) |
| HIBP zaman aşımı / bağlantı yok / 429 / 500 | 504 / 503 / 503 / 502; analiz yine döner | `test_sizinti.py` |
| `"sizinti_kontrol": "true"` (metin) | Kontrol yapılmaz (tip kontrolü) | `test_sizinti_kontrol_yalnizca_gercek_true_ile` |
| Yapay zekâ boş / bozuk / uydurma kod / HTML / URL döndürür | Madde atılır veya kural yöntemine düşer | `test_kisisel_oneri.py` |
| Yapay zekâ servisi 200 döner ama biçim beklenmedik | Kural yöntemi, `ai_gunluk.durum = hata` | `test_beklenmeyen_servis_yaniti_yedege_duser` |
| Tek bileşenle skor | `null`, "en az 2 bileşen" | `test_tek_bilesenle_skor_yok` |
| Hiç verisi olmayan kullanıcının raporu ve CSV'si | Çökmez | `test_bos_kullanicida_rapor_cokmez` |
| Kullanıcı silinir | Tüm yeni tablolarındaki kayıtları silinir (CASCADE) | `test_kullanici_silinince_yeni_tablolar_da_temizlenir` |
| Başkasının önerisi/skoru/günlüğü | Görülemez | `test_kullanici_baskasinin_onerisini_goremez`, `test_skor_baskasinin_verisini_gormez` |

## 5. Dış servisler testlerde nasıl taklit edilir?

| Servis | Fikstür | Nasıl |
|---|---|---|
| HIBP | `dis_servisleri_kapat` (her testte otomatik) | `_http_getir` "ağ yok" hatası verir; yanlışlıkla internete çıkılamaz |
| HIBP (veri) | `sahte_hibp` | Gerçek biçimde "SONEK:SAYI" yanıtı üretir, gönderilen URL'leri kaydeder |
| Yapay zekâ | `sahte_llm` | `_llm_istek` yerine geçer; gönderilen istemleri kaydeder; hata/boş/bozuk yanıt verdirilebilir |
| Yapay zekâ HTTP biçimi | `monkeypatch(requests.post)` | Anthropic ve OpenAI uyumlu istek gövdeleri ve başlıkları doğrulanır |

## 6. Elle yapılan testler

| Test | Araç | Sonuç |
|---|---|---|
| Tüm sayfaların tarayıcıda açılması, konsol hatası | Chromium (Playwright) | Hata yok |
| Tarayıcıdaki SHA-1 ile Python SHA-1 aynı mı? | `sizinti.html` önek gösterimi | `Parola123` → `A719C` (ikisi de) |
| CSV indirme | Chromium (Playwright) | `farkindalik-raporu-YYYY-AA-GG.csv` indi; UTF-8 BOM ve `;` ayırıcı doğru. *Excel'de açılışı kendi bilgisayarında dene.* |
| Mobil görünüm | 390 px genişlik | H-12 bulundu ve düzeltildi |
| Sahte HIBP ve sahte yapay zekâ ile tam akış | Chromium + test sunucusu | Sızmış parola uyarısı, yapay zekâ rozeti, yönetici günlüğü doğru |
| Klavye ile gezinme, Yazdır → PDF | Tarayıcı | *Sunumdan önce elle denenecek* (Tab ile "İçeriğe geç", odak çerçevesi; yazdırmada menülerin gizlenmesi) |

Bulunan hatalar: [hata_listesi.md](hata_listesi.md)
