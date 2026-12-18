# Final Demo Senaryosu (v1.0.0, yaklaşık 8 dakika)

Amaç: **Tüm sistemin uçtan uca, çalışır hâlde** savunulması. Akış, final entegrasyon testinin (`tests/test_final_entegrasyon.py`) ekrandaki karşılığıdır: her adım bir önceki adımın ürettiği veriyi kullanır.

> **Hazırlık (sunumdan 5 dk önce):** Canlı linki bir kez açın (ücretsiz sunucu uykudaysa uyanır). `LLM_API_KEY` tanımlıysa Öneriler sayfasında bir kez öneri üretip yapay zekânın yanıt verdiğini kontrol edin. İnternet yoksa yerelde `python run.py` ile çalıştırın; sızıntı kontrolü "ulaşılamıyor" uyarısı verir ama analiz yine çalışır (bu da gösterilebilecek bir özelliktir).

| # | Ekranda | Söylenecek | Arkada çalışan |
|---|---|---|---|
| 1 | **Ana sayfa** | "Altı modül, hepsi hazır. Sürüm 1.0.0. Frontend ve backend ayrı; canlıda Flask ikisini tek adresten sunuyor." | `GET /api/saglik`, `/api/moduller` |
| 2 | **Kayıt ol** → `deneme@ornek.test` → **Giriş** | "Parola scrypt + tuzla saklanıyor; token'ın yalnızca SHA-256 özeti veritabanında." | `kullanici`, `oturum` |
| 3 | **Sızıntı Kontrolü** → `Parola123` | "Özet tarayıcıda alındı; sunucuya giden tek bilgi bu 5 karakter: **A719C**. 251 bin kez sızmış." | Web Crypto SHA-1 → `GET /api/sizinti/A719C` → HIBP (k-anonimlik) |
| 4 | **Analiz** → `Parola123`, "sızıntı kontrolü" ve "kaydet" işaretli | "Sızmış parola, ne kadar karmaşık olursa olsun en fazla 10 puan alır; ilk öneri 'hemen değiştirin' ve rehbere bağlı." | `POST /api/analiz` → `sizinti_kuralini_uygula` → `analiz_kaydi.sizinti_durumu = 'sizmis'` |
| 5 | **Quiz** → çöz ve gönder (birkaç yanlış yapın) | "Puanı sunucu hesaplıyor; yanlış yapılan konular rehbere bağlanıyor." | `quiz_deneme`, `quiz_sonucu` |
| 6 | **Öneriler** → alışkanlık formu (2FA: bazıları, tekrar: bazen, yönetici: hayır) → **Kaydet** → **Kişisel öneri üret** | "Hangi önerilerin verileceğine kurallar karar veriyor; yapay zekâ yalnızca bunları benim verime göre açıklıyor. Rozet kaynağı gösteriyor. Yapay zekâya adım, e-postam, parolam gitmedi — işte gönderilen istemin kendisi." (Şeffaflık kutusunu açın) | `aday_oneriler` → `istem_olustur` → LLM → `ciktiyi_dogrula` → `kisisel_oneri`, `ai_gunluk` |
| 7 | **Raporum** | "Dört bileşenli güvenlik skoru. Sızmış parolam olduğu için kural devreye girdi, en fazla 49. Bildirimler en üstte. Metrikler SQL toplulaştırmasıyla hesaplanıyor." | `GET /api/rapor` → `skor_servisi`, `rapor_servisi` |
| 8 | **CSV (Excel)** düğmesi → dosyayı açın | "Rapor Excel'de Türkçe karakterlerle açılıyor; JSON ve PDF de var." | `/api/rapor/disari-aktar?bicim=csv` |
| 9 | **Analiz** → geçmişte sızmış analizi **Sil** → yeni güçlü parola (`Gece7-Masa!Limon-Tren`) analiz et → **Raporum** | "Parolamı değiştirdim: sızıntı kuralı kalktı, skor yükseldi. Skor her seferinde güncel veriden hesaplanıyor; geçmiş günde bir kayıt tutuyor." | `DELETE /api/analizler/<id>`, `skor_gecmisi` (UPSERT) |
| 10 | Çıkış → `yonetici@ornek.test` → **Yönetici → Yapay zekâ günlüğü** | "Rol tabanlı erişim; yönetici tüm yapay zekâ çağrılarını, istemlerini ve sonuçlarını görebiliyor." | `@rol_gerekli("yonetici")`, `ai_gunluk` |
| 11 | (İsteğe bağlı) Terminal: `pytest` | "267 otomatik test, %97 kapsam; dış servisler testlerde taklit ediliyor, internete çıkılmıyor." | `tests/` |

## Olası jüri soruları → kısa cevaplar

Ayrıntılı hazırlık: [sozlu_sinav_hazirligi.md](sozlu_sinav_hazirligi.md)

- **"Yapay zekâ olmasa ne olurdu?"** Öneriler yine üretilir (kural tabanlı yedek). Yapay zekâ "olursa daha iyi" katmanı.
- **"Parolam sunucuya gidiyor mu?"** Analizde evet ama bellekte işlenip atılıyor, hiçbir yere yazılmıyor; sızıntı sayfasında hiç gitmiyor. HIBP'ye her iki durumda da yalnızca 5 karakter gidiyor.
- **"Skor ağırlıklarını neye göre seçtin?"** Bkz. [guvenlik_skoru.md](guvenlik_skoru.md) — parola gücü en büyük pay çünkü saldırıların çoğu zayıf parolayla başlıyor.

---

Vize (v0.8.0) demo akışı: kayıt → analiz → rehber → quiz → panel → çıkış → yönetici adımları yukarıdaki 2, 4, 5 ve 10. adımların içinde yer alır.
