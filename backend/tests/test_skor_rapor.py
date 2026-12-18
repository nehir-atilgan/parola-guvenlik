"""Kişisel Güvenlik Skoru (Hafta 11) ve Farkındalık Raporu (Hafta 12) testleri."""
import csv
import io
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.servisler import rapor_servisi, skor_servisi
from app.veri.repolar import skor_repo
from tests.conftest import IYI_ALISKANLIK, KOTU_ALISKANLIK


def _kid(con, eposta="ayse@ornek.test"):
    return con.execute("SELECT id FROM kullanici WHERE eposta = ?", (eposta,)).fetchone()[0]


def _quiz_coz(istemci, con, h, dogru_adet):
    deneme = istemci.post("/api/quiz/baslat", headers=h).get_json()
    cevaplar = {}
    for i, soru in enumerate(deneme["sorular"]):
        dogru = con.execute("SELECT id FROM quiz_secenek WHERE soru_id = ? AND dogru = 1", (soru["soru_id"],)).fetchone()[0]
        cevaplar[str(soru["soru_id"])] = dogru if i < dogru_adet else next(s["id"] for s in soru["secenekler"] if s["id"] != dogru)
    return istemci.post(f"/api/quiz/{deneme['deneme_id']}/gonder", headers=h, json={"cevaplar": cevaplar}).get_json()


# ------------------------------------------------------------------ saf hesap (birim testleri)

def test_tum_bilesenler_agirlikli_ortalama():
    toplam, kurallar = skor_servisi.skor_hesapla({"parola": 80, "sizinti": 100, "farkindalik": 60, "aliskanlik": 40})
    assert toplam == round((35 * 80 + 20 * 100 + 20 * 60 + 25 * 40) / 100) == 70
    assert kurallar == []


def test_eksik_bilesen_agirligi_oranlanir():
    toplam, kurallar = skor_servisi.skor_hesapla({"parola": 80, "aliskanlik": 40})
    assert toplam == round((35 * 80 + 25 * 40) / 60) == 63
    assert "oranlandı" in kurallar[0]


def test_tek_bilesenle_skor_yok():
    assert skor_servisi.skor_hesapla({"parola": 100}) == (None, [])
    assert skor_servisi.skor_hesapla({}) == (None, [])


def test_sizinti_kurali_49_ile_sinirlar():
    toplam, kurallar = skor_servisi.skor_hesapla({"parola": 100, "sizinti": 80, "farkindalik": 100, "aliskanlik": 100},
                                                  sizmis_var=True)
    assert toplam == 49 and skor_servisi.seviye_belirle(toplam) == "riskli"
    assert any("Sızmış" in k for k in kurallar)


def test_iki_faktor_kurali_74_ile_sinirlar():
    toplam, _ = skor_servisi.skor_hesapla({"parola": 100, "aliskanlik": 100}, iki_faktor_yok=True)
    assert toplam == 74 and skor_servisi.seviye_belirle(toplam) == "gelismeli"


@pytest.mark.parametrize("skor, seviye", [(0, "riskli"), (49, "riskli"), (50, "gelismeli"), (74, "gelismeli"),
                                          (75, "iyi"), (100, "iyi"), (None, None)])
def test_seviye_sinirlari(skor, seviye):
    assert skor_servisi.seviye_belirle(skor) == seviye


def test_aliskanlik_puani():
    assert skor_servisi.aliskanlik_puani(IYI_ALISKANLIK)[0] == 100
    assert skor_servisi.aliskanlik_puani(KOTU_ALISKANLIK)[0] == 0
    karma = {**IYI_ALISKANLIK, "iki_faktor": "bazilari", "tekrar_kullanim": "bazen"}
    assert skor_servisi.aliskanlik_puani(karma)[0] == 15 + 25 + 10 + 10 + 10
    assert skor_servisi.aliskanlik_puani(None) == (None, [])


# ------------------------------------------------------------------ API: skor

def test_veri_yokken_skor_eksik(istemci, oturum_ac):
    veri = istemci.get("/api/skor", headers=oturum_ac()).get_json()
    assert veri["toplam"] is None and veri["eksik_veri"] is True
    assert all(b["tamamla"] for b in veri["bilesenler"])


