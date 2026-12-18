"""Sızıntı Kontrolü testleri (Hafta 9). Gerçek HIBP'ye hiç bağlanılmaz; `sahte_hibp` kullanılır."""
import hashlib

import requests

from app.servisler import parola_analiz, sizinti_kontrol
from app.servisler.sizinti_kontrol import HizSiniri, OnBellek, SizintiHatasi
from tests.conftest import SahteYanit

PAROLA = "Parola123"
OZET = hashlib.sha1(PAROLA.encode()).hexdigest().upper()  # A719CC488E1086A03AD79D4595DA9C62BBAFC913


def _bearer(istemci, eposta="ayse@ornek.test"):
    istemci.post("/api/kayit", json={"ad_soyad": "Ayşe Kaya", "eposta": eposta, "parola": "GucluParola1"})
    token = istemci.post("/api/giris", json={"eposta": eposta, "parola": "GucluParola1"}).get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


# ------------------------------------------------------------------ özet (hash) ve doğrulama

def test_sha1_onek_ve_sonek():
    onek, sonek = sizinti_kontrol.sha1_parcala(PAROLA)
    assert (onek, sonek) == (OZET[:5], OZET[5:])
    assert len(onek) == 5 and len(sonek) == 35


def test_turkce_karakterli_parola_utf8_ile_ozetlenir():
    onek, sonek = sizinti_kontrol.sha1_parcala("Şifre")
    assert onek + sonek == hashlib.sha1("Şifre".encode("utf-8")).hexdigest().upper()


def test_onek_dogrulama():
    assert sizinti_kontrol.onek_dogrula("a719c") == "A719C"
    for gecersiz in ("", "A719", "A719CC", "GGGGG", "A719C' OR 1=1", None):
        try:
            sizinti_kontrol.onek_dogrula(gecersiz)
            raise AssertionError(f"kabul edilmemeliydi: {gecersiz!r}")
        except SizintiHatasi as hata:
            assert hata.durum == 400


# ------------------------------------------------------------------ servis

def test_yalnizca_onek_gonderilir(app, sahte_hibp):
    with app.app_context():
        assert sizinti_kontrol.parola_sizinti_sayisi(PAROLA) == 251682
    assert len(sahte_hibp.istekler) == 1
    url = sahte_hibp.istekler[0]
    assert url.endswith("/range/" + OZET[:5])
    assert OZET[5:] not in url and PAROLA not in url  # sonek ve parola dışarı çıkmaz


def test_sizintida_olmayan_parola_sifir(app, sahte_hibp):
    with app.app_context():
        assert sizinti_kontrol.parola_sizinti_sayisi("bu-parola-hic-sizmadi-9f3k") == 0


def test_dolgu_satirlari_ve_bozuk_satirlar_atilir():
    metin = "0" * 35 + ":0\r\n" + "A" * 35 + ":12\r\nbozuk satır\r\n\r\n" + "b" * 35 + ":3"
    assert sizinti_kontrol._yaniti_ayristir(metin) == {"A" * 35: 12, "B" * 35: 3}


def test_ayni_onek_onbellekten_gelir(app, sahte_hibp):
    with app.app_context():
        sizinti_kontrol.onek_sorgula(OZET[:5])
        sizinti_kontrol.onek_sorgula(OZET[:5].lower())
    assert len(sahte_hibp.istekler) == 1


def test_zaman_asimi_504(app, monkeypatch):
    def yavas(*_a, **_k):
        raise requests.Timeout()
    monkeypatch.setattr(sizinti_kontrol, "_http_getir", yavas)
    with app.app_context():
        try:
            sizinti_kontrol.onek_sorgula("A719C")
            raise AssertionError("hata bekleniyordu")
        except SizintiHatasi as hata:
            assert hata.durum == 504


def test_baglanti_hatasi_503(app):
    # conftest varsayılanı: ağ kapalı
    with app.app_context():
        try:
            sizinti_kontrol.onek_sorgula("A719C")
            raise AssertionError("hata bekleniyordu")
        except SizintiHatasi as hata:
            assert hata.durum == 503


