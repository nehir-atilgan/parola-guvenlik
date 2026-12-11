"""Quiz soru bankası yönetimi: yalnızca yönetici soru ekleyip kaldırabilir."""
import pytest

from app.veri.repolar import kullanici_repo, quiz_repo

PAROLA = "GucluParola1"
URL = "/api/yonetici/quiz/sorular"


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


def _hesap(istemci, eposta):
    istemci.post("/api/kayit", json={"ad_soyad": "Test Kişi", "eposta": eposta, "parola": PAROLA})
    return istemci.post("/api/giris", json={"eposta": eposta, "parola": PAROLA}).get_json()["token"]


@pytest.fixture
def kullanici_token(istemci):
    return _hesap(istemci, "kullanici@ornek.test")


@pytest.fixture
def yonetici_token(istemci, con):
    istemci.post("/api/kayit", json={"ad_soyad": "Yönetici", "eposta": "admin@ornek.test", "parola": PAROLA})
    kullanici_repo.rol_ata(con, kullanici_repo.eposta_ile_getir(con, "admin@ornek.test")["id"], "yonetici")
    return istemci.post("/api/giris", json={"eposta": "admin@ornek.test", "parola": PAROLA}).get_json()["token"]


def _yeni_soru(**degisen):
    veri = {
        "konu_id": 1,
        "metin": "Parola yöneticisi kullanmanın en büyük faydası nedir?",
        "aciklama": "Parola yöneticisi her site için benzersiz ve güçlü parola üretip saklar.",
        "secenekler": ["Her siteye benzersiz parola", "Parolayı hatırlamak gerekmez ama hep aynı parola",
                       "İnternet hızını artırır", "Virüsleri siler"],
        "dogru_index": 0,
    }
    veri.update(degisen)
    return veri


# ------------------------------------------------------------------ yetki

@pytest.mark.parametrize("yontem,yol", [
    ("get", URL), ("post", URL), ("delete", URL + "/1"), ("post", URL + "/1/etkinlestir"),
])
def test_kullanici_soru_bankasini_yonetemez(istemci, kullanici_token, con, yontem, yol):
    once = con.execute("SELECT COUNT(*), SUM(aktif) FROM quiz_soru").fetchone()
    yanit = getattr(istemci, yontem)(yol, json=_yeni_soru(), headers=_bearer(kullanici_token))
    assert yanit.status_code == 403
    assert tuple(con.execute("SELECT COUNT(*), SUM(aktif) FROM quiz_soru").fetchone()) == tuple(once)


def test_giris_yapmadan_soru_eklenemez(istemci):
    assert istemci.post(URL, json=_yeni_soru()).status_code == 401
    assert istemci.delete(URL + "/1").status_code == 401


# ------------------------------------------------------------------ listeleme ve ekleme

def test_yonetici_tum_sorulari_dogru_cevaplariyla_gorur(istemci, yonetici_token):
    veri = istemci.get(URL, headers=_bearer(yonetici_token)).get_json()
    assert len(veri["sorular"]) == 21 and len(veri["konular"]) == 7
    assert all(sum(s["dogru"] for s in soru["secenekler"]) == 1 for soru in veri["sorular"])


def test_yonetici_soru_ekler_ve_soru_quizde_cikabilir(istemci, yonetici_token, con):
    yanit = istemci.post(URL, json=_yeni_soru(), headers=_bearer(yonetici_token))
    assert yanit.status_code == 201
    soru = yanit.get_json()
    assert soru["aktif"] and len(soru["secenekler"]) == 4
    assert [s["dogru"] for s in soru["secenekler"]] == [True, False, False, False]
    assert soru["id"] in {r["id"] for r in quiz_repo.aktif_sorular(con)}


@pytest.mark.parametrize("degisen,parca", [
    ({"metin": "kısa"}, "Soru metni"),
    ({"aciklama": ""}, "Açıklama"),
    ({"secenekler": ["a", "b", "c"]}, "4 seçenek"),
    ({"secenekler": ["Aynı", "aynı", "c", "d"]}, "farklı"),
    ({"dogru_index": 4}, "Doğru cevabı"),
    ({"dogru_index": True}, "Doğru cevabı"),
    ({"konu_id": 999}, "konusu bulunamadı"),
])
def test_gecersiz_soru_reddedilir(istemci, yonetici_token, con, degisen, parca):
    yanit = istemci.post(URL, json=_yeni_soru(**degisen), headers=_bearer(yonetici_token))
    assert yanit.status_code == 400 and parca in yanit.get_json()["hata"]
    assert con.execute("SELECT COUNT(*) FROM quiz_soru").fetchone()[0] == 21


