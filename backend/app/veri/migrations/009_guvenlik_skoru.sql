-- =====================================================================
-- Migration 009: Kişisel Güvenlik Skoru (Hafta 11)
--
--   kullanici ──1─N── skor_gecmisi   (günde en fazla bir kayıt: trend grafiği için)
--
-- Skor her istendiğinde güncel verilerden yeniden HESAPLANIR (tek doğru kaynak: analizler,
-- quiz sonuçları ve alışkanlıklar). Bu tablo yalnızca zaman içindeki değişimi göstermek
-- için günlük bir "fotoğraf" tutar. Bileşenler ayrı sütunlardadır (JSON değil): SQL ile
-- toplanabilir, kısıtlanabilir ve sorgulanabilir.
-- Bileşen NULL ise o gün o bileşen için veri yoktu.
-- =====================================================================

CREATE TABLE skor_gecmisi (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id  INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    gun           TEXT    NOT NULL CHECK (gun GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    toplam        INTEGER NOT NULL CHECK (toplam BETWEEN 0 AND 100),
    parola        INTEGER CHECK (parola      BETWEEN 0 AND 100),
    sizinti       INTEGER CHECK (sizinti     BETWEEN 0 AND 100),
    farkindalik   INTEGER CHECK (farkindalik BETWEEN 0 AND 100),
    aliskanlik    INTEGER CHECK (aliskanlik  BETWEEN 0 AND 100),
    UNIQUE (kullanici_id, gun)                -- aynı gün ikinci kez hesaplanırsa güncellenir (UPSERT)
);
