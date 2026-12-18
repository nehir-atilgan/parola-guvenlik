"""Hafta 13 — Sınır durumları, regresyon testleri ve kapsamı düşük kalan kodlar.

Regresyon testleri, docs/hata_listesi.md'deki hataların (H-xx) TEKRAR ORTAYA ÇIKMADIĞINI
denetler: hata düzeltildikten sonra yazılır, düzeltme geri alınırsa kırmızıya döner.
"""
import json

import pytest
import requests

from app import create_app
from app.config import TestConfig
from app.servisler import oneri_servisi, parola_analiz
from app.veri import baglanti_ac, ornek_veri
from tests.conftest import KOTU_ALISKANLIK


# ------------------------------------------------------------------ sınır durumları: parola analizi

@pytest.mark.parametrize("parola", [" ", "\t\n", "😀😀😀😀", "İıIi", "a" * 128, "Ş" * 64 + "1!" * 32])
def test_sira_disi_karakterlerde_analiz_cokmez(parola):
    sonuc = parola_analiz.analiz_et(parola)
    assert 0 <= sonuc["guc_skoru"] <= 100
    assert sonuc["guc_seviyesi"] in ("zayif", "orta", "guclu")


def test_tam_sinirda_128_karakter_kabul_129_red(istemci):
    assert istemci.post("/api/analiz", json={"parola": "x" * 128}).status_code == 200
    assert istemci.post("/api/analiz", json={"parola": "x" * 129}).status_code == 400


@pytest.mark.parametrize("govde", [None, {}, {"parola": 12345}, {"parola": None}, {"parola": ["a"]}, {"parola": ""}])
def test_bozuk_analiz_istekleri_400(istemci, govde):
    yanit = istemci.post("/api/analiz", json=govde) if govde is not None else istemci.post("/api/analiz", data="xx")
    assert yanit.status_code == 400 and yanit.get_json()["hata"]


def test_sizinti_kontrol_yalnizca_gercek_true_ile(istemci, sahte_hibp):
    for deger in ("true", 1, "evet", None):
        istemci.post("/api/analiz", json={"parola": "Parola123", "sizinti_kontrol": deger})
    assert sahte_hibp.istekler == []  # "true" metni veya 1 sayısı tetiklemez (tip kontrolü)


# ------------------------------------------------------------------ H-07: vekil sunucu arkasında hız sınırı

def test_vekil_arkasinda_her_ziyaretci_ayri_sayilir(tmp_path, sahte_hibp):
    app = create_app(TestConfig, VERITABANI=str(tmp_path / "v.db"), PROXY_ARKASINDA=True, SIZINTI_DAKIKA_SINIRI=1)
    istemci = app.test_client()
    bir = {"X-Forwarded-For": "203.0.113.1"}
    iki = {"X-Forwarded-For": "203.0.113.2"}
    assert istemci.get("/api/sizinti/A719C", headers=bir).status_code == 200
    assert istemci.get("/api/sizinti/A719C", headers=bir).status_code == 429
    assert istemci.get("/api/sizinti/A719C", headers=iki).status_code == 200  # başka ziyaretçi etkilenmez


