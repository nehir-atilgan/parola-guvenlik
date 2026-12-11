-- =====================================================================
-- Örnek (sentetik) veriyle dolu veritabanının dökümü — v1.0.0
-- Üretim: flask --app run ornek-veri  (tohum = 42, KVKK uyumlu: gerçek kişi verisi yok)
-- Tarihler dökümün alındığı güne göredir. Yeniden yüklemek için:
--   python -c "import sqlite3; c=sqlite3.connect('yeni.db'); c.executescript(open('ornek_veri_dokumu.sql', encoding='utf-8').read())"
-- Not: sifre_hash değerleri scrypt özetidir; parolalar bu dosyadan elde edilemez.
-- =====================================================================
BEGIN TRANSACTION;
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
CREATE TABLE aliskanlik (
    kullanici_id          INTEGER PRIMARY KEY REFERENCES kullanici(id) ON DELETE CASCADE,
    iki_faktor            TEXT    NOT NULL CHECK (iki_faktor IN ('hepsi', 'bazilari', 'hicbiri')),
    parola_yoneticisi     INTEGER NOT NULL CHECK (parola_yoneticisi IN (0, 1)),
    tekrar_kullanim       TEXT    NOT NULL CHECK (tekrar_kullanim IN ('hic', 'bazen', 'sik')),
    sizintida_degistirir  INTEGER NOT NULL CHECK (sizintida_degistirir IN (0, 1)),
    parola_paylasir       INTEGER NOT NULL CHECK (parola_paylasir IN (0, 1)),
    guncelleme_tarihi     TEXT    NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "aliskanlik" VALUES(1,'hicbiri',1,'hic',1,1,'2026-12-10 21:53:32');
INSERT INTO "aliskanlik" VALUES(4,'hepsi',0,'sik',0,0,'2026-12-10 21:53:32');
INSERT INTO "aliskanlik" VALUES(7,'hepsi',0,'hic',1,1,'2026-12-10 21:53:32');
INSERT INTO "aliskanlik" VALUES(8,'hicbiri',0,'hic',0,0,'2026-12-10 21:53:33');
INSERT INTO "aliskanlik" VALUES(9,'hepsi',0,'sik',0,1,'2026-12-10 21:53:33');
CREATE TABLE analiz_kaydi (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id    INTEGER NOT NULL
                    REFERENCES kullanici(id) ON DELETE CASCADE,  -- kullanıcı silinirse analizleri de silinir
    uzunluk         INTEGER NOT NULL CHECK (uzunluk >= 0),
    guc_skoru       INTEGER NOT NULL CHECK (guc_skoru BETWEEN 0 AND 100),
    guc_seviyesi    TEXT    NOT NULL CHECK (guc_seviyesi IN ('zayif', 'orta', 'guclu')),
    buyuk_harf      INTEGER NOT NULL DEFAULT 0 CHECK (buyuk_harf IN (0, 1)),
    kucuk_harf      INTEGER NOT NULL DEFAULT 0 CHECK (kucuk_harf IN (0, 1)),
    rakam           INTEGER NOT NULL DEFAULT 0 CHECK (rakam IN (0, 1)),
    ozel_karakter   INTEGER NOT NULL DEFAULT 0 CHECK (ozel_karakter IN (0, 1)),
    sizinti_sayisi  INTEGER NOT NULL DEFAULT 0 CHECK (sizinti_sayisi >= 0),
    analiz_tarihi   TEXT    NOT NULL DEFAULT (datetime('now'))
, entropi_bit INTEGER NOT NULL DEFAULT 0
    CHECK (entropi_bit >= 0), sizinti_durumu TEXT NOT NULL DEFAULT 'yapilmadi'
    CHECK (sizinti_durumu IN ('yapilmadi', 'temiz', 'sizmis', 'hata')));
INSERT INTO "analiz_kaydi" VALUES(1,1,6,56,'orta',1,1,1,1,52125,'2026-10-15 21:53:32',39,'sizmis');
INSERT INTO "analiz_kaydi" VALUES(2,1,19,92,'guclu',1,0,1,0,0,'2026-09-14 21:53:32',98,'yapilmadi');
INSERT INTO "analiz_kaydi" VALUES(3,1,13,76,'guclu',1,0,1,1,0,'2026-09-13 21:53:32',79,'temiz');
INSERT INTO "analiz_kaydi" VALUES(4,1,13,60,'orta',0,0,1,0,0,'2026-07-22 21:53:32',43,'temiz');
INSERT INTO "analiz_kaydi" VALUES(5,2,7,44,'orta',0,0,1,1,0,'2026-09-11 21:53:32',38,'temiz');
INSERT INTO "analiz_kaydi" VALUES(6,2,11,52,'orta',0,0,0,1,0,'2026-10-09 21:53:32',55,'temiz');
INSERT INTO "analiz_kaydi" VALUES(7,2,10,56,'orta',1,1,0,0,0,'2026-11-26 21:53:32',57,'yapilmadi');
INSERT INTO "analiz_kaydi" VALUES(8,3,17,84,'guclu',1,1,0,0,0,'2026-08-05 21:53:32',97,'temiz');
INSERT INTO "analiz_kaydi" VALUES(9,3,17,84,'guclu',0,0,1,1,0,'2026-07-26 21:53:32',92,'yapilmadi');
INSERT INTO "analiz_kaydi" VALUES(10,3,13,76,'guclu',0,1,1,1,0,'2026-11-05 21:53:32',79,'yapilmadi');
INSERT INTO "analiz_kaydi" VALUES(11,4,9,52,'orta',0,0,1,1,100040,'2026-07-28 21:53:32',49,'sizmis');
INSERT INTO "analiz_kaydi" VALUES(12,5,8,56,'orta',1,1,1,0,0,'2026-10-26 21:53:32',48,'yapilmadi');
INSERT INTO "analiz_kaydi" VALUES(13,5,8,40,'orta',0,1,0,0,0,'2026-07-25 21:53:32',38,'yapilmadi');
INSERT INTO "analiz_kaydi" VALUES(14,5,5,52,'orta',1,1,1,1,0,'2026-10-10 21:53:32',33,'temiz');
INSERT INTO "analiz_kaydi" VALUES(15,6,9,68,'orta',1,1,1,1,0,'2026-08-24 21:53:32',59,'yapilmadi');
INSERT INTO "analiz_kaydi" VALUES(16,7,14,72,'guclu',1,0,1,0,0,'2026-10-08 21:53:32',72,'temiz');
INSERT INTO "analiz_kaydi" VALUES(17,7,12,80,'guclu',1,1,1,1,0,'2026-11-25 21:53:32',79,'temiz');
INSERT INTO "analiz_kaydi" VALUES(18,8,11,60,'orta',1,0,0,1,0,'2026-08-11 21:53:33',65,'temiz');
INSERT INTO "analiz_kaydi" VALUES(19,8,18,100,'guclu',1,1,1,1,0,'2026-11-27 21:53:33',118,'temiz');
INSERT INTO "analiz_kaydi" VALUES(20,8,8,48,'orta',1,0,0,1,0,'2026-11-05 21:53:33',47,'temiz');
INSERT INTO "analiz_kaydi" VALUES(21,8,18,96,'guclu',1,1,0,1,0,'2026-07-23 21:53:33',115,'yapilmadi');
INSERT INTO "analiz_kaydi" VALUES(22,9,18,100,'guclu',1,1,1,1,0,'2026-09-02 21:53:33',118,'temiz');
INSERT INTO "analiz_kaydi" VALUES(23,9,13,60,'orta',0,0,1,0,0,'2026-07-21 21:53:33',43,'yapilmadi');
INSERT INTO "analiz_kaydi" VALUES(24,10,6,48,'orta',1,1,0,1,0,'2026-11-23 21:53:33',38,'yapilmadi');
INSERT INTO "analiz_kaydi" VALUES(25,10,7,44,'orta',0,1,1,0,0,'2026-08-25 21:53:33',36,'yapilmadi');
INSERT INTO "analiz_kaydi" VALUES(26,10,15,76,'guclu',0,1,0,1,0,'2026-09-25 21:53:33',88,'temiz');
CREATE TABLE analiz_oneri (
    analiz_id    INTEGER NOT NULL REFERENCES analiz_kaydi(id) ON DELETE CASCADE,
    oneri_id     INTEGER NOT NULL REFERENCES oneri(id)        ON DELETE RESTRICT, -- kullanımdaki öneri silinemez
    oncelik      INTEGER NOT NULL DEFAULT 1 CHECK (oncelik BETWEEN 1 AND 5),
    kisisel_not  TEXT,                                  -- yapay zekâ ile üretilecek kişisel açıklama
    PRIMARY KEY (analiz_id, oneri_id)                   -- aynı öneri bir analize iki kez eklenemez
);
INSERT INTO "analiz_oneri" VALUES(1,6,1,NULL);
INSERT INTO "analiz_oneri" VALUES(1,1,2,NULL);
INSERT INTO "analiz_oneri" VALUES(1,2,3,NULL);
INSERT INTO "analiz_oneri" VALUES(1,9,4,NULL);
INSERT INTO "analiz_oneri" VALUES(1,8,5,NULL);
INSERT INTO "analiz_oneri" VALUES(2,5,1,NULL);
INSERT INTO "analiz_oneri" VALUES(2,9,2,NULL);
INSERT INTO "analiz_oneri" VALUES(2,8,3,NULL);
INSERT INTO "analiz_oneri" VALUES(3,2,1,NULL);
INSERT INTO "analiz_oneri" VALUES(3,9,2,NULL);
INSERT INTO "analiz_oneri" VALUES(3,8,3,NULL);
INSERT INTO "analiz_oneri" VALUES(4,5,1,NULL);
INSERT INTO "analiz_oneri" VALUES(4,3,2,NULL);
INSERT INTO "analiz_oneri" VALUES(4,2,3,NULL);
INSERT INTO "analiz_oneri" VALUES(4,9,4,NULL);
INSERT INTO "analiz_oneri" VALUES(4,8,5,NULL);
INSERT INTO "analiz_oneri" VALUES(5,1,1,NULL);
INSERT INTO "analiz_oneri" VALUES(5,3,2,NULL);
INSERT INTO "analiz_oneri" VALUES(5,2,3,NULL);
INSERT INTO "analiz_oneri" VALUES(5,9,4,NULL);
INSERT INTO "analiz_oneri" VALUES(5,8,5,NULL);
INSERT INTO "analiz_oneri" VALUES(6,1,1,NULL);
INSERT INTO "analiz_oneri" VALUES(6,3,2,NULL);
INSERT INTO "analiz_oneri" VALUES(6,4,3,NULL);
INSERT INTO "analiz_oneri" VALUES(6,2,4,NULL);
INSERT INTO "analiz_oneri" VALUES(6,9,5,NULL);
INSERT INTO "analiz_oneri" VALUES(7,1,1,NULL);
INSERT INTO "analiz_oneri" VALUES(7,5,2,NULL);
INSERT INTO "analiz_oneri" VALUES(7,4,3,NULL);
INSERT INTO "analiz_oneri" VALUES(7,2,4,NULL);
INSERT INTO "analiz_oneri" VALUES(7,9,5,NULL);
INSERT INTO "analiz_oneri" VALUES(8,5,1,NULL);
INSERT INTO "analiz_oneri" VALUES(8,4,2,NULL);
INSERT INTO "analiz_oneri" VALUES(8,9,3,NULL);
INSERT INTO "analiz_oneri" VALUES(8,8,4,NULL);
INSERT INTO "analiz_oneri" VALUES(9,3,1,NULL);
INSERT INTO "analiz_oneri" VALUES(9,9,2,NULL);
INSERT INTO "analiz_oneri" VALUES(9,8,3,NULL);
INSERT INTO "analiz_oneri" VALUES(10,3,1,NULL);
INSERT INTO "analiz_oneri" VALUES(10,2,2,NULL);
INSERT INTO "analiz_oneri" VALUES(10,9,3,NULL);
INSERT INTO "analiz_oneri" VALUES(10,8,4,NULL);
INSERT INTO "analiz_oneri" VALUES(11,6,1,NULL);
INSERT INTO "analiz_oneri" VALUES(11,1,2,NULL);
INSERT INTO "analiz_oneri" VALUES(11,3,3,NULL);
INSERT INTO "analiz_oneri" VALUES(11,2,4,NULL);
INSERT INTO "analiz_oneri" VALUES(11,9,5,NULL);
INSERT INTO "analiz_oneri" VALUES(12,1,1,NULL);
INSERT INTO "analiz_oneri" VALUES(12,5,2,NULL);
INSERT INTO "analiz_oneri" VALUES(12,2,3,NULL);
INSERT INTO "analiz_oneri" VALUES(12,9,4,NULL);
INSERT INTO "analiz_oneri" VALUES(12,8,5,NULL);
INSERT INTO "analiz_oneri" VALUES(13,1,1,NULL);
INSERT INTO "analiz_oneri" VALUES(13,5,2,NULL);
INSERT INTO "analiz_oneri" VALUES(13,3,3,NULL);
INSERT INTO "analiz_oneri" VALUES(13,4,4,NULL);
INSERT INTO "analiz_oneri" VALUES(13,2,5,NULL);
INSERT INTO "analiz_oneri" VALUES(14,1,1,NULL);
INSERT INTO "analiz_oneri" VALUES(14,2,2,NULL);
INSERT INTO "analiz_oneri" VALUES(14,9,3,NULL);
INSERT INTO "analiz_oneri" VALUES(14,8,4,NULL);
INSERT INTO "analiz_oneri" VALUES(15,1,1,NULL);
INSERT INTO "analiz_oneri" VALUES(15,2,2,NULL);
INSERT INTO "analiz_oneri" VALUES(15,9,3,NULL);
INSERT INTO "analiz_oneri" VALUES(15,8,4,NULL);
INSERT INTO "analiz_oneri" VALUES(16,5,1,NULL);
INSERT INTO "analiz_oneri" VALUES(16,2,2,NULL);
INSERT INTO "analiz_oneri" VALUES(16,9,3,NULL);
INSERT INTO "analiz_oneri" VALUES(16,8,4,NULL);
INSERT INTO "analiz_oneri" VALUES(17,2,1,NULL);
INSERT INTO "analiz_oneri" VALUES(17,9,2,NULL);
INSERT INTO "analiz_oneri" VALUES(17,8,3,NULL);
INSERT INTO "analiz_oneri" VALUES(18,1,1,NULL);
INSERT INTO "analiz_oneri" VALUES(18,4,2,NULL);
INSERT INTO "analiz_oneri" VALUES(18,2,3,NULL);
INSERT INTO "analiz_oneri" VALUES(18,9,4,NULL);
INSERT INTO "analiz_oneri" VALUES(18,8,5,NULL);
INSERT INTO "analiz_oneri" VALUES(19,9,1,NULL);
INSERT INTO "analiz_oneri" VALUES(19,8,2,NULL);
INSERT INTO "analiz_oneri" VALUES(20,1,1,NULL);
INSERT INTO "analiz_oneri" VALUES(20,4,2,NULL);
INSERT INTO "analiz_oneri" VALUES(20,2,3,NULL);
INSERT INTO "analiz_oneri" VALUES(20,9,4,NULL);
INSERT INTO "analiz_oneri" VALUES(20,8,5,NULL);
INSERT INTO "analiz_oneri" VALUES(21,4,1,NULL);
INSERT INTO "analiz_oneri" VALUES(21,9,2,NULL);
INSERT INTO "analiz_oneri" VALUES(21,8,3,NULL);
INSERT INTO "analiz_oneri" VALUES(22,9,1,NULL);
INSERT INTO "analiz_oneri" VALUES(22,8,2,NULL);
INSERT INTO "analiz_oneri" VALUES(23,5,1,NULL);
INSERT INTO "analiz_oneri" VALUES(23,3,2,NULL);
INSERT INTO "analiz_oneri" VALUES(23,2,3,NULL);
INSERT INTO "analiz_oneri" VALUES(23,9,4,NULL);
INSERT INTO "analiz_oneri" VALUES(23,8,5,NULL);
INSERT INTO "analiz_oneri" VALUES(24,1,1,NULL);
INSERT INTO "analiz_oneri" VALUES(24,4,2,NULL);
INSERT INTO "analiz_oneri" VALUES(24,2,3,NULL);
INSERT INTO "analiz_oneri" VALUES(24,9,4,NULL);
INSERT INTO "analiz_oneri" VALUES(24,8,5,NULL);
INSERT INTO "analiz_oneri" VALUES(25,1,1,NULL);
INSERT INTO "analiz_oneri" VALUES(25,5,2,NULL);
INSERT INTO "analiz_oneri" VALUES(25,3,3,NULL);
INSERT INTO "analiz_oneri" VALUES(25,2,4,NULL);
INSERT INTO "analiz_oneri" VALUES(25,9,5,NULL);
INSERT INTO "analiz_oneri" VALUES(26,3,1,NULL);
INSERT INTO "analiz_oneri" VALUES(26,4,2,NULL);
INSERT INTO "analiz_oneri" VALUES(26,2,3,NULL);
INSERT INTO "analiz_oneri" VALUES(26,9,4,NULL);
INSERT INTO "analiz_oneri" VALUES(26,8,5,NULL);
CREATE TABLE kisisel_oneri (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id      INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    kaynak            TEXT    NOT NULL CHECK (kaynak IN ('yapay_zeka', 'kural')),
    model             TEXT,                                   -- kaynak = 'kural' ise NULL
    ozet              TEXT    NOT NULL CHECK (length(ozet) BETWEEN 1 AND 600),
    olusturma_tarihi  TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK ((kaynak = 'yapay_zeka') = (model IS NOT NULL))     -- yapay zekâ kaydında model adı zorunlu
);
CREATE TABLE kisisel_oneri_madde (
    oneri_id     INTEGER NOT NULL REFERENCES kisisel_oneri(id) ON DELETE CASCADE,
    katalog_id   INTEGER NOT NULL REFERENCES oneri(id)         ON DELETE RESTRICT,
    oncelik      INTEGER NOT NULL CHECK (oncelik BETWEEN 1 AND 5),
    aciklama     TEXT    NOT NULL CHECK (length(aciklama) BETWEEN 1 AND 600),
    rehber_slug  TEXT,                                        -- ilgili rehber konusu (dinamik olabilir)
    PRIMARY KEY (oneri_id, katalog_id),
    UNIQUE (oneri_id, oncelik)
);
CREATE TABLE kullanici (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    ad_soyad      TEXT    NOT NULL CHECK (length(trim(ad_soyad)) >= 2),
    eposta        TEXT    NOT NULL UNIQUE CHECK (eposta LIKE '%_@_%._%'),
    sifre_hash    TEXT    NOT NULL,                     -- siteye giriş parolasının tuzlu hash'i
    kayit_tarihi  TEXT    NOT NULL DEFAULT (datetime('now'))
, rol TEXT NOT NULL DEFAULT 'kullanici'
    CHECK (rol IN ('kullanici', 'yonetici')), basarisiz_giris INTEGER NOT NULL DEFAULT 0
    CHECK (basarisiz_giris >= 0), kilit_bitis TEXT);
INSERT INTO "kullanici" VALUES(1,'Demo Yönetici','yonetici@ornek.test','scrypt:32768:8:1$PX2rlJcf64F9GaXj$20a8bc3cfafddaa239e420deec9da3520976d98b9a4e975ad9649f565ce27aa9828e2bc21371df3db49a3e58eb3f3ede1dc6f7ed3393a6c2202f19f88082f36b','2026-12-10 21:53:32','yonetici',0,NULL);
INSERT INTO "kullanici" VALUES(2,'Demo Kullanıcı','kullanici@ornek.test','scrypt:32768:8:1$kYJFiPewr8tQJBls$9bc3567a9db4887e6d3e69e43ad36c580eb2c13d9b993d47416c2cdf147637242f08c35ffc4841c6d8d91d75298cf7841c7d440de17818a2ea5ff7dc0dd7b9d1','2026-12-10 21:53:32','kullanici',0,NULL);
INSERT INTO "kullanici" VALUES(3,'Test Kullanıcı 1','test1@ornek.test','scrypt:32768:8:1$qMC5IiuQzUvJ7H99$ba957a91503a1c58f6bcb5b48e1e3aba2e8d4a73ae21469fc54d87836ea23a04501fb6978eb4effc7a61f422c6510cc1529943619bc08c0ada858d653051137f','2026-12-10 21:53:32','kullanici',0,NULL);
INSERT INTO "kullanici" VALUES(4,'Test Kullanıcı 2','test2@ornek.test','scrypt:32768:8:1$J6py0JWKjDNYkmFu$2060a0322e897356e50ed1becf5782222035957252fce62fd92005370e328fafa5ba47fbf76b76d9fb65f09a912110f26b3e948a4e1e12f984ec16691137f1d1','2026-12-10 21:53:32','kullanici',0,NULL);
INSERT INTO "kullanici" VALUES(5,'Test Kullanıcı 3','test3@ornek.test','scrypt:32768:8:1$8JM3ljePU4Nr2H7o$41a2dcfdfd7cb1ab5ec59ed8840e344a55239a8aa6272806b036346d1fe7f791df4fe0718b1254c4427995a3be8767995ebc3bcb8e4e9444e1c6ed51eea9b966','2026-12-10 21:53:32','kullanici',0,NULL);
INSERT INTO "kullanici" VALUES(6,'Test Kullanıcı 4','test4@ornek.test','scrypt:32768:8:1$nA1JnEzXgnnPOKAD$ddd4eed08ef6b5a2c2a26af7bbcdfd2a09c9347ebf28d1439b10aa261e61f4aa597d1a04da52b73847d97287990df9a4cddf344fee513708d55fceb2110dea69','2026-12-10 21:53:32','kullanici',0,NULL);
INSERT INTO "kullanici" VALUES(7,'Test Kullanıcı 5','test5@ornek.test','scrypt:32768:8:1$xJRTdaCAP8xRtr1A$7237bc9c82f212c8ce7f712fe92201a5caa2eeae48a183222e690cb1cc999d2aea54a7f43bc7429ebae1c99296a8e594fc898369fe30e3a483e647b3b1ec09ce','2026-12-10 21:53:32','kullanici',0,NULL);
INSERT INTO "kullanici" VALUES(8,'Test Kullanıcı 6','test6@ornek.test','scrypt:32768:8:1$mXcfgpAWSSX6jDLX$5443bcba932ce2f02e24c2eb94a348f8c1e28e61491fe7bd34a0f28372c1c85bb9ba6a752f787c3f9242b2dbc6b4477692c9952033a054e279e84c9fa630edce','2026-12-10 21:53:33','kullanici',0,NULL);
INSERT INTO "kullanici" VALUES(9,'Test Kullanıcı 7','test7@ornek.test','scrypt:32768:8:1$sH5nXIxKKbx2DOEj$28f36d293ea9f35949c4d8dacda9a6e4aa1c345130c2b56b273e800ea8738f4a16f100badcb7ec5bc26f6f1fff4c154aa529c29e6d10e0c738c9992023506222','2026-12-10 21:53:33','kullanici',0,NULL);
INSERT INTO "kullanici" VALUES(10,'Test Kullanıcı 8','test8@ornek.test','scrypt:32768:8:1$axjwDih5T1ZMV44o$14d9e651588c9570f616590cf7d78f4598ed0e6fc2eb53456f59a8af22cde0e2baf542c8f5b8ff87902a9c65592693f1d34f337796da5e612f64bb44e83e4ece','2026-12-10 21:53:33','kullanici',0,NULL);
CREATE TABLE oneri (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    kod       TEXT NOT NULL UNIQUE,                     -- ör. UZUNLUK_ARTIR
    baslik    TEXT NOT NULL,
    aciklama  TEXT NOT NULL,
    kategori  TEXT NOT NULL CHECK (kategori IN ('uzunluk', 'cesitlilik', 'sizinti', 'tekrar', '2fa', 'genel'))
, rehber_konu_id INTEGER REFERENCES rehber_konu(id));
INSERT INTO "oneri" VALUES(1,'UZUNLUK_ARTIR','Parolanızı uzatın','En az 12, tercihen 16 karakterlik parolalar kullanın. Uzunluk, parola gücünü en çok artıran etkendir.','uzunluk',1);
INSERT INTO "oneri" VALUES(2,'PAROLA_CUMLESI','Parola cümlesi kullanın','Birbiriyle ilgisiz 4-5 kelimeden oluşan bir cümle hem güçlü hem de akılda kalıcıdır.','uzunluk',2);
INSERT INTO "oneri" VALUES(3,'BUYUK_HARF_EKLE','Büyük harf ekleyin','Büyük harf kullanmak olası karakter sayısını artırır.','cesitlilik',1);
INSERT INTO "oneri" VALUES(4,'RAKAM_EKLE','Rakam ekleyin','Rakamları başa veya sona değil, parolanın içine dağıtın.','cesitlilik',1);
INSERT INTO "oneri" VALUES(5,'OZEL_KARAKTER','Özel karakter ekleyin','!, ?, #, % gibi özel karakterler tahmin edilmeyi zorlaştırır.','cesitlilik',1);
INSERT INTO "oneri" VALUES(6,'SIZINTI_DEGISTIR','Parolanızı hemen değiştirin','Bu parola bilinen veri sızıntılarında görülmüş. Kullandığınız her hesapta değiştirin.','sizinti',4);
INSERT INTO "oneri" VALUES(7,'TEKRAR_KULLANMA','Her hesapta farklı parola kullanın','Bir sitede sızan parola, aynı parolayı kullandığınız tüm hesapları tehlikeye atar.','tekrar',3);
INSERT INTO "oneri" VALUES(8,'PAROLA_YONETICI','Parola yöneticisi kullanın','Parola yöneticisi her site için güçlü ve benzersiz parola üretip saklar.','genel',7);
INSERT INTO "oneri" VALUES(9,'IKI_FAKTOR','İki adımlı doğrulamayı açın','Parolanız ele geçirilse bile 2FA hesabınıza girilmesini engeller.','2fa',5);
INSERT INTO "oneri" VALUES(10,'YAYGIN_PAROLA','Yaygın parola kullanmayın','Bu parola (veya içindeki kelime) en sık kullanılan parolalar arasında. Saldırganlar ilk önce bu listeyi dener.','sizinti',1);
INSERT INTO "oneri" VALUES(11,'KISISEL_BILGI','Kişisel bilgilerinizi kullanmayın','Adınız, soyadınız veya e-posta adresiniz gibi bilgiler kolayca tahmin edilir.','genel',1);
INSERT INTO "oneri" VALUES(12,'DESEN_KACIN','Tahmin edilebilir desenlerden kaçının','"abc", "123", "qwerty", "aaa" veya doğum yılı gibi desenler parolayı uzun olsa bile zayıflatır.','genel',1);
INSERT INTO "oneri" VALUES(13,'PAROLA_PAYLASMA','Parolalarınızı kimseyle paylaşmayın','Paylaşılan parola artık yalnızca sizin kontrolünüzde değildir. Ortak erişim gerekiyorsa parola yöneticisinin paylaşım özelliğini kullanın.','genel',7);
INSERT INTO "oneri" VALUES(14,'SIZINTI_KONTROL_ET','Parolalarınızı sızıntı listelerinde kontrol edin','Önemli hesaplarınızın parolalarını Sızıntı Kontrolü sayfasında düzenli olarak kontrol edin; sızmış bir parolayı hemen değiştirin.','sizinti',4);
INSERT INTO "oneri" VALUES(15,'FARKINDALIK_TEKRAR','Zorlandığınız konuyu tekrar okuyun','Quizde en çok yanlış yaptığınız rehber konusunu yeniden okuyup quizi tekrar çözün.','genel',1);
CREATE TABLE oturum (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id    INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    token_ozeti     TEXT    NOT NULL UNIQUE,
    olusturma       TEXT    NOT NULL DEFAULT (datetime('now')),
    bitis           TEXT    NOT NULL,                        -- bu andan sonra geçersiz
    iptal_edildi    INTEGER NOT NULL DEFAULT 0 CHECK (iptal_edildi IN (0, 1))
);
CREATE TABLE quiz_deneme (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id  INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    baslangic     TEXT    NOT NULL DEFAULT (datetime('now')),
    son_teslim    TEXT    NOT NULL,              -- bu andan sonra cevap kabul edilmez
    sonuc_id      INTEGER UNIQUE REFERENCES quiz_sonucu(id) ON DELETE CASCADE  -- NULL = devam ediyor
);
INSERT INTO "quiz_deneme" VALUES(1,2,'2026-12-10 21:53:33','2026-12-10 22:23:33',10);
INSERT INTO "quiz_deneme" VALUES(2,2,'2026-12-10 21:53:33','2026-12-10 22:23:33',11);
CREATE TABLE quiz_deneme_soru (
    deneme_id           INTEGER NOT NULL REFERENCES quiz_deneme(id) ON DELETE CASCADE,
    soru_id             INTEGER NOT NULL REFERENCES quiz_soru(id)   ON DELETE RESTRICT,
    sira                INTEGER NOT NULL CHECK (sira > 0),
    secilen_secenek_id  INTEGER REFERENCES quiz_secenek(id),          -- gönderilene kadar NULL
    dogru_mu            INTEGER CHECK (dogru_mu IN (0, 1)),
    PRIMARY KEY (deneme_id, soru_id),            -- aynı soru bir denemede iki kez çıkmaz
    UNIQUE (deneme_id, sira)
);
INSERT INTO "quiz_deneme_soru" VALUES(1,2,1,5,1);
INSERT INTO "quiz_deneme_soru" VALUES(1,8,2,31,0);
INSERT INTO "quiz_deneme_soru" VALUES(1,17,3,66,0);
INSERT INTO "quiz_deneme_soru" VALUES(1,7,4,26,0);
INSERT INTO "quiz_deneme_soru" VALUES(1,13,5,49,1);
INSERT INTO "quiz_deneme_soru" VALUES(1,12,6,46,0);
INSERT INTO "quiz_deneme_soru" VALUES(1,19,7,73,1);
INSERT INTO "quiz_deneme_soru" VALUES(1,6,8,21,1);
INSERT INTO "quiz_deneme_soru" VALUES(1,10,9,39,0);
INSERT INTO "quiz_deneme_soru" VALUES(1,4,10,14,0);
INSERT INTO "quiz_deneme_soru" VALUES(2,10,1,38,0);
INSERT INTO "quiz_deneme_soru" VALUES(2,1,2,1,1);
INSERT INTO "quiz_deneme_soru" VALUES(2,7,3,28,0);
INSERT INTO "quiz_deneme_soru" VALUES(2,6,4,23,0);
INSERT INTO "quiz_deneme_soru" VALUES(2,15,5,57,1);
INSERT INTO "quiz_deneme_soru" VALUES(2,3,6,9,1);
INSERT INTO "quiz_deneme_soru" VALUES(2,13,7,50,0);
INSERT INTO "quiz_deneme_soru" VALUES(2,18,8,71,0);
INSERT INTO "quiz_deneme_soru" VALUES(2,19,9,76,0);
INSERT INTO "quiz_deneme_soru" VALUES(2,9,10,33,1);
CREATE TABLE quiz_secenek (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    soru_id  INTEGER NOT NULL REFERENCES quiz_soru(id) ON DELETE CASCADE,
    metin    TEXT    NOT NULL,
    dogru    INTEGER NOT NULL DEFAULT 0 CHECK (dogru IN (0, 1)),
    UNIQUE (soru_id, metin)                      -- aynı soruda aynı seçenek iki kez olamaz
);
INSERT INTO "quiz_secenek" VALUES(1,1,'Uzunluğu',1);
INSERT INTO "quiz_secenek" VALUES(2,1,'Sonuna ünlem işareti eklenmesi',0);
INSERT INTO "quiz_secenek" VALUES(3,1,'İlk harfinin büyük yazılması',0);
INSERT INTO "quiz_secenek" VALUES(4,1,'İçinde doğum yılının bulunması',0);
INSERT INTO "quiz_secenek" VALUES(5,2,'mavi-kalem-rüzgar-otobüs-71',1);
INSERT INTO "quiz_secenek" VALUES(6,2,'Galatasaray1905',0);
INSERT INTO "quiz_secenek" VALUES(7,2,'P@ssw0rd!',0);
INSERT INTO "quiz_secenek" VALUES(8,2,'Ahmet1990',0);
INSERT INTO "quiz_secenek" VALUES(9,3,'Saldırı araçları bu tür değişiklikleri otomatik olarak dener',1);
INSERT INTO "quiz_secenek" VALUES(10,3,'Özel karakterler sitelerde kabul edilmez',0);
INSERT INTO "quiz_secenek" VALUES(11,3,'Simgeler parolayı kısaltır',0);
INSERT INTO "quiz_secenek" VALUES(12,3,'Büyük harf içermediği için',0);
INSERT INTO "quiz_secenek" VALUES(13,4,'kedi-bulut-çekiç-mavi-elma',1);
INSERT INTO "quiz_secenek" VALUES(14,4,'Ağaç yaş iken eğilir',0);
INSERT INTO "quiz_secenek" VALUES(15,4,'seni çok seviyorum',0);
INSERT INTO "quiz_secenek" VALUES(16,4,'aaaa-bbbb-cccc-dddd',0);
INSERT INTO "quiz_secenek" VALUES(17,5,'Rastgele seçilmiş kelimelerin sayısı',1);
INSERT INTO "quiz_secenek" VALUES(18,5,'İçindeki özel karakter sayısı',0);
INSERT INTO "quiz_secenek" VALUES(19,5,'Kelimelerin Türkçe olması',0);
INSERT INTO "quiz_secenek" VALUES(20,5,'Kelimelerin büyük harfle başlaması',0);
INSERT INTO "quiz_secenek" VALUES(21,6,'Birbiriyle ilgisiz ve rastgele',1);
INSERT INTO "quiz_secenek" VALUES(22,6,'Sevdiğiniz bir şarkının ilk dizesinden',0);
INSERT INTO "quiz_secenek" VALUES(23,6,'Aile üyelerinizin isimlerinden',0);
INSERT INTO "quiz_secenek" VALUES(24,6,'Aynı kelimeyi birkaç kez tekrarlayarak',0);
INSERT INTO "quiz_secenek" VALUES(25,7,'Sızan e-posta–parola çiftlerinin başka sitelerde denenmesi',1);
INSERT INTO "quiz_secenek" VALUES(26,7,'Parolanın tüm kombinasyonlarının tek tek denenmesi',0);
INSERT INTO "quiz_secenek" VALUES(27,7,'Sahte bir e-postayla parola istenmesi',0);
INSERT INTO "quiz_secenek" VALUES(28,7,'Klavye tuş vuruşlarının kaydedilmesi',0);
INSERT INTO "quiz_secenek" VALUES(29,8,'Bir sitedeki sızıntı diğer hesaplarınızı da tehlikeye atar',1);
INSERT INTO "quiz_secenek" VALUES(30,8,'Parola güçlü olduğu için risk oluşmaz',0);
INSERT INTO "quiz_secenek" VALUES(31,8,'Yalnızca sızıntının olduğu sitedeki hesap etkilenir',0);
INSERT INTO "quiz_secenek" VALUES(32,8,'Siteler aynı parolanın kullanılmasına izin vermez',0);
INSERT INTO "quiz_secenek" VALUES(33,9,'Her hesap için parola yöneticisinin ürettiği farklı bir parola',1);
INSERT INTO "quiz_secenek" VALUES(34,9,'Ana parolanın sonuna site adını eklemek',0);
INSERT INTO "quiz_secenek" VALUES(35,9,'Önemsiz siteler için hep aynı parolayı kullanmak',0);
INSERT INTO "quiz_secenek" VALUES(36,9,'Parolaları masadaki bir kâğıda yazmak',0);
INSERT INTO "quiz_secenek" VALUES(37,10,'Parola özetinin yalnızca ilk 5 karakterini',1);
INSERT INTO "quiz_secenek" VALUES(38,10,'Parolanın kendisini',0);
INSERT INTO "quiz_secenek" VALUES(39,10,'Parolanın şifrelenmiş tam halini',0);
INSERT INTO "quiz_secenek" VALUES(40,10,'E-posta adresinizi ve parolanızı',0);
INSERT INTO "quiz_secenek" VALUES(41,11,'Bu parolayı kullandığınız tüm hesaplarda değiştirmelisiniz',1);
INSERT INTO "quiz_secenek" VALUES(42,11,'Yalnızca sızıntının olduğu sitede değiştirmelisiniz',0);
INSERT INTO "quiz_secenek" VALUES(43,11,'Parolanın sonuna bir rakam eklemelisiniz',0);
INSERT INTO "quiz_secenek" VALUES(44,11,'Sızıntı eskiyse bir şey yapmanıza gerek yoktur',0);
INSERT INTO "quiz_secenek" VALUES(45,12,'Saldırganlar sızıntı listelerini sürekli yeni saldırılarda kullanır',1);
INSERT INTO "quiz_secenek" VALUES(46,12,'Sızıntılar bir süre sonra kendiliğinden silinir',0);
INSERT INTO "quiz_secenek" VALUES(47,12,'Eski parolalar kırılamaz',0);
INSERT INTO "quiz_secenek" VALUES(48,12,'Siteler eski parolaları kabul etmez',0);
INSERT INTO "quiz_secenek" VALUES(49,13,'Parola ele geçirilse bile hesaba girişi engeller',1);
INSERT INTO "quiz_secenek" VALUES(50,13,'Parolayı daha uzun hale getirir',0);
INSERT INTO "quiz_secenek" VALUES(51,13,'Parolayı hatırlamayı kolaylaştırır',0);
INSERT INTO "quiz_secenek" VALUES(52,13,'Veri sızıntılarını tamamen önler',0);
INSERT INTO "quiz_secenek" VALUES(53,14,'SMS ile gelen kod',1);
INSERT INTO "quiz_secenek" VALUES(54,14,'Doğrulama uygulaması',0);
INSERT INTO "quiz_secenek" VALUES(55,14,'Fiziksel güvenlik anahtarı',0);
INSERT INTO "quiz_secenek" VALUES(56,14,'Geçiş anahtarı (passkey)',0);
INSERT INTO "quiz_secenek" VALUES(57,15,'Kodu vermeden aramayı bitirip bankayı resmi numarasından aramalısınız',1);
INSERT INTO "quiz_secenek" VALUES(58,15,'Bankadan aradığı için kodu söylemelisiniz',0);
INSERT INTO "quiz_secenek" VALUES(59,15,'Kodun yalnızca yarısını söylemelisiniz',0);
INSERT INTO "quiz_secenek" VALUES(60,15,'Kodu SMS ile göndermelisiniz',0);
INSERT INTO "quiz_secenek" VALUES(61,16,'"Hesabınız 24 saat içinde kapatılacak, hemen giriş yapın" gibi aciliyet',1);
INSERT INTO "quiz_secenek" VALUES(62,16,'Mesajda sizin adınızın geçmesi',0);
INSERT INTO "quiz_secenek" VALUES(63,16,'Mesajda kurum logosunun bulunması',0);
INSERT INTO "quiz_secenek" VALUES(64,16,'Mesajın Türkçe yazılmış olması',0);
INSERT INTO "quiz_secenek" VALUES(65,17,'Kurumun sitesine adresi kendiniz yazarak gitmek',1);
INSERT INTO "quiz_secenek" VALUES(66,17,'Bağlantıya tıklayıp sayfanın tasarımına bakmak',0);
INSERT INTO "quiz_secenek" VALUES(67,17,'E-postadaki telefon numarasını aramak',0);
INSERT INTO "quiz_secenek" VALUES(68,17,'Sayfada kilit simgesi varsa güvenmek',0);
INSERT INTO "quiz_secenek" VALUES(69,18,'Kayıtlı parolayı yalnızca doğru alan adında otomatik doldurur',1);
INSERT INTO "quiz_secenek" VALUES(70,18,'Sahte e-postaları otomatik olarak siler',0);
INSERT INTO "quiz_secenek" VALUES(71,18,'Bağlantılara tıklamayı engeller',0);
INSERT INTO "quiz_secenek" VALUES(72,18,'Parolayı her gün değiştirir',0);
INSERT INTO "quiz_secenek" VALUES(73,19,'Ana parola',1);
INSERT INTO "quiz_secenek" VALUES(74,19,'E-posta parolanız',0);
INSERT INTO "quiz_secenek" VALUES(75,19,'Banka parolanız',0);
INSERT INTO "quiz_secenek" VALUES(76,19,'Hiçbiri, parola gerekmez',0);
INSERT INTO "quiz_secenek" VALUES(77,20,'Başka yerde kullanılmayan uzun bir parola cümlesi',1);
INSERT INTO "quiz_secenek" VALUES(78,20,'E-posta parolanızla aynı parola',0);
INSERT INTO "quiz_secenek" VALUES(79,20,'Kısa ama özel karakterli bir parola',0);
INSERT INTO "quiz_secenek" VALUES(80,20,'Doğum tarihiniz',0);
INSERT INTO "quiz_secenek" VALUES(81,21,'Her site için güçlü ve benzersiz parolaları üretip saklaması',1);
INSERT INTO "quiz_secenek" VALUES(82,21,'Parolaları kısaltması',0);
INSERT INTO "quiz_secenek" VALUES(83,21,'Veri sızıntılarını tamamen engellemesi',0);
INSERT INTO "quiz_secenek" VALUES(84,21,'İki adımlı doğrulamayı gereksiz kılması',0);
CREATE TABLE quiz_sonucu (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id       INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    dogru_sayisi       INTEGER NOT NULL CHECK (dogru_sayisi >= 0),
    soru_sayisi        INTEGER NOT NULL CHECK (soru_sayisi > 0),
    puan               INTEGER NOT NULL CHECK (puan BETWEEN 0 AND 100),
    tamamlanma_tarihi  TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK (dogru_sayisi <= soru_sayisi)                 -- tablo düzeyinde kısıt
);
INSERT INTO "quiz_sonucu" VALUES(1,1,8,10,80,'2026-12-10 21:53:32');
INSERT INTO "quiz_sonucu" VALUES(2,3,10,10,100,'2026-12-10 21:53:32');
INSERT INTO "quiz_sonucu" VALUES(3,3,4,10,40,'2026-12-10 21:53:32');
INSERT INTO "quiz_sonucu" VALUES(4,4,3,10,30,'2026-12-10 21:53:32');
INSERT INTO "quiz_sonucu" VALUES(5,5,4,10,40,'2026-12-10 21:53:32');
INSERT INTO "quiz_sonucu" VALUES(6,5,4,10,40,'2026-12-10 21:53:32');
INSERT INTO "quiz_sonucu" VALUES(7,9,10,10,100,'2026-12-10 21:53:33');
INSERT INTO "quiz_sonucu" VALUES(8,9,5,10,50,'2026-12-10 21:53:33');
INSERT INTO "quiz_sonucu" VALUES(9,10,8,10,80,'2026-12-10 21:53:33');
INSERT INTO "quiz_sonucu" VALUES(10,2,4,10,40,'2026-12-10 21:53:33');
INSERT INTO "quiz_sonucu" VALUES(11,2,4,10,40,'2026-12-10 21:53:33');
CREATE TABLE quiz_soru (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    konu_id   INTEGER NOT NULL REFERENCES rehber_konu(id) ON DELETE RESTRICT,
    metin     TEXT    NOT NULL UNIQUE,
    aciklama  TEXT    NOT NULL,                  -- cevaptan sonra gösterilen açıklama
    aktif     INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1))
);
INSERT INTO "quiz_soru" VALUES(1,1,'Bir parolanın gücünü en çok artıran özellik hangisidir?','Her ek karakter olası kombinasyon sayısını katlayarak artırır; uzunluk tek başına en etkili ölçüttür.',1);
INSERT INTO "quiz_soru" VALUES(2,1,'Aşağıdakilerden hangisi en güçlü parola adayıdır?','Uzun ve birbiriyle ilgisiz kelimelerden oluşuyor. Diğerleri yaygın bir kelime, bilinen bir simge değişikliği veya kişisel bilgi içeriyor.',1);
INSERT INTO "quiz_soru" VALUES(3,1,'"Parola" kelimesinin harflerini simgelerle değiştirmek ("P@r0la") parolayı neden yeterince güçlü yapmaz?','Harf–simge değişiklikleri (a→@, o→0) o kadar yaygındır ki sözlük saldırısı araçları bunları kendiliğinden dener.',1);
INSERT INTO "quiz_soru" VALUES(4,2,'Aşağıdakilerden hangisi iyi bir parola cümlesidir?','Rastgele ve ilgisiz kelimelerden oluşuyor. Atasözleri ve sık kullanılan ifadeler sözlük listelerinde yer alır; tekrar eden harfler de kolay tahmin edilir.',1);
INSERT INTO "quiz_soru" VALUES(5,2,'Bir parola cümlesinin gücünü asıl sağlayan nedir?','Her rastgele kelime, tahmin edilmesi gereken olasılık sayısını büyük ölçüde artırır.',1);
INSERT INTO "quiz_soru" VALUES(6,2,'Parola cümlesi için kelimeler nasıl seçilmelidir?','Anlamlı bir cümle veya kişisel isimler tahmin edilebilir; rastgelelik parolayı güçlü kılar.',1);
INSERT INTO "quiz_soru" VALUES(7,3,'"Credential stuffing" saldırısı nedir?','Saldırgan parolayı tahmin etmez; bir sitede sızan bilgileri, aynı parolanın kullanıldığı diğer sitelerde dener.',1);
INSERT INTO "quiz_soru" VALUES(8,3,'Aynı güçlü parolayı tüm hesaplarınızda kullanırsanız ne olur?','Parola sızdığında gücü önemini yitirir; saldırgan onu bildiği için diğer hesaplarda doğrudan kullanabilir.',1);
INSERT INTO "quiz_soru" VALUES(9,3,'Aşağıdakilerden hangisi güvenli bir yaklaşımdır?','Her hesapta benzersiz ve rastgele bir parola, bir sızıntının diğer hesaplara yayılmasını engeller.',1);
INSERT INTO "quiz_soru" VALUES(10,4,'Sızıntı kontrolü yapan servisler k-anonimlik yöntemiyle ne gönderir?','Yalnızca özetin kısa bir öneki gönderildiği için servis hangi parolanın sorgulandığını bilemez.',1);
INSERT INTO "quiz_soru" VALUES(11,4,'Parolanızın bir sızıntıda yer aldığını öğrendiniz. Ne yapmalısınız?','Sızan parola listeleri tüm sitelerde denenir; aynı parolanın kullanıldığı her hesap risk altındadır.',1);
INSERT INTO "quiz_soru" VALUES(12,4,'Sızan parolalar neden yıllar sonra bile tehlikelidir?','Sızıntı listeleri birleştirilip yeniden paylaşılır; değiştirilmemiş parolalar yıllar sonra da işe yarar.',1);
INSERT INTO "quiz_soru" VALUES(13,5,'İki adımlı doğrulamanın temel faydası nedir?','Saldırgan parolayı bilse bile ikinci kanıta (kod, anahtar) sahip olmadığı için giriş yapamaz.',1);
INSERT INTO "quiz_soru" VALUES(14,5,'Aşağıdaki 2FA yöntemlerinden hangisi genellikle en zayıf olanıdır?','SMS kodları SIM kart kopyalama gibi yöntemlerle ele geçirilebilir; yine de hiç 2FA kullanmamaktan iyidir.',1);
INSERT INTO "quiz_soru" VALUES(15,5,'Arayan biri "Bankadan arıyorum, size gelen doğrulama kodunu söyler misiniz?" diyor. Ne yapmalısınız?','Kurumlar doğrulama kodunu asla telefonla istemez; bu bir sosyal mühendislik girişimidir.',1);
INSERT INTO "quiz_soru" VALUES(16,6,'Aşağıdakilerden hangisi oltalama mesajının tipik bir işaretidir?','Saldırganlar düşünmeden hareket etmeniz için aciliyet ve korku yaratır. Logo ve ad gibi ayrıntılar kolayca taklit edilebilir.',1);
INSERT INTO "quiz_soru" VALUES(17,6,'Bir e-postadaki bağlantının gerçek olup olmadığından emin olmak için en doğru yol hangisidir?','Sahte sayfalar birebir kopyalanabilir ve kilit simgesine sahip olabilir; adresi kendiniz yazmak sahte bağlantıyı devre dışı bırakır.',1);
INSERT INTO "quiz_soru" VALUES(18,6,'Parola yöneticisi oltalamaya karşı nasıl korur?','Sahte "paypa1.com" sitesinde parola yöneticisi doldurma önermez; bu da bir uyarı işaretidir.',1);
INSERT INTO "quiz_soru" VALUES(19,7,'Parola yöneticisi kullanırken hatırlamanız gereken tek parola hangisidir?','Diğer tüm parolalar ana parolayla korunan kasada saklanır.',1);
INSERT INTO "quiz_soru" VALUES(20,7,'Ana parola için en uygun seçim hangisidir?','Ana parola tüm kasayı korur; uzun, benzersiz ve tahmin edilemez olmalıdır.',1);
INSERT INTO "quiz_soru" VALUES(21,7,'Parola yöneticisinin en büyük faydası nedir?','Benzersiz parolalar sayesinde bir sitedeki sızıntı diğer hesaplarınızı etkilemez.',1);
CREATE TABLE rehber_konu (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    slug              TEXT    NOT NULL UNIQUE CHECK (slug NOT GLOB '*[^a-z0-9-]*' AND length(slug) >= 3),
    baslik            TEXT    NOT NULL,
    ozet              TEXT    NOT NULL,
    icerik            TEXT    NOT NULL,          -- paragraflar boş satırla ayrılır
    anahtar_noktalar  TEXT    NOT NULL,          -- her satır bir madde
    sira              INTEGER NOT NULL UNIQUE CHECK (sira > 0)
);
INSERT INTO "rehber_konu" VALUES(1,'guclu-parola','Güçlü parola nasıl oluşturulur?','Uzunluk, çeşitlilik ve tahmin edilemezlik bir parolayı güçlü yapar.','Saldırganlar parolaları iki yolla bulmaya çalışır: olası tüm kombinasyonları tek tek dener (kaba kuvvet) ya da daha önce sızmış parola ve sözlük listelerini dener. Güçlü bir parola her iki yönteme de dayanıklı olmalıdır.

Uzunluk en önemli etkendir. Her ek karakter, denenmesi gereken kombinasyon sayısını katlayarak artırır. Bu yüzden 8 karakterlik bir parolayı kırmak, aynı türden 16 karakterlik bir parolayı kırmaktan milyarlarca kat daha kolaydır.

Büyük harf, küçük harf, rakam ve özel karakter kullanmak karakter havuzunu büyütür. Ancak "Parola1!" gibi bilinen bir kalıba sıkıştırılmış çeşitlilik pek işe yaramaz. Adınız, doğum yılınız, tuttuğunuz takım, "123" veya "qwerty" gibi tahmin edilebilir parçalardan kaçının. Harfleri benzer simgelerle değiştirmek ("P@r0la") de yeterli değildir; saldırı araçları bu değişiklikleri otomatik olarak dener.','En az 12, tercihen 16 karakter kullanın.
Kişisel bilgi, takım adı ve sözlük kelimesi kullanmayın.
Klavye ve sayı dizilerinden (qwerty, 123456) kaçının.
Her hesap için farklı bir parola kullanın.',1);
INSERT INTO "rehber_konu" VALUES(2,'parola-cumlesi','Parola cümlesi: uzun ama akılda kalıcı','Rastgele seçilmiş birkaç kelime, karmaşık kısa parolalardan hem daha güçlü hem daha kolay hatırlanır.','Parola cümlesi, birbiriyle anlam ilişkisi olmayan 4–6 kelimenin birleştirilmesiyle oluşturulur; örneğin "turuncu-vapur-kaktüs-defter". Böyle bir parola hem uzundur hem de karmaşık simgelerden oluşan kısa parolalara göre çok daha kolay hatırlanır.

Kelimeler rastgele seçilmelidir. Bilinen bir şarkı sözü, atasözü veya film repliği sözlük saldırısı listelerinde yer alır ve parola cümlesinin avantajını ortadan kaldırır.

Site kuralları rakam veya özel karakter istiyorsa kelimelerin arasına ayraç (-, .) ve bir rakam eklenebilir. Parola cümlesinin asıl gücünü ise rastgele seçilmiş kelimelerin sayısı sağlar.','4–6 rastgele ve birbiriyle ilgisiz kelime seçin.
Şarkı sözü, atasözü ve replik kullanmayın.
Gerekirse kelimeler arasına ayraç ve rakam ekleyin.',2);
INSERT INTO "rehber_konu" VALUES(3,'tekrar-kullanim','Aynı parolayı tekrar kullanmanın riski','Tek bir sızıntı, aynı parolayı kullandığınız tüm hesapları tehlikeye atar.','Bir site saldırıya uğrayıp kullanıcı bilgileri sızdığında, saldırganlar bu e-posta ve parola çiftlerini başka sitelerde de otomatik olarak dener. Bu saldırıya "credential stuffing" (kimlik bilgisi doldurma) denir.

Aynı parolayı birden çok hesapta kullanan biri için tek bir sızıntı; e-posta, sosyal medya ve bankacılık hesaplarının hepsinin ele geçirilmesi anlamına gelebilir. Parolanın güçlü olması bu durumda koruma sağlamaz, çünkü saldırgan parolayı tahmin etmez; onu zaten bilir.

Bu yüzden her hesabın kendine özgü bir parolası olmalıdır. "Parola1-facebook", "Parola1-gmail" gibi küçük değişiklikler de güvenli değildir; saldırganlar bu kalıpları kolayca dener.','Her hesap için ayrı bir parola kullanın.
Tek bir sızıntı tüm hesapları riske atabilir.
Parolaya site adı eklemek gibi küçük değişiklikler yeterli değildir.
Parola yöneticisi bu işi kolaylaştırır.',3);
INSERT INTO "rehber_konu" VALUES(4,'veri-sizintilari','Veri sızıntıları ve sızıntı kontrolü','Sızan parolalar yıllarca kullanılır; parolanızın sızıp sızmadığı, parolanız paylaşılmadan kontrol edilebilir.','Veri sızıntısı, bir kurumun sakladığı kullanıcı bilgilerinin yetkisiz kişilerin eline geçmesidir. Sızan veriler çoğu zaman internette paylaşılır veya satılır ve yıllarca yeni saldırılarda kullanılır.

Have I Been Pwned gibi servisler, bilinen sızıntılarda yer alan yüz milyonlarca parolayı bir araya getirir. Parolanız kontrol edilirken k-anonimlik yöntemi kullanılır: parolanın kendisi değil, özetinin (hash) yalnızca ilk 5 karakteri gönderilir. Servis bu önekle başlayan tüm özetleri döndürür ve eşleşme sizin tarafınızda aranır. Böylece servis parolanızı hiçbir zaman öğrenmez.

Parolanız bir sızıntıda görünüyorsa, onu kullandığınız her hesapta hemen değiştirin ve bu parolayı bir daha kullanmayın. Önemli hesaplarınızda iki adımlı doğrulamayı da açın.','Sızan parolalar yıllarca saldırılarda kullanılır.
k-anonimlik: parolanın kendisi hiçbir zaman gönderilmez.
Sızmış bir parolayı kullandığınız her yerde değiştirin.',4);
INSERT INTO "rehber_konu" VALUES(5,'iki-adimli-dogrulama','İki adımlı doğrulama (2FA)','Parolanız ele geçirilse bile ikinci bir kanıt istenerek hesabınız korunur.','İki adımlı doğrulama, giriş yaparken parolanın yanında ikinci bir kanıt ister: telefonunuzdaki doğrulama uygulamasının ürettiği kod, bir güvenlik anahtarı veya SMS ile gelen kod. Parolanız ele geçirilse bile saldırgan bu ikinci adımı geçemez.

Yöntemlerin güvenlik düzeyi farklıdır. Fiziksel güvenlik anahtarları ve doğrulama uygulamaları SMS''e göre daha güvenlidir; çünkü SMS kodları SIM kart kopyalama (SIM swap) gibi yöntemlerle ele geçirilebilir. Yine de SMS ile 2FA, hiç kullanmamaktan çok daha iyidir.

Doğrulama kodunu kimseyle paylaşmayın. Banka, kargo şirketi veya "destek ekibi" olduğunu söyleyen biri sizden bu kodu istiyorsa bu bir dolandırıcılık girişimidir.','Parolaya ek olarak ikinci bir kanıt istenir.
Doğrulama uygulaması ve güvenlik anahtarı SMS''ten daha güvenlidir.
Doğrulama kodunu asla kimseyle paylaşmayın.
Önce e-posta ve bankacılık hesaplarında açın.',5);
INSERT INTO "rehber_konu" VALUES(6,'oltalama','Oltalama (phishing) saldırılarını tanıma','En güçlü parola bile sahte bir sayfaya yazıldığında saldırganın eline geçer.','Oltalama, saldırganın güvenilir bir kurum gibi davranarak sizi sahte bir sayfaya yönlendirmesi ve parolanızı ya da kart bilgilerinizi girmenizi sağlamasıdır. Parolanız ne kadar güçlü olursa olsun, sahte bir sayfaya yazıldığında saldırganın eline geçer.

Uyarı işaretleri şunlardır: aciliyet ve tehdit ("hesabınız 24 saat içinde kapatılacak"), beklenmedik ödül veya kargo bildirimleri, yazım hataları ve gerçeğine çok benzeyen ama farklı alan adları (ör. "paypa1.com"). Adres çubuğundaki kilit simgesi yalnızca bağlantının şifreli olduğunu gösterir; sitenin gerçek olduğunu kanıtlamaz.

Şüpheli bir mesajdaki bağlantıya tıklamak yerine kurumun sitesine adresi kendiniz yazarak gidin. Parola yöneticileri de yardımcı olur: kayıtlı parolayı yalnızca doğru alan adında otomatik doldururlar.','Aciliyet ve tehdit dili bir uyarı işaretidir.
Alan adını harf harf kontrol edin.
Kilit simgesi sitenin gerçek olduğunu kanıtlamaz.
Bağlantıya tıklamak yerine adresi kendiniz yazın.',6);
INSERT INTO "rehber_konu" VALUES(7,'parola-yoneticisi','Parola yöneticileri','Tek bir güçlü ana parolayla, her site için benzersiz parolalar kullanmanın en kolay yolu.','Parola yöneticisi, tüm parolalarınızı şifreli bir kasada saklayan bir uygulamadır. Siz yalnızca tek bir güçlü ana parolayı hatırlarsınız; yönetici her site için uzun, rastgele ve benzersiz parolalar üretir ve sizin yerinize doldurur.

Kasa, ana parolanızdan türetilen bir anahtarla şifrelenir. İyi tasarlanmış yöneticilerde hizmet sağlayıcı bile kasanızın içeriğini göremez. Tarayıcıların yerleşik parola yöneticileri de hiç kullanmamaktan iyidir.

Ana parola bir parola cümlesi olmalı, başka hiçbir yerde kullanılmamalı ve parola yöneticisi hesabında iki adımlı doğrulama mutlaka açık olmalıdır.','Tek bir güçlü ana parola, her site için benzersiz bir parola.
Ana parola için parola cümlesi kullanın.
Parola yöneticisi hesabında 2FA açın.',7);
CREATE TABLE schema_surumu (
               surum            INTEGER PRIMARY KEY,
               dosya            TEXT NOT NULL,
               uygulanma_tarihi TEXT NOT NULL DEFAULT (datetime('now'))
           );
INSERT INTO "schema_surumu" VALUES(1,'001_ilk_sema.sql','2026-12-10 21:53:32');
INSERT INTO "schema_surumu" VALUES(2,'002_oneri_katalogu.sql','2026-12-10 21:53:32');
INSERT INTO "schema_surumu" VALUES(3,'003_kimlik_dogrulama.sql','2026-12-10 21:53:32');
INSERT INTO "schema_surumu" VALUES(4,'004_parola_analizi.sql','2026-12-10 21:53:32');
INSERT INTO "schema_surumu" VALUES(5,'005_rehber_quiz.sql','2026-12-10 21:53:32');
INSERT INTO "schema_surumu" VALUES(6,'006_rehber_icerigi.sql','2026-12-10 21:53:32');
INSERT INTO "schema_surumu" VALUES(7,'007_sizinti_kontrolu.sql','2026-12-10 21:53:32');
INSERT INTO "schema_surumu" VALUES(8,'008_kisisel_oneri.sql','2026-12-10 21:53:32');
INSERT INTO "schema_surumu" VALUES(9,'009_guvenlik_skoru.sql','2026-12-10 21:53:32');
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
INSERT INTO "skor_gecmisi" VALUES(1,2,'2026-12-10',61,51,100,40,NULL);
INSERT INTO "skor_gecmisi" VALUES(2,2,'2026-11-26',32,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(3,2,'2026-11-27',35,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(4,2,'2026-11-28',35,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(5,2,'2026-11-29',36,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(6,2,'2026-11-30',43,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(7,2,'2026-12-01',39,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(8,2,'2026-12-02',48,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(9,2,'2026-12-03',46,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(10,2,'2026-12-04',48,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(11,2,'2026-12-05',54,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(12,2,'2026-12-06',54,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(13,2,'2026-12-07',55,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(14,2,'2026-12-08',56,NULL,NULL,NULL,NULL);
INSERT INTO "skor_gecmisi" VALUES(15,2,'2026-12-09',58,NULL,NULL,NULL,NULL);
CREATE INDEX ix_analiz_kullanici_tarih ON analiz_kaydi (kullanici_id, analiz_tarihi DESC);
CREATE INDEX ix_analiz_oneri_oneri ON analiz_oneri (oneri_id);
CREATE INDEX ix_quiz_kullanici ON quiz_sonucu (kullanici_id);
CREATE INDEX ix_oturum_kullanici ON oturum (kullanici_id);
CREATE INDEX ix_soru_konu ON quiz_soru (konu_id);
CREATE UNIQUE INDEX ux_secenek_tek_dogru ON quiz_secenek (soru_id) WHERE dogru = 1;
CREATE INDEX ix_deneme_kullanici ON quiz_deneme (kullanici_id);
CREATE INDEX ix_analiz_sizinti ON analiz_kaydi (kullanici_id, sizinti_durumu);
CREATE INDEX ix_kisisel_oneri_kullanici ON kisisel_oneri (kullanici_id, olusturma_tarihi DESC);
CREATE INDEX ix_ai_gunluk_kullanici_tarih ON ai_gunluk (kullanici_id, tarih);
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('oneri',15);
INSERT INTO "sqlite_sequence" VALUES('rehber_konu',7);
INSERT INTO "sqlite_sequence" VALUES('quiz_soru',21);
INSERT INTO "sqlite_sequence" VALUES('quiz_secenek',84);
INSERT INTO "sqlite_sequence" VALUES('kullanici',10);
INSERT INTO "sqlite_sequence" VALUES('analiz_kaydi',26);
INSERT INTO "sqlite_sequence" VALUES('quiz_sonucu',11);
INSERT INTO "sqlite_sequence" VALUES('quiz_deneme',2);
INSERT INTO "sqlite_sequence" VALUES('skor_gecmisi',15);
COMMIT;
