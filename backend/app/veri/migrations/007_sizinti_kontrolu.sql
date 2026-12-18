-- =====================================================================
-- Migration 007: Sızıntı kontrolü (Hafta 9)
--
-- analiz_kaydi.sizinti_sayisi Hafta 3'ten beri vardı ama varsayılanı 0'dı:
-- "0" hem "kontrol edildi, temiz" hem de "hiç kontrol edilmedi" anlamına gelebiliyordu.
-- Bu belirsizliği gidermek için kontrolün durumu ayrı bir sütunda tutulur.
--
--   yapilmadi : sızıntı kontrolü istenmedi
--   temiz     : kontrol edildi, sızıntıda görülmedi
--   sizmis    : kontrol edildi, sızıntıda görüldü (sizinti_sayisi > 0)
--   hata      : kontrol istendi ama servis yanıt vermedi
-- =====================================================================

ALTER TABLE analiz_kaydi ADD COLUMN sizinti_durumu TEXT NOT NULL DEFAULT 'yapilmadi'
    CHECK (sizinti_durumu IN ('yapilmadi', 'temiz', 'sizmis', 'hata'));

-- Mevcut kayıtlar: sızıntı sayısı yazılmış olanlar "sızmış" kabul edilir.
UPDATE analiz_kaydi SET sizinti_durumu = 'sizmis' WHERE sizinti_sayisi > 0;

-- Kişisel skor ve rapor "kullanıcının sızmış parolası var mı?" sorusunu sık sorar.
CREATE INDEX ix_analiz_sizinti ON analiz_kaydi (kullanici_id, sizinti_durumu);