def test_skor_gercek_veriden_hesaplanir(istemci, oturum_ac, con, sahte_hibp):
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=IYI_ALISKANLIK)
    analiz = istemci.post("/api/analiz", headers=h, json={"parola": "Gece7-Masa!Limon-Tren", "kaydet": True,
                                                           "sizinti_kontrol": True}).get_json()
    _quiz_coz(istemci, con, h, 8)
    veri = istemci.get("/api/skor", headers=h).get_json()
    puan = {b["kod"]: b["puan"] for b in veri["bilesenler"]}
    assert puan == {"parola": analiz["guc_skoru"], "sizinti": 100, "farkindalik": 80, "aliskanlik": 100}
    assert veri["toplam"] == round((35 * analiz["guc_skoru"] + 2000 + 1600 + 2500) / 100)
    assert veri["seviye"] == "iyi"


def test_sizmis_parola_skoru_dusurur(istemci, oturum_ac, sahte_hibp):
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=IYI_ALISKANLIK)
    istemci.post("/api/analiz", headers=h, json={"parola": "Parola123", "kaydet": True, "sizinti_kontrol": True})
    veri = istemci.get("/api/skor", headers=h).get_json()
    assert veri["toplam"] <= 49 and veri["seviye"] == "riskli"


def test_skor_gunluk_gecmise_bir_kez_yazilir(istemci, oturum_ac, con):
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=IYI_ALISKANLIK)
    istemci.post("/api/analiz", headers=h, json={"parola": "kisa", "kaydet": True})
    istemci.get("/api/skor", headers=h)
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    son = istemci.get("/api/skor", headers=h).get_json()["toplam"]
    gecmis = istemci.get("/api/skor/gecmis", headers=h).get_json()
    assert len(gecmis) == 1 and gecmis[0]["toplam"] == son  # aynı gün güncellendi (UPSERT)


def test_skor_gecmisi_kisitlari(con):
    import sqlite3
    kid = con.execute("INSERT INTO kullanici (ad_soyad, eposta, sifre_hash) VALUES ('Ad Soyad', 'a@b.co', 'x')").lastrowid
    for gun, toplam in (("2026-13", 50), ("dün", 50), ("2026-12-01", 101)):
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("INSERT INTO skor_gecmisi (kullanici_id, gun, toplam) VALUES (?, ?, ?)", (kid, gun, toplam))


def test_skor_baskasinin_verisini_gormez(istemci, oturum_ac):
    h1 = oturum_ac("bir@ornek.test")
    istemci.put("/api/aliskanlik", headers=h1, json=IYI_ALISKANLIK)
    istemci.post("/api/analiz", headers=h1, json={"parola": "Gece7-Masa!Limon-Tren", "kaydet": True})
    h2 = oturum_ac("iki@ornek.test")
    assert istemci.get("/api/skor", headers=h2).get_json()["toplam"] is None


# ------------------------------------------------------------------ bildirimler

def test_bildirimler(istemci, oturum_ac, con, sahte_hibp):
    h = oturum_ac()
    istemci.post("/api/analiz", headers=h, json={"parola": "Parola123", "kaydet": True, "sizinti_kontrol": True})
    turler = {b["tur"] for b in istemci.get("/api/bildirimler", headers=h).get_json()}
    assert "tehlike" in turler


def test_skor_dususu_bildirimi(istemci, oturum_ac, con):
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    istemci.post("/api/analiz", headers=h, json={"parola": "kisa", "kaydet": True})
    skor_repo.gunluk_kaydet(con, _kid(con), 90, {}, gun="2020-01-01")
    metinler = [b["metin"] for b in istemci.get("/api/bildirimler", headers=h).get_json()]
    assert any("90 puandan" in m for m in metinler)


def test_eski_analiz_bildirimi(oturum_ac, con):
    oturum_ac()
    kid = _kid(con)
    con.execute("""INSERT INTO analiz_kaydi (kullanici_id, uzunluk, guc_skoru, guc_seviyesi, analiz_tarihi)
                   VALUES (?, 10, 50, 'orta', '2026-01-01 10:00:00')""", (kid,))
    con.commit()
    simdi = datetime(2026, 3, 1, tzinfo=timezone.utc)
    liste = rapor_servisi.bildirimler(con, kid, simdi=simdi)
    assert any("gün önce" in b["metin"] for b in liste)
    yakin = rapor_servisi.bildirimler(con, kid, simdi=datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(days=3))
    assert not any("gün önce" in b["metin"] for b in yakin)


