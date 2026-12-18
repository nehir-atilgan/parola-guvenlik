"""Yapay Zekâ Bileşeni — Kişisel Güvenlik Önerisi testleri (Hafta 10).
Gerçek yapay zekâ servisine hiç bağlanılmaz; `sahte_llm` fikstürü kullanılır."""
import json

import pytest
import requests

from app.servisler import oneri_servisi
from app.servisler.oneri_servisi import CiktiHatasi, OneriHatasi
from tests.conftest import IYI_ALISKANLIK, KOTU_ALISKANLIK


def _kullanici_id(con, eposta="ayse@ornek.test"):
    return con.execute("SELECT id FROM kullanici WHERE eposta = ?", (eposta,)).fetchone()[0]


# ------------------------------------------------------------------ alışkanlık formu

def test_aliskanlik_bos_baslar_ve_kaydedilir(istemci, oturum_ac):
    h = oturum_ac()
    assert istemci.get("/api/aliskanlik", headers=h).get_json() is None
    yanit = istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    assert yanit.status_code == 200
    assert {k: yanit.get_json()[k] for k in KOTU_ALISKANLIK} == KOTU_ALISKANLIK


def test_aliskanlik_guncellenir_ikinci_satir_olusmaz(istemci, oturum_ac, con):
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    istemci.put("/api/aliskanlik", headers=h, json=IYI_ALISKANLIK)
    assert con.execute("SELECT COUNT(*) FROM aliskanlik").fetchone()[0] == 1
    assert istemci.get("/api/aliskanlik", headers=h).get_json()["iki_faktor"] == "hepsi"


@pytest.mark.parametrize("bozuk", [
    {**IYI_ALISKANLIK, "iki_faktor": "belki"},
    {**IYI_ALISKANLIK, "parola_yoneticisi": "evet"},
    {k: v for k, v in IYI_ALISKANLIK.items() if k != "tekrar_kullanim"},
    None,
])
def test_aliskanlik_dogrulama(istemci, oturum_ac, bozuk):
    yanit = istemci.put("/api/aliskanlik", headers=oturum_ac(), json=bozuk)
    assert yanit.status_code == 400 and yanit.get_json()["hata"]


def test_aliskanlik_giris_gerektirir(istemci):
    assert istemci.get("/api/aliskanlik").status_code == 401
    assert istemci.put("/api/aliskanlik", json=IYI_ALISKANLIK).status_code == 401
    assert istemci.post("/api/oneri/kisisel").status_code == 401


# ------------------------------------------------------------------ kurallar (adaylar)

def test_kotu_aliskanliklar_dogru_adaylari_uretir():
    profil = {"aliskanlik": dict(KOTU_ALISKANLIK), "parola_analizleri": None, "farkindalik_quizi": None}
    kodlar = [a["kod"] for a in oneri_servisi.aday_oneriler(profil)]
    assert kodlar == ["TEKRAR_KULLANMA", "PAROLA_YONETICI", "IKI_FAKTOR", "PAROLA_PAYLASMA", "SIZINTI_DEGISTIR"]


def test_sizinti_her_zaman_ilk_oncelik():
    profil = {"aliskanlik": dict(KOTU_ALISKANLIK), "farkindalik_quizi": None,
              "parola_analizleri": {"sizintida_gorulen": 2, "sizinti_kontrol_edilen": 3,
                                    "ortalama_guc_skoru": 40, "12_karakterden_kisa_orani": 80}}
    adaylar = oneri_servisi.aday_oneriler(profil)
    assert adaylar[0]["kod"] == "SIZINTI_DEGISTIR" and len(adaylar) == 5


def test_iyi_aliskanliklarda_oneri_yok():
    profil = {"aliskanlik": dict(IYI_ALISKANLIK), "parola_analizleri": None, "farkindalik_quizi": None}
    assert oneri_servisi.aday_oneriler(profil) == []


def test_zorlanilan_konu_rehbere_baglanir():
    profil = {"aliskanlik": None, "parola_analizleri": None,
              "farkindalik_quizi": {"cozulen_quiz_sayisi": 1, "ortalama_puan": 40,
                                    "zorlanilan_konular": [{"konu": "Oltalama", "slug": "oltalama", "basari_yuzde": 0}]}}
    aday = oneri_servisi.aday_oneriler(profil)[0]
    assert aday == {"kod": "FARKINDALIK_TEKRAR", "rehber_slug": "oltalama",
                    "gerekce": "Quizde en çok 'Oltalama' konusunda zorlanmış (başarı %0)."}


# ------------------------------------------------------------------ gizlilik: istem kişisel veri içermez

