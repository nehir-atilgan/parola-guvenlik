-- =====================================================================
-- Örnek sorgular — şema ve örnek veriyle çalışan temel sorgular
-- Çalıştırmak için (backend klasöründe):
--   sqlite3 instance/parola_guvenlik.db < ../docs/ornek_sorgular.sql
-- veya DB Browser for SQLite ile dosyayı açıp "Execute SQL" sekmesine yapıştırın.
-- =====================================================================
.headers on
.mode column

-- 1) CRUD — READ: tüm kullanıcılar
SELECT id, ad_soyad, eposta FROM kullanici;

-- 2) 1-N ilişki + JOIN: her kullanıcının analiz sayısı ve ortalama skoru
SELECT k.ad_soyad,
       COUNT(a.id)              AS analiz_sayisi,
       ROUND(AVG(a.guc_skoru))  AS ortalama_skor
FROM kullanici AS k
LEFT JOIN analiz_kaydi AS a ON a.kullanici_id = k.id
GROUP BY k.id
ORDER BY ortalama_skor DESC;

-- 3) Sızıntıda görülmüş parolaya sahip kullanıcılar
SELECT k.ad_soyad, a.guc_seviyesi, a.sizinti_sayisi
FROM analiz_kaydi AS a
JOIN kullanici AS k ON k.id = a.kullanici_id
WHERE a.sizinti_sayisi > 0
ORDER BY a.sizinti_sayisi DESC;

-- 4) N-N ilişki: 1 numaralı analize verilen öneriler (ara tablo üzerinden iki JOIN)
SELECT ao.oncelik, o.kod, o.baslik
FROM analiz_oneri AS ao
JOIN oneri AS o ON o.id = ao.oneri_id
WHERE ao.analiz_id = 1
ORDER BY ao.oncelik;

-- 5) En sık verilen öneriler
SELECT o.baslik, COUNT(*) AS kac_kez
FROM analiz_oneri AS ao
JOIN oneri AS o ON o.id = ao.oneri_id
GROUP BY o.id
ORDER BY kac_kez DESC;

-- 6) Güç seviyesi dağılımı
SELECT guc_seviyesi, COUNT(*) AS adet
FROM analiz_kaydi
GROUP BY guc_seviyesi;

-- 7) Kullanıcıların en iyi quiz puanı
SELECT k.ad_soyad, MAX(q.puan) AS en_iyi_puan
FROM kullanici AS k
JOIN quiz_sonucu AS q ON q.kullanici_id = k.id
GROUP BY k.id
ORDER BY en_iyi_puan DESC;

-- 8) İndeks kullanımı: sorgu planı "USING INDEX ix_analiz_kullanici_tarih" göstermeli
EXPLAIN QUERY PLAN
SELECT * FROM analiz_kaydi WHERE kullanici_id = 1 ORDER BY analiz_tarihi DESC;

-- =====================================================================
-- Hafta 9–12 sorguları
-- =====================================================================

-- 9) Sızıntı durumu dağılımı (Hafta 9): kontrol edilmemiş ile temiz ayrı görünür
SELECT sizinti_durumu, COUNT(*) AS analiz_sayisi, SUM(sizinti_sayisi) AS toplam_gorulme
FROM analiz_kaydi
GROUP BY sizinti_durumu;

-- 10) 1-1 ilişki (Hafta 10): alışkanlık formunu doldurmuş kullanıcılar ve 2FA durumu
SELECT k.ad_soyad, a.iki_faktor, a.tekrar_kullanim,
       CASE a.parola_yoneticisi WHEN 1 THEN 'evet' ELSE 'hayır' END AS parola_yoneticisi
FROM kullanici AS k
JOIN aliskanlik AS a ON a.kullanici_id = k.id;

-- 11) N-N + JOIN (Hafta 10): bir kullanıcının son kişisel önerisinin maddeleri
SELECT ko.kaynak, ko.model, m.oncelik, o.baslik
FROM kisisel_oneri AS ko
JOIN kisisel_oneri_madde AS m ON m.oneri_id = ko.id
JOIN oneri AS o ON o.id = m.katalog_id
WHERE ko.id = (SELECT MAX(id) FROM kisisel_oneri)
ORDER BY m.oncelik;

-- 12) Yapay zekâ günlüğü özeti: durum başına çağrı sayısı ve ortalama süre
SELECT durum, COUNT(*) AS cagri, CAST(ROUND(AVG(sure_ms)) AS INTEGER) AS ort_ms
FROM ai_gunluk GROUP BY durum;

-- 13) Toplulaştırma (Hafta 12): karakter türü kullanım oranları (0/1 sütunun ortalaması = oran)
SELECT CAST(ROUND(100.0 * AVG(buyuk_harf)) AS INTEGER)    AS buyuk_harf_yuzde,
       CAST(ROUND(100.0 * AVG(rakam)) AS INTEGER)         AS rakam_yuzde,
       CAST(ROUND(100.0 * AVG(ozel_karakter)) AS INTEGER) AS ozel_karakter_yuzde,
       SUM(uzunluk < 12)                                  AS kisa_parola_sayisi
FROM analiz_kaydi;

-- 14) Aylık trend (Hafta 12): GROUP BY ay
SELECT strftime('%Y-%m', analiz_tarihi) AS ay, COUNT(*) AS analiz, CAST(ROUND(AVG(guc_skoru)) AS INTEGER) AS ort_skor
FROM analiz_kaydi GROUP BY ay ORDER BY ay;

-- 15) 4 tablo JOIN + GROUP BY (Hafta 12): konu bazında quiz başarısı (tüm kullanıcılar)
SELECT k.baslik, COUNT(*) AS soru, SUM(ds.dogru_mu) AS dogru,
       CAST(ROUND(100.0 * SUM(ds.dogru_mu) / COUNT(*)) AS INTEGER) AS basari_yuzde
FROM quiz_deneme AS d
JOIN quiz_deneme_soru AS ds ON ds.deneme_id = d.id
JOIN quiz_soru        AS s  ON s.id = ds.soru_id
JOIN rehber_konu      AS k  ON k.id = s.konu_id
WHERE d.sonuc_id IS NOT NULL
GROUP BY k.id ORDER BY basari_yuzde;

-- 16) Skor trendi (Hafta 11): demo kullanıcının son 14 günü
SELECT gun, toplam, parola, sizinti, farkindalik, aliskanlik
FROM skor_gecmisi
WHERE kullanici_id = (SELECT id FROM kullanici WHERE eposta = 'kullanici@ornek.test')
ORDER BY gun;