def test_hibp_hiz_siniri_ve_beklenmeyen_yanit(app, monkeypatch):
    for durum, beklenen in ((429, 503), (500, 502), (404, 502)):
        monkeypatch.setattr(sizinti_kontrol, "_http_getir", lambda *_a, d=durum, **_k: SahteYanit("", d))
        sizinti_kontrol.onbellek.temizle()
        with app.app_context():
            try:
                sizinti_kontrol.onek_sorgula("A719C")
                raise AssertionError("hata bekleniyordu")
            except SizintiHatasi as hata:
                assert hata.durum == beklenen, durum


def test_hatali_yanit_onbellege_alinmaz(app, monkeypatch, sahte_hibp):
    sahte_hibp.durum = 500
    with app.app_context():
        try:
            sizinti_kontrol.onek_sorgula("A719C")
        except SizintiHatasi:
            pass
        sahte_hibp.durum = 200
        assert sizinti_kontrol.onek_sorgula("A719C")  # ikinci denemede gerçekten sorgulanır
    assert len(sahte_hibp.istekler) == 2


def test_onbellek_suresi_ve_boyutu(monkeypatch):
    zaman = [100.0]
    monkeypatch.setattr(sizinti_kontrol.time, "monotonic", lambda: zaman[0])
    ob = OnBellek(sure_saniye=10, en_fazla=2)
    ob.koy("A", 1)
    ob.koy("B", 2)
    ob.koy("C", 3)                 # en eski (A) atılır
    assert ob.al("A") is None and ob.al("C") == 3
    zaman[0] += 11
    assert ob.al("C") is None      # süresi doldu


def test_hiz_siniri_kayan_pencere(monkeypatch):
    zaman = [0.0]
    monkeypatch.setattr(sizinti_kontrol.time, "monotonic", lambda: zaman[0])
    hs = HizSiniri(sinir=3, pencere=60)
    assert all(hs.izin_ver("1.2.3.4") for _ in range(3))
    assert hs.izin_ver("1.2.3.4") is False
    assert hs.izin_ver("5.6.7.8") is True   # başka IP etkilenmez
    zaman[0] = 61
    assert hs.izin_ver("1.2.3.4") is True   # pencere kaydı


# ------------------------------------------------------------------ iş kuralı

def test_sizinti_kurali_skoru_sinirlar():
    sonuc = parola_analiz.analiz_et("Gece7-Masa!Limon-Tren")
    assert sonuc["guc_seviyesi"] == "guclu"
    parola_analiz.sizinti_kuralini_uygula(sonuc, 3)
    assert sonuc["guc_skoru"] <= 10 and sonuc["guc_seviyesi"] == "zayif"
    assert sonuc["kirilma_suresi"] == "anında" and "sizinti" in sonuc["bulgular"]
    assert parola_analiz.oneri_kodlari_sec(sonuc)[0] == "SIZINTI_DEGISTIR"


def test_sizinti_yoksa_skor_degismez():
    sonuc = parola_analiz.analiz_et("Gece7-Masa!Limon-Tren")
    skor = sonuc["guc_skoru"]
    parola_analiz.sizinti_kuralini_uygula(sonuc, 0)
    assert sonuc["guc_skoru"] == skor and "sizinti" not in sonuc["bulgular"]


# ------------------------------------------------------------------ API: /api/sizinti/<onek>

def test_onek_uc_noktasi(istemci, sahte_hibp):
    yanit = istemci.get("/api/sizinti/" + OZET[:5])
    assert yanit.status_code == 200
    veri = yanit.get_json()
    assert veri["onek"] == OZET[:5]
    assert veri["sonekler"][OZET[5:]] == 251682
    assert "0" * 35 not in veri["sonekler"]  # dolgu satırı tarayıcıya gitmez


def test_onek_uc_noktasi_gecersiz_onek_400(istemci, sahte_hibp):
    for yol in ("/api/sizinti/abc", "/api/sizinti/" + OZET, "/api/sizinti/ZZZZZ"):
        assert istemci.get(yol).status_code == 400, yol
    assert sahte_hibp.istekler == []  # geçersiz istek dışarı hiç gitmez