# ------------------------------------------------------------------ rapor ve dışa aktarma

def _dolu_kullanici(istemci, oturum_ac, con):
    h = oturum_ac()
    istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK)
    for parola in ("kisa1", "Orta-Parola-1", "Gece7-Masa!Limon-Tren"):
        istemci.post("/api/analiz", headers=h, json={"parola": parola, "kaydet": True})
    _quiz_coz(istemci, con, h, 5)
    return h


def test_rapor_toplulastirmalari_dogru(istemci, oturum_ac, con):
    h = _dolu_kullanici(istemci, oturum_ac, con)
    rapor = istemci.get("/api/rapor", headers=h).get_json()
    skorlar = [r[0] for r in con.execute("SELECT guc_skoru FROM analiz_kaydi")]
    a = rapor["analiz"]
    assert a["sayi"] == 3 and a["en_dusuk"] == min(skorlar) and a["en_yuksek"] == max(skorlar)
    assert a["ortalama"] == round(sum(skorlar) / 3)
    assert sum(a["seviye_dagilimi"].values()) == 3
    assert a["aylik_trend"][-1]["sayi"] == 3
    assert rapor["quiz"]["sayi"] == 1 and rapor["quiz"]["ortalama"] == 50
    assert sum(k["soru_sayisi"] for k in rapor["quiz"]["konu_basarisi"]) == 10
    assert rapor["oneriler"]["kaynak"] == "kural" and rapor["oneriler"]["maddeler"]
    assert rapor["skor"]["toplam"] is not None and rapor["skor_gecmisi"]


def test_rapor_son_kisisel_oneriyi_kullanir(istemci, oturum_ac, con):
    h = _dolu_kullanici(istemci, oturum_ac, con)
    uretilen = istemci.post("/api/oneri/kisisel", headers=h).get_json()
    rapor = istemci.get("/api/rapor", headers=h).get_json()
    assert rapor["oneriler"]["tarih"] == uretilen["tarih"]


def test_csv_disari_aktarma(istemci, oturum_ac, con):
    h = _dolu_kullanici(istemci, oturum_ac, con)
    yanit = istemci.get("/api/rapor/disari-aktar?bicim=csv", headers=h)
    assert yanit.status_code == 200
    assert yanit.headers["Content-Type"].startswith("text/csv")
    assert 'attachment; filename="farkindalik-raporu-' in yanit.headers["Content-Disposition"]
    metin = yanit.get_data(as_text=True)
    assert metin.startswith("﻿")  # Excel için UTF-8 BOM
    satirlar = list(csv.reader(io.StringIO(metin.lstrip("﻿")), delimiter=";"))
    assert ["GÜVENLİK SKORU"] in satirlar and ["PAROLA ANALİZLERİ"] in satirlar
    assert ["Kaydedilen analiz", "3"] in satirlar


def test_json_disari_aktarma(istemci, oturum_ac, con):
    h = _dolu_kullanici(istemci, oturum_ac, con)
    yanit = istemci.get("/api/rapor/disari-aktar?bicim=json", headers=h)
    veri = json.loads(yanit.get_data(as_text=True))
    assert veri["analiz"]["sayi"] == 3 and "skor" in veri


def test_disari_aktarma_gecersiz_bicim_ve_giris(istemci, oturum_ac):
    assert istemci.get("/api/rapor/disari-aktar?bicim=pdf", headers=oturum_ac()).status_code == 400
    assert istemci.get("/api/rapor/disari-aktar?bicim=csv").status_code == 401
    assert istemci.get("/api/rapor").status_code == 401


def test_bos_kullanicida_rapor_cokmez(istemci, oturum_ac):
    rapor = istemci.get("/api/rapor", headers=oturum_ac()).get_json()
    assert rapor["analiz"]["sayi"] == 0 and rapor["quiz"]["sayi"] == 0
    assert rapor["skor"]["toplam"] is None
    csv_yanit = istemci.get("/api/rapor/disari-aktar?bicim=csv", headers=oturum_ac("iki@ornek.test"))
    assert csv_yanit.status_code == 200
