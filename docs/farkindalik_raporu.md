# Farkındalık Raporu ve Bildirimler (Hafta 12)

Kişisel güvenlik durumunu, metrikleri ve önerileri **tek sayfada** toplar; dışa aktarılabilir.

| | |
|---|---|
| Servis | `backend/app/servisler/rapor_servisi.py` |
| Uç noktalar | `GET /api/rapor`, `GET /api/rapor/disari-aktar?bicim=csv|json`, `GET /api/bildirimler` |
| Sayfa | `frontend/rapor.html` + `js/rapor.js` + `js/grafik.js`; panelde bildirimler |
| Testler | `tests/test_skor_rapor.py` |

## 1. Raporun bölümleri

| Bölüm | İçerik | Nereden gelir |
|---|---|---|
| Bildirimler | Dikkat edilmesi gereken durumlar (aşağıda) | `rapor_servisi.bildirimler` |
| Durum özeti | Güvenlik skoru, seviye, bileşenler, uygulanan kurallar, 30 günlük trend | Hafta 11 |
| Metrikler | Analiz sayısı, ortalama/en düşük/en yüksek skor, ortalama uzunluk, sızıntı kontrolü, quiz | SQL toplulaştırma |
| Dağılımlar | Seviye dağılımı, karakter türü kullanım oranları, quiz konu başarısı, aylık trend | `GROUP BY` sorguları |
| Öneri listesi | Son kişisel öneri; hiç üretilmediyse kural tabanlı adaylar | Hafta 10 |

## 2. Toplulaştırma sorguları

Tüm hesaplar veritabanında yapılır; tarayıcı yalnızca gösterir.

| Fonksiyon | SQL |
|---|---|
| `analiz_repo.ozet_istatistik` | Tek sorguda `COUNT`, `AVG`, `MIN`, `MAX`, `SUM(uzunluk < 12)`, `AVG(buyuk_harf)` (0/1 sütunun ortalaması = kullanım oranı), `SUM(sizinti_durumu = 'sizmis')` |
| `analiz_repo.seviye_dagilimi` | `GROUP BY guc_seviyesi` |
| `analiz_repo.aylik_trend` | `GROUP BY strftime('%Y-%m', analiz_tarihi)` + iç sorgu ile son 6 ay, eskiden yeniye |
| `quiz_repo.konu_basarisi` | 4 tablo `JOIN` (deneme → deneme_soru → soru → konu) + `GROUP BY konu` |
| `quiz_repo.ozet` | `COUNT`, `AVG`, `MAX` |

> SQLite'ta `ROUND(AVG(x))` ondalıklı sayı döndürür (`39.0`). Raporda tamsayı görünmesi için `CAST(ROUND(AVG(x)) AS INTEGER)` kullanılır (hata listesi H-10).

Örnek sorgular: [ornek_sorgular.sql](ornek_sorgular.sql)

## 3. Bildirim kuralları

| Tür | Koşul |
|---|---|
| ⚠ tehlike | Son kontrol edilen analizlerde sızmış parola var |
| ! uyarı | Skor bir önceki kayıtlı güne göre **5+ puan** düştü |
| ! uyarı | Skor "riskli" seviyede |
| ℹ bilgi | Son analiz **30+ gün** önce yapıldı |
| ℹ bilgi | Quizde %60'ın altında kalınan konu var (en zayıf konu, rehber bağlantısıyla) |
| ℹ bilgi | Eksik skor bileşeni (analiz / sızıntı kontrolü / quiz / alışkanlık) |

Bildirimler uygulama içidir (rapor ve panel sayfaları). E-posta veya zamanlanmış bildirim kapsam dışında bırakıldı: e-posta göndermek SMTP bilgisi (gizli anahtar) ve zamanlayıcı gerektirir; ücretsiz sunucu uyuduğu için zamanlanmış görev güvenilir çalışmaz.

## 4. Dışa aktarma

| Biçim | Nasıl | Not |
|---|---|---|
| **CSV** | `GET /api/rapor/disari-aktar?bicim=csv` | Bölümler hâlinde; ayırıcı `;` ve başta **UTF-8 BOM**: Türkçe Excel dosyayı çift tıklayınca doğru sütunlarla ve doğru karakterlerle (ş, ğ, ı) açar |
| **JSON** | `…?bicim=json` | API yanıtının aynısı; başka bir araca aktarmak için |
| **PDF** | Rapor sayfasında "Yazdır / PDF" → tarayıcının "PDF olarak kaydet" seçeneği | Yazdırma CSS'i menüleri ve düğmeleri gizler, kartları sayfa arasında bölmez |

Dosya indirme de giriş ister: token `Authorization` başlığında gittiği için düz bir `<a href>` kullanılamaz; `api.disariAktar` dosyayı `fetch` ile alıp tarayıcıda indirir. Sunucu `Content-Disposition: attachment; filename="farkindalik-raporu-YYYY-AA-GG.csv"` gönderir.

## 5. Yanlış/eksik veri

- Hiç verisi olmayan kullanıcıda rapor çökmez: tüm sayılar `0`/`–`, skor "yetersiz veri", grafikler yerine yönlendirici mesajlar (test edilir).
- Ortalama hesaplarında `NULL` değerler SQL tarafından dışarıda bırakılır; sayı 0 iken bölme yapılmaz.
- Yanıltıcı görselden kaçınmak için: çubuklar her zaman 0'dan başlar, yüzde çubukları 100'e göre ölçeklenir, sütun grafiğin üstünde gerçek sayı yazar.