def test_istem_kisisel_veri_icermez(istemci, oturum_ac, sahte_llm):
    h = oturum_ac(eposta="zeynep.yildiz@ornek.test", ad_soyad="Zeynep Yıldız")
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    istemci.post("/api/analiz", headers=h, json={"parola": "Zeynep2001!", "kaydet": True})
    assert istemci.post("/api/oneri/kisisel", headers=h).status_code == 201

    istem = sahte_llm.istemler[0]
    for gizli in ("Zeynep", "Yıldız", "zeynep", "ornek.test", "@", "Zeynep2001!", "2001"):
        assert gizli not in istem, gizli
    assert "ortalama_guc_skoru" in istem  # ama anonim istatistik var


# ------------------------------------------------------------------ çıktı doğrulama

ADAYLAR = [{"kod": "IKI_FAKTOR", "gerekce": "x", "rehber_slug": None},
           {"kod": "PAROLA_YONETICI", "gerekce": "y", "rehber_slug": None}]
GECERLI = "İki adımlı doğrulama hesabınızı parolanız çalınsa bile korur."


def test_gecerli_cikti_ve_json_citi():
    ham = "İşte yanıt:\n```json\n" + json.dumps({"ozet": "Kısa ve yeterince uzun bir özet metni.", "maddeler": [
        {"kod": "IKI_FAKTOR", "aciklama": GECERLI}]}) + "\n```"
    sonuc = oneri_servisi.ciktiyi_dogrula(ham, ADAYLAR)
    assert sonuc["aciklamalar"] == {"IKI_FAKTOR": GECERLI}


@pytest.mark.parametrize("ham", [
    "JSON yok, düz metin",
    "{bozuk json",
    json.dumps({"ozet": "Yeterince uzun bir özet metni.", "maddeler": "liste değil"}),
    json.dumps({"ozet": "kısa", "maddeler": [{"kod": "IKI_FAKTOR", "aciklama": GECERLI}]}),
    json.dumps({"ozet": "Yeterince uzun bir özet metni.", "maddeler": [{"kod": "UYDURMA_KOD", "aciklama": GECERLI}]}),
    json.dumps({"ozet": "Ayrıntılar için https://kotu.site adresine gidin lütfen.", "maddeler": []}),
])
def test_gecersiz_ciktilar_reddedilir(ham):
    with pytest.raises(CiktiHatasi):
        oneri_servisi.ciktiyi_dogrula(ham, ADAYLAR)


def test_gecersiz_madde_atilir_gecerli_olan_kalir():
    ham = json.dumps({"ozet": "Yeterince uzun bir özet metni.", "maddeler": [
        {"kod": "IKI_FAKTOR", "aciklama": "<script>alert(1)</script> zararlı içerik denemesi"},
        {"kod": "PAROLA_YONETICI", "aciklama": GECERLI},
        {"kod": "PAROLA_YONETICI", "aciklama": "Aynı kod ikinci kez gelirse yok sayılmalıdır."},
    ]})
    assert oneri_servisi.ciktiyi_dogrula(ham, ADAYLAR)["aciklamalar"] == {"PAROLA_YONETICI": GECERLI}


# ------------------------------------------------------------------ uçtan uca üretim

def test_yapay_zeka_ile_oneri(istemci, oturum_ac, sahte_llm, con):
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    veri = istemci.post("/api/oneri/kisisel", headers=h).get_json()
    assert veri["kaynak"] == "yapay_zeka" and veri["model"]
    assert "yapay zekâ" in veri["seffaflik"]
    assert [m["kod"] for m in veri["maddeler"]][0] == "TEKRAR_KULLANMA"
    assert all(m["aciklama"].startswith("Sizin verilerinize") for m in veri["maddeler"])
    assert veri["maddeler"][0]["rehber_slug"] == "tekrar-kullanim"
    gunluk = con.execute("SELECT durum, istem FROM ai_gunluk").fetchone()
    assert gunluk["durum"] == "basarili" and "PROFİL" in gunluk["istem"]
    assert istemci.get("/api/oneri/kisisel", headers=h).get_json()["id"] == veri["id"]


def test_anahtar_yoksa_kural_yontemi(istemci, oturum_ac, con):
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    veri = istemci.post("/api/oneri/kisisel", headers=h).get_json()
    assert veri["kaynak"] == "kural" and veri["model"] is None
    assert "yapay zekâ kullanılmadı" in veri["seffaflik"]
    assert len(veri["maddeler"]) == 5 and all(len(m["aciklama"]) > 20 for m in veri["maddeler"])
    assert con.execute("SELECT durum FROM ai_gunluk").fetchone()[0] == "atlandi"


