# Kişisel Güvenlik Skoru Modülü (Hafta 11)

Kullanıcının genel güvenlik durumunu **0–100 arası tek bir sayıyla** özetler ve zaman içindeki değişimini gösterir.

| | |
|---|---|
| Servis | `backend/app/servisler/skor_servisi.py` |
| Uç noktalar | `GET /api/skor`, `GET /api/skor/gecmis` (`skor_rapor_routes.py`) |
| Görselleştirme | `frontend/rapor.html` (gösterge, bileşen çubukları, trend grafiği) · panelde skor kartı |
| Şema | `migrations/009_guvenlik_skoru.sql` (`skor_gecmisi`) |
| Testler | `tests/test_skor_rapor.py` |

## 1. Skor bileşenleri

| Bileşen | Ağırlık | Hesap | Veri kaynağı |
|---|---|---|---|
| **Parola gücü** | %35 | Kaydedilen son 5 analizin ortalama güç skoru | `analiz_kaydi.guc_skoru` |
| **Alışkanlıklar** | %25 | 2FA (hepsi 30 · bazıları 15 · hiçbiri 0) + parola yöneticisi 25 + tekrar kullanım (hiç 25 · bazen 10 · sık 0) + sızıntıda değiştirme 10 + paylaşmama 10 | `aliskanlik` |
| **Sızıntı durumu** | %20 | Sızıntı kontrolü yapılmış son 5 analizden temiz olanların yüzdesi | `analiz_kaydi.sizinti_durumu` |
| **Farkındalık** | %20 | Son 3 quiz puanının ortalaması | `quiz_sonucu.puan` |

**Ağırlıklandırma gerekçesi:** Saldırıların büyük kısmı zayıf veya tahmin edilebilir parolayla başlar; bu yüzden parola gücü en büyük paydır. Alışkanlıklar ikinci sıradadır: tek bir güçlü parola, aynı parolayı her yerde kullanan birini korumaz. Sızıntı ve farkındalık eşit ağırlıktadır.

```
toplam = Σ (ağırlık × bileşen puanı) / Σ (verisi olan bileşenlerin ağırlığı)
```

**Örnek:** Parola 80, sızıntı 100, farkındalık 60, alışkanlık 40 → (35·80 + 20·100 + 20·60 + 25·40) / 100 = **70** → "gelişmeli".

## 2. İş kuralları

| Kod | Kural | Neden |
|---|---|---|
| K1 | Verisi olmayan bileşen hesaba katılmaz; ağırlıklar kalanlara oranlanır. Kullanıcıya eksik bileşen ve nasıl tamamlanacağı (sayfa bağlantısıyla) gösterilir. | Quiz çözmemiş birine 0 vermek skoru haksız yere düşürür. |
| K2 | En az **2** bileşen gerekir; yoksa skor `null`, `eksik_veri: true`. | Tek bir veriden "genel güvenlik" sonucu çıkarılamaz. |
| K3 | Son kontrol edilen analizlerde **sızmış parola** varsa toplam en fazla **49** ("riskli"). | Sızmış parola, diğer her şey mükemmel olsa bile acil risk. |
| K4 | **2FA hiçbir hesapta yoksa** toplam en fazla **74** ("iyi" olamaz). | Parola ne kadar iyi olursa olsun tek katmanlı koruma. |

Kural uygulandığında yanıttaki `kurallar` listesine yazılır ve arayüzde "Kural: …" olarak gösterilir.

**Seviyeler:** 0–49 **riskli** · 50–74 **gelişmeli** · 75–100 **iyi**

## 3. Veri modeli ve trend

Skor her istendiğinde güncel verilerden **yeniden hesaplanır** (tek doğru kaynak: analizler, quizler, alışkanlıklar). `skor_gecmisi` yalnızca günlük bir "fotoğraf" tutar:

- `UNIQUE (kullanici_id, gun)` + `INSERT … ON CONFLICT DO UPDATE` (UPSERT): aynı gün tekrar hesaplanırsa satır güncellenir, ikinci satır oluşmaz.
- Bileşenler JSON metni olarak değil **ayrı sütunlarda** tutulur; `CHECK (… BETWEEN 0 AND 100)` ile kısıtlanır ve SQL ile sorgulanabilir. `NULL` = o gün o bileşenin verisi yoktu.
- `gun` sütunu `GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'` ile biçim denetimlidir.
- Tarihler UTC'dir (SQLite `date('now')`).

## 4. Görselleştirme

`rapor.html` → **gösterge** (yarım daire, SVG; renk seviyeye göre), **bileşen çubukları** (her biri puanı, etkin ağırlığı ve açıklamasıyla; eksikse "tamamla" bağlantısı), **trend grafiği** (son 30 gün, arka planda seviye bantları). Grafikler harici kütüphane kullanmadan `js/grafik.js` ile çizilir.

## 5. Modüllerle tutarlılık

- Analiz silinince skor da değişir (veri tek kaynaktan okunur). Final entegrasyon testi: sızmış parolalı analiz silinip güçlü yeni parola kontrol edilince K3 kalkar ve skor yükselir.
- Sızıntı durumu Hafta 9'daki `sizinti_durumu` sütunundan gelir: "kontrol edilmedi" (`yapilmadi`) ile "temiz" ayırt edilebildiği için kontrol edilmemiş analizler sızıntı bileşenine sayılmaz.
- Kişi başka kullanıcının skorunu göremez (tüm sorgular `kullanici_id` ile sınırlı; test edilir).