def test_onek_uc_noktasi_servis_yoksa_503(istemci):
    yanit = istemci.get("/api/sizinti/A719C")
    assert yanit.status_code == 503 and "ulaşılamıyor" in yanit.get_json()["hata"]


def test_onek_uc_noktasi_hiz_siniri_429(app, istemci, sahte_hibp):
    app.config["SIZINTI_DAKIKA_SINIRI"] = 2
    assert istemci.get("/api/sizinti/A719C").status_code == 200
    assert istemci.get("/api/sizinti/A719D").status_code == 200
    assert istemci.get("/api/sizinti/A719E").status_code == 429


# ------------------------------------------------------------------ API: analiz entegrasyonu

def test_analizde_sizinti_kontrolu(istemci, sahte_hibp):
    yanit = istemci.post("/api/analiz", json={"parola": PAROLA, "sizinti_kontrol": True})
    veri = yanit.get_json()
    assert veri["sizinti"] == {"durum": "sizmis", "sayi": 251682}
    assert veri["guc_skoru"] <= 10
    assert veri["oneriler"][0]["kod"] == "SIZINTI_DEGISTIR"
    assert veri["oneriler"][0]["rehber_slug"] == "veri-sizintilari"
    assert PAROLA not in yanit.get_data(as_text=True)


def test_analizde_temiz_parola(istemci, sahte_hibp):
    veri = istemci.post("/api/analiz", json={"parola": "Kedi-Bulut-Merdiven-7", "sizinti_kontrol": True}).get_json()
    assert veri["sizinti"] == {"durum": "temiz", "sayi": 0}


def test_sizinti_istenmezse_dis_servise_gidilmez(istemci, sahte_hibp):
    veri = istemci.post("/api/analiz", json={"parola": PAROLA}).get_json()
    assert veri["sizinti"] == {"durum": "yapilmadi"}
    assert sahte_hibp.istekler == []


def test_servis_yoksa_analiz_yine_calisir(istemci):
    yanit = istemci.post("/api/analiz", json={"parola": PAROLA, "sizinti_kontrol": True})
    assert yanit.status_code == 200
    veri = yanit.get_json()
    assert veri["sizinti"]["durum"] == "hata" and veri["sizinti"]["hata"]
    assert veri["guc_skoru"] > 0  # analiz sonucu yine geldi


def test_sizinti_sonucu_kaydedilir(istemci, con, sahte_hibp):
    h = _bearer(istemci)
    veri = istemci.post("/api/analiz", headers=h,
                        json={"parola": PAROLA, "kaydet": True, "sizinti_kontrol": True}).get_json()
    kayit = con.execute("SELECT sizinti_sayisi, sizinti_durumu FROM analiz_kaydi WHERE id = ?",
                        (veri["analiz_id"],)).fetchone()
    assert (kayit["sizinti_sayisi"], kayit["sizinti_durumu"]) == (251682, "sizmis")
    gecmis = istemci.get("/api/analizler", headers=h).get_json()
    assert gecmis[0]["sizinti_durumu"] == "sizmis"


def test_kontrol_edilemeyen_sizinti_hata_olarak_kaydedilir(istemci, con):
    h = _bearer(istemci)
    veri = istemci.post("/api/analiz", headers=h,
                        json={"parola": PAROLA, "kaydet": True, "sizinti_kontrol": True}).get_json()
    durum = con.execute("SELECT sizinti_durumu FROM analiz_kaydi WHERE id = ?", (veri["analiz_id"],)).fetchone()[0]
    assert durum == "hata"


def test_migration_durum_kisiti(con):
    import sqlite3
    kid = con.execute("INSERT INTO kullanici (ad_soyad, eposta, sifre_hash) VALUES ('Ad Soyad', 'a@b.co', 'x')").lastrowid
    try:
        con.execute("""INSERT INTO analiz_kaydi (kullanici_id, uzunluk, guc_skoru, guc_seviyesi, sizinti_durumu)
                       VALUES (?, 8, 50, 'orta', 'belki')""", (kid,))
        raise AssertionError("CHECK kısıtı çalışmadı")
    except sqlite3.IntegrityError:
        pass