@pytest.mark.parametrize("hata, beklenen_durum", [
    (requests.Timeout("zaman aşımı"), "hata"),
    (requests.HTTPError("401 yetkisiz"), "hata"),
])
def test_servis_hatasinda_yedek(istemci, oturum_ac, sahte_llm, con, hata, beklenen_durum):
    sahte_llm.hata = hata
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    yanit = istemci.post("/api/oneri/kisisel", headers=h)
    assert yanit.status_code == 201 and yanit.get_json()["kaynak"] == "kural"
    assert con.execute("SELECT durum FROM ai_gunluk").fetchone()[0] == beklenen_durum


def test_bos_veya_gecersiz_ciktida_yedek(istemci, oturum_ac, sahte_llm, con):
    sahte_llm.yanit = ""  # boş çıktı
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    veri = istemci.post("/api/oneri/kisisel", headers=h).get_json()
    assert veri["kaynak"] == "kural"
    assert con.execute("SELECT durum FROM ai_gunluk").fetchone()[0] == "gecersiz_cikti"


def test_kismi_gecerli_ciktida_eksikler_kuralla_tamamlanir(istemci, oturum_ac, sahte_llm):
    sahte_llm.yanit = json.dumps({"ozet": "Yapay zekânın yazdığı kısa bir özet.", "maddeler": [
        {"kod": "IKI_FAKTOR", "aciklama": "Yapay zekânın yazdığı kişisel bir açıklama metni."}]})
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    maddeler = {m["kod"]: m["aciklama"] for m in istemci.post("/api/oneri/kisisel", headers=h).get_json()["maddeler"]}
    assert maddeler["IKI_FAKTOR"].startswith("Yapay zekânın")
    assert "parola yöneticisi" in maddeler["PAROLA_YONETICI"].lower()  # kural açıklaması


def test_veri_yoksa_oneri_uretilemez(istemci, oturum_ac):
    yanit = istemci.post("/api/oneri/kisisel", headers=oturum_ac())
    assert yanit.status_code == 400 and "alışkanlık" in yanit.get_json()["hata"]


def test_saatlik_sinir(istemci, oturum_ac, monkeypatch):
    monkeypatch.setattr(oneri_servisi, "SAATLIK_SINIR", 2)
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    assert istemci.post("/api/oneri/kisisel", headers=h).status_code == 201
    assert istemci.post("/api/oneri/kisisel", headers=h).status_code == 201
    assert istemci.post("/api/oneri/kisisel", headers=h).status_code == 429


def test_quiz_ve_analiz_verisi_profile_girer(istemci, oturum_ac, con):
    h = oturum_ac()
    istemci.post("/api/analiz", headers=h, json={"parola": "kisa1", "kaydet": True})
    deneme = istemci.post("/api/quiz/baslat", headers=h).get_json()
    yanlis = {}
    for soru in deneme["sorular"]:
        dogru = con.execute("SELECT id FROM quiz_secenek WHERE soru_id = ? AND dogru = 1", (soru["soru_id"],)).fetchone()[0]
        yanlis[str(soru["soru_id"])] = next(s["id"] for s in soru["secenekler"] if s["id"] != dogru)
    istemci.post(f"/api/quiz/{deneme['deneme_id']}/gonder", headers=h, json={"cevaplar": yanlis})

    profil = oneri_servisi.profil_olustur(con, _kullanici_id(con))
    assert profil["parola_analizleri"]["12_karakterden_kisa_orani"] == 100
    assert profil["farkindalik_quizi"]["ortalama_puan"] == 0
    assert len(profil["farkindalik_quizi"]["zorlanilan_konular"]) == 3
    kodlar = [a["kod"] for a in oneri_servisi.aday_oneriler(profil)]
    assert {"UZUNLUK_ARTIR", "FARKINDALIK_TEKRAR", "SIZINTI_KONTROL_ET"} <= set(kodlar)


def test_ai_gunlugu_kullaniciya_ve_yoneticiye(istemci, oturum_ac):
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    istemci.post("/api/oneri/kisisel", headers=h)
    assert len(istemci.get("/api/ai-gunluk", headers=h).get_json()) == 1
    assert istemci.get("/api/yonetici/ai-gunluk", headers=h).status_code == 403


def test_katalog_disi_kod_kaydedilemez(con):
    from app.veri.repolar import kisisel_oneri_repo
    kid = con.execute("INSERT INTO kullanici (ad_soyad, eposta, sifre_hash) VALUES ('Ad Soyad', 'a@b.co', 'x')").lastrowid
    con.commit()
    with pytest.raises(ValueError):
        kisisel_oneri_repo.kaydet(con, kid, "kural", None, "özet", [{"kod": "YOK_BOYLE", "aciklama": "x"}])
    assert con.execute("SELECT COUNT(*) FROM kisisel_oneri").fetchone()[0] == 0  # yarım kayıt kalmadı
