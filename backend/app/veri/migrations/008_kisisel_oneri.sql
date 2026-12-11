-- =====================================================================
-- Migration 008: Yapay Zekâ Bileşeni — Kişisel Güvenlik Önerisi (Hafta 10)
--
--   kullanici ──1─1── aliskanlik             (kullanıcının beyan ettiği güvenlik alışkanlıkları)
--   kullanici ──1─N── kisisel_oneri ──1─N── kisisel_oneri_madde ──N─1── oneri (katalog)
--   kullanici ──1─N── ai_gunluk              (her yapay zekâ çağrısının kaydı: şeffaflık)
--
-- Gizlilik: Yapay zekâya ad, e-posta veya parola GÖNDERİLMEZ. ai_gunluk.istem sütunu,
-- gönderilen istemin birebir kopyasıdır; bu yüzden içinde kişisel veri olmadığı denetlenebilir.
-- =====================================================================

-- ---------------------------------------------------------------------
-- ALIŞKANLIK (Kullanıcı 1 — 1 Alışkanlık): birincil anahtar aynı zamanda yabancı anahtar
-- ---------------------------------------------------------------------
CREATE TABLE aliskanlik (
    kullanici_id          INTEGER PRIMARY KEY REFERENCES kullanici(id) ON DELETE CASCADE,
    iki_faktor            TEXT    NOT NULL CHECK (iki_faktor IN ('hepsi', 'bazilari', 'hicbiri')),
    parola_yoneticisi     INTEGER NOT NULL CHECK (parola_yoneticisi IN (0, 1)),
    tekrar_kullanim       TEXT    NOT NULL CHECK (tekrar_kullanim IN ('hic', 'bazen', 'sik')),
    sizintida_degistirir  INTEGER NOT NULL CHECK (sizintida_degistirir IN (0, 1)),
    parola_paylasir       INTEGER NOT NULL CHECK (parola_paylasir IN (0, 1)),
    guncelleme_tarihi     TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------------
-- KİŞİSEL ÖNERİ (bir üretim = bir kayıt)
-- ---------------------------------------------------------------------
CREATE TABLE kisisel_oneri (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id      INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    kaynak            TEXT    NOT NULL CHECK (kaynak IN ('yapay_zeka', 'kural')),
    model             TEXT,                                   -- kaynak = 'kural' ise NULL
    ozet              TEXT    NOT NULL CHECK (length(ozet) BETWEEN 1 AND 600),
    olusturma_tarihi  TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK ((kaynak = 'yapay_zeka') = (model IS NOT NULL))     -- yapay zekâ kaydında model adı zorunlu
);

CREATE INDEX ix_kisisel_oneri_kullanici ON kisisel_oneri (kullanici_id, olusturma_tarihi DESC);

-- Önerinin maddeleri: her madde katalogdaki bir öneriye bağlanır (yapay zekâ katalog DIŞI öneri uyduramaz)
CREATE TABLE kisisel_oneri_madde (
    oneri_id     INTEGER NOT NULL REFERENCES kisisel_oneri(id) ON DELETE CASCADE,
    katalog_id   INTEGER NOT NULL REFERENCES oneri(id)         ON DELETE RESTRICT,
    oncelik      INTEGER NOT NULL CHECK (oncelik BETWEEN 1 AND 5),
    aciklama     TEXT    NOT NULL CHECK (length(aciklama) BETWEEN 1 AND 600),
    rehber_slug  TEXT,                                        -- ilgili rehber konusu (dinamik olabilir)
    PRIMARY KEY (oneri_id, katalog_id),
    UNIQUE (oneri_id, oncelik)
);

-- ---------------------------------------------------------------------
-- YAPAY ZEKÂ GÜNLÜĞÜ
-- ---------------------------------------------------------------------
CREATE TABLE ai_gunluk (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id  INTEGER REFERENCES kullanici(id) ON DELETE CASCADE,
    amac          TEXT    NOT NULL,                           -- ör. 'kisisel_oneri'
    model         TEXT    NOT NULL,
    istem         TEXT    NOT NULL,                           -- gönderilen istemin kendisi
    yanit         TEXT,                                       -- ham yanıt (en fazla 4000 karakter)
    durum         TEXT    NOT NULL CHECK (durum IN ('basarili', 'gecersiz_cikti', 'hata', 'atlandi')),
    hata          TEXT,
    sure_ms       INTEGER NOT NULL DEFAULT 0 CHECK (sure_ms >= 0),
    tarih         TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX ix_ai_gunluk_kullanici_tarih ON ai_gunluk (kullanici_id, tarih);

-- ---------------------------------------------------------------------
-- Alışkanlıklara özgü yeni katalog önerileri
-- ---------------------------------------------------------------------
INSERT INTO oneri (kod, baslik, aciklama, kategori, rehber_konu_id) VALUES
('PAROLA_PAYLASMA', 'Parolalarınızı kimseyle paylaşmayın',
 'Paylaşılan parola artık yalnızca sizin kontrolünüzde değildir. Ortak erişim gerekiyorsa parola yöneticisinin paylaşım özelliğini kullanın.',
 'genel', (SELECT id FROM rehber_konu WHERE slug = 'parola-yoneticisi')),
('SIZINTI_KONTROL_ET', 'Parolalarınızı sızıntı listelerinde kontrol edin',
 'Önemli hesaplarınızın parolalarını Sızıntı Kontrolü sayfasında düzenli olarak kontrol edin; sızmış bir parolayı hemen değiştirin.',
 'sizinti', (SELECT id FROM rehber_konu WHERE slug = 'veri-sizintilari')),
('FARKINDALIK_TEKRAR', 'Zorlandığınız konuyu tekrar okuyun',
 'Quizde en çok yanlış yaptığınız rehber konusunu yeniden okuyup quizi tekrar çözün.',
 'genel', (SELECT id FROM rehber_konu WHERE sira = 1));  -- varsayılan; kişisel öneride zorlanılan konuyla değiştirilir