def test_ayni_metinde_soru_eklenemez(istemci, yonetici_token):
    istemci.post(URL, json=_yeni_soru(), headers=_bearer(yonetici_token))
    assert istemci.post(URL, json=_yeni_soru(), headers=_bearer(yonetici_token)).status_code == 409


# ------------------------------------------------------------------ kaldırma

def test_kullanilmamis_soru_tamamen_silinir(istemci, yonetici_token, con):
    soru_id = istemci.post(URL, json=_yeni_soru(), headers=_bearer(yonetici_token)).get_json()["id"]
    yanit = istemci.delete(f"{URL}/{soru_id}", headers=_bearer(yonetici_token))
    assert yanit.get_json()["islem"] == "silindi"
    assert quiz_repo.soru_getir(con, soru_id) is None
    assert con.execute("SELECT COUNT(*) FROM quiz_secenek WHERE soru_id = ?", (soru_id,)).fetchone()[0] == 0


def test_quizde_cikmis_soru_pasif_yapilir_ve_gecmis_bozulmaz(istemci, yonetici_token, kullanici_token, con):
    deneme = istemci.post("/api/quiz/baslat", headers=_bearer(kullanici_token)).get_json()
    soru_id = deneme["sorular"][0]["soru_id"]

    yanit = istemci.delete(f"{URL}/{soru_id}", headers=_bearer(yonetici_token))
    assert yanit.status_code == 200 and yanit.get_json()["islem"] == "pasif"
    assert quiz_repo.soru_getir(con, soru_id)["aktif"] == 0
    assert soru_id not in {r["id"] for r in quiz_repo.aktif_sorular(con)}

    # Devam eden deneme etkilenmez: soru hâlâ görünür ve gönderilebilir.
    acik = istemci.get(f"/api/quiz/{deneme['deneme_id']}", headers=_bearer(kullanici_token)).get_json()
    assert soru_id in {s["soru_id"] for s in acik["sorular"]}
    cevaplar = {str(s["soru_id"]): s["secenekler"][0]["id"] for s in acik["sorular"]}
    sonuc = istemci.post(f"/api/quiz/{deneme['deneme_id']}/gonder", json={"cevaplar": cevaplar},
                         headers=_bearer(kullanici_token))
    assert sonuc.status_code == 200 and len(sonuc.get_json()["sorular"]) == 10

    # Geri alınabilir.
    geri = istemci.post(f"{URL}/{soru_id}/etkinlestir", headers=_bearer(yonetici_token)).get_json()
    assert geri["aktif"] is True


def test_konunun_son_aktif_sorusu_kaldirilamaz(istemci, yonetici_token, con):
    idler = [r["id"] for r in con.execute("SELECT id FROM quiz_soru WHERE konu_id = 1 ORDER BY id")]
    assert istemci.delete(f"{URL}/{idler[0]}", headers=_bearer(yonetici_token)).status_code == 200
    assert istemci.delete(f"{URL}/{idler[1]}", headers=_bearer(yonetici_token)).status_code == 200
    yanit = istemci.delete(f"{URL}/{idler[2]}", headers=_bearer(yonetici_token))
    assert yanit.status_code == 409 and "son aktif" in yanit.get_json()["hata"]


def test_aktif_soru_sayisi_quiz_icin_gerekenin_altina_dusmez(istemci, yonetici_token, con):
    # Her konuda 1 soru kalacak şekilde 21 → 7'ye inmeye çalış: 10'da durmalı.
    silinen = 0
    for r in con.execute("SELECT id, konu_id FROM quiz_soru ORDER BY id").fetchall():
        yanit = istemci.delete(f"{URL}/{r['id']}", headers=_bearer(yonetici_token))
        silinen += yanit.status_code == 200
    assert quiz_repo.aktif_soru_sayisi(con) == 10 and silinen == 11


def test_olmayan_soru_404(istemci, yonetici_token):
    assert istemci.delete(f"{URL}/9999", headers=_bearer(yonetici_token)).status_code == 404