def test_vekil_ayari_kapaliyken_baslik_yok_sayilir(app, istemci, sahte_hibp):
    """X-Forwarded-For sahte olabilir; vekil arkasında değilsek ona güvenilmez (sınır atlatılamaz)."""
    app.config["SIZINTI_DAKIKA_SINIRI"] = 1
    assert istemci.get("/api/sizinti/A719C", headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 200
    assert istemci.get("/api/sizinti/A719C", headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 429


# ------------------------------------------------------------------ H-08 / H-09: örnek veri

def test_ornek_veri_quiz_denemelerinde_cevapsiz_soru_yok(con):
    ornek_veri.yukle(con)
    bos = con.execute("""SELECT COUNT(*) FROM quiz_deneme_soru ds JOIN quiz_deneme d ON d.id = ds.deneme_id
                         WHERE d.sonuc_id IS NOT NULL AND ds.dogru_mu IS NULL""").fetchone()[0]
    assert bos == 0


def test_ornek_veri_skor_ve_rapor_verisi_uretir(con, monkeypatch):
    sonuc = ornek_veri.yukle(con)
    assert sonuc["skor_gecmisi"] == 15 and sonuc["aliskanlik"] >= 1
    demo = con.execute("SELECT id FROM kullanici WHERE eposta = 'kullanici@ornek.test'").fetchone()[0]
    gunler = [r[0] for r in con.execute("SELECT gun FROM skor_gecmisi WHERE kullanici_id = ? ORDER BY gun", (demo,))]
    assert len(gunler) == 15  # H-15: 14 geçmiş gün + bugün, hiçbiri üst üste yazılmadı
    assert gunler[-1] == con.execute("SELECT date('now')").fetchone()[0]
    # Not: eski kod yalnızca yerel tarih UTC'den farklıyken (Türkiye'de gece 00.00-03.00) hata
    # veriyordu; hata bu test o saatte çalıştırılırken bulundu.
    durumlar = {r[0] for r in con.execute("SELECT DISTINCT sizinti_durumu FROM analiz_kaydi")}
    assert {"temiz", "yapilmadi"} <= durumlar


def test_ortalamalar_tamsayi_doner(istemci, oturum_ac):
    """H-10: SQLite ROUND() ondalıklı sayı döndürür (39.0); rapor ve CSV'de tamsayı görünmeli."""
    h = oturum_ac()
    for parola in ("kisa1", "Orta-Parola-1"):
        istemci.post("/api/analiz", headers=h, json={"parola": parola, "kaydet": True})
    analiz = istemci.get("/api/rapor", headers=h).get_json()["analiz"]
    assert isinstance(analiz["ortalama"], int) and isinstance(analiz["rakam_orani"], int)


def test_csv_seviye_adlari_turkce(istemci, oturum_ac):
    """H-11: CSV'de 'zayif' gibi kodlar değil 'Zayıf' gibi okunabilir adlar olmalı."""
    h = oturum_ac()
    istemci.post("/api/analiz", headers=h, json={"parola": "kisa1", "kaydet": True})
    metin = istemci.get("/api/rapor/disari-aktar?bicim=csv", headers=h).get_data(as_text=True)
    assert "Zayıf;1" in metin and "zayif;" not in metin


# ------------------------------------------------------------------ yapay zekâ isteğinin biçimi (_llm_istek)

class _SahteHttpYanit:
    def __init__(self, veri):
        self._veri = veri

    def raise_for_status(self):
        pass

    def json(self):
        return self._veri


def test_anthropic_istegi_bicimi(app, monkeypatch):
    gonderilen = {}

    def sahte_post(url, timeout, headers, json):
        gonderilen.update(url=url, headers=headers, govde=json, timeout=timeout)
        return _SahteHttpYanit({"content": [{"type": "text", "text": '{"ozet": "a"}'}]})

    monkeypatch.setattr(oneri_servisi.requests, "post", sahte_post)
    app.config.update(LLM_API_KEY="gizli-anahtar", LLM_API_URL="https://api.anthropic.com/v1/messages", LLM_MODEL="m1")
    with app.app_context():
        assert oneri_servisi._llm_istek("İSTEM") == '{"ozet": "a"}'
    assert gonderilen["headers"]["x-api-key"] == "gizli-anahtar"
    assert gonderilen["govde"]["model"] == "m1" and gonderilen["govde"]["system"] == oneri_servisi.SISTEM_ISTEMI
    assert gonderilen["govde"]["messages"] == [{"role": "user", "content": "İSTEM"}]
    assert gonderilen["timeout"] == app.config["LLM_ZAMAN_ASIMI"]


def test_openai_uyumlu_istek_bicimi(app, monkeypatch):
    gonderilen = {}

    def sahte_post(url, timeout, headers, json):
        gonderilen.update(url=url, headers=headers, govde=json)
        return _SahteHttpYanit({"choices": [{"message": {"content": "YANIT"}}]})

    monkeypatch.setattr(oneri_servisi.requests, "post", sahte_post)
    app.config.update(LLM_API_KEY="k", LLM_API_URL="https://ornek-llm.test/v1/chat/completions", LLM_MODEL="m2")
    with app.app_context():
        assert oneri_servisi._llm_istek("İSTEM") == "YANIT"
    assert gonderilen["headers"]["Authorization"] == "Bearer k"
    assert gonderilen["govde"]["messages"][0]["role"] == "system"


def test_beklenmeyen_servis_yaniti_yedege_duser(istemci, oturum_ac, app, monkeypatch, con):
    """Servis 200 döndü ama içerik beklenen biçimde değil (KeyError) → kural yöntemi, uygulama çökmez."""
    monkeypatch.setattr(oneri_servisi.requests, "post", lambda *a, **k: _SahteHttpYanit({"beklenmeyen": True}))
    app.config.update(LLM_API_KEY="k", LLM_API_URL="https://ornek-llm.test/v1/chat/completions")
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    yanit = istemci.post("/api/oneri/kisisel", headers=h)
    assert yanit.status_code == 201 and yanit.get_json()["kaynak"] == "kural"
    assert con.execute("SELECT durum FROM ai_gunluk").fetchone()[0] == "hata"


def test_api_anahtari_yanitlarda_ve_gunlukte_gorunmez(istemci, oturum_ac, app, monkeypatch, con):
    def hata_veren(*_a, **_k):
        raise requests.HTTPError("401 Client Error: Unauthorized")
    monkeypatch.setattr(oneri_servisi.requests, "post", hata_veren)
    app.config["LLM_API_KEY"] = "sk-COK-GIZLI-ANAHTAR"
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    yanit = istemci.post("/api/oneri/kisisel", headers=h)
    gunluk = json.dumps([dict(r) for r in con.execute("SELECT * FROM ai_gunluk")], ensure_ascii=False)
    assert "COK-GIZLI" not in yanit.get_data(as_text=True) and "COK-GIZLI" not in gunluk


# ------------------------------------------------------------------ yetkilendirme: yeni uç noktalar

@pytest.mark.parametrize("yontem, yol", [
    ("get", "/api/skor"), ("get", "/api/skor/gecmis"), ("get", "/api/bildirimler"), ("get", "/api/rapor"),
    ("get", "/api/aliskanlik"), ("put", "/api/aliskanlik"), ("get", "/api/oneri/kisisel"),
    ("post", "/api/oneri/kisisel"), ("get", "/api/ai-gunluk"), ("get", "/api/yonetici/ai-gunluk"),
])
def test_yeni_uc_noktalar_giris_ister(istemci, yontem, yol):
    assert getattr(istemci, yontem)(yol).status_code == 401


def test_kullanici_baskasinin_onerisini_goremez(istemci, oturum_ac):
    h1 = oturum_ac("bir@ornek.test")
    istemci.put("/api/aliskanlik", headers=h1, json=KOTU_ALISKANLIK)
    istemci.post("/api/oneri/kisisel", headers=h1)
    h2 = oturum_ac("iki@ornek.test")
    assert istemci.get("/api/oneri/kisisel", headers=h2).get_json() is None
    assert istemci.get("/api/ai-gunluk", headers=h2).get_json() == []


def test_yonetici_ai_gunlugunu_gorur(istemci, con):
    ornek_veri.yukle(con)
    token = istemci.post("/api/giris", json={"eposta": "yonetici@ornek.test", "parola": "Yonetici123"}).get_json()["token"]
    assert istemci.get("/api/yonetici/ai-gunluk", headers={"Authorization": f"Bearer {token}"}).status_code == 200


# ------------------------------------------------------------------ kullanıcı silinince ilişkili kayıtlar

def test_kullanici_silinince_yeni_tablolar_da_temizlenir(istemci, oturum_ac, con):
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    istemci.post("/api/analiz", headers=h, json={"parola": "kisa1", "kaydet": True})
    istemci.post("/api/oneri/kisisel", headers=h)
    istemci.get("/api/skor", headers=h)
    con.execute("DELETE FROM kullanici")
    con.commit()
    for tablo in ("aliskanlik", "kisisel_oneri", "kisisel_oneri_madde", "ai_gunluk", "skor_gecmisi", "analiz_kaydi"):
        assert con.execute(f"SELECT COUNT(*) FROM {tablo}").fetchone()[0] == 0, tablo


# ------------------------------------------------------------------ terminal komutları (CLI)

def test_cli_komutlari(app, con):
    calistir = app.test_cli_runner()
    sonuc = calistir.invoke(args=["ornek-veri"])
    assert "yuklendi" in sonuc.output
    durum = calistir.invoke(args=["db-durum"]).output
    assert "009_guvenlik_skoru.sql" in durum and "skor_gecmisi" in durum
    assert "artık yönetici" in calistir.invoke(args=["yonetici-yap", "test1@ornek.test"]).output
    assert "kayıtlı kullanıcı yok" in calistir.invoke(args=["yonetici-yap", "yok@ornek.test"]).output


def test_migrationlar_ikinci_kez_uygulanmaz(tmp_path):
    from app.veri import migrator
    yol = str(tmp_path / "m.db")
    create_app(TestConfig, VERITABANI=yol)
    con = baglanti_ac(yol)
    assert migrator.uygula(con) == []
    con.close()
