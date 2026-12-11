"""Final uçtan uca entegrasyon testi (Hafta 15 — v1.0.0).

Bir kullanıcının TÜM modülleri sırayla kullandığı senaryo. Her adım bir önceki adımın
ürettiği veriyi kullanır; böylece 9 modülün birbirine bağlı çalıştığı tek testte görülür:

  1 kayıt/giriş → 2 sızıntı kontrolü (k-anonimlik) → 3 analiz + sızıntı + kaydet
  → 4 öneriden rehbere → 5 quiz → 6 alışkanlık formu → 7 yapay zekâ önerisi
  → 8 güvenlik skoru → 9 farkındalık raporu + CSV → 10 panel → 11 parolayı değiştir, skor düzelir → 12 çıkış
"""
import hashlib

from app.config import SURUM
from tests.conftest import KOTU_ALISKANLIK


def test_surum_1_0_0(istemci):
    assert SURUM == "1.0.0"
    assert istemci.get("/api/saglik").get_json()["surum"] == "1.0.0"


def test_tum_moduller_uctan_uca(istemci, con, sahte_hibp, sahte_llm):
    # 1) Kayıt ve giriş
    istemci.post("/api/kayit", json={"ad_soyad": "Deniz Ak", "eposta": "deniz@ornek.test", "parola": "GucluParola1"})
    token = istemci.post("/api/giris", json={"eposta": "deniz@ornek.test", "parola": "GucluParola1"}).get_json()["token"]
    h = {"Authorization": f"Bearer {token}"}

    # 2) Sızıntı Kontrolü sayfası: tarayıcı yalnızca öneki gönderir, karşılaştırmayı kendisi yapar
    ozet = hashlib.sha1(b"Parola123").hexdigest().upper()
    sonekler = istemci.get("/api/sizinti/" + ozet[:5]).get_json()["sonekler"]
    assert sonekler[ozet[5:]] == 251682

    # 3) Analiz + sızıntı kontrolü + kaydet: sızmış parola zayıf sayılır, ilk öneri "değiştir"
    analiz = istemci.post("/api/analiz", headers=h,
                          json={"parola": "Parola123", "kaydet": True, "sizinti_kontrol": True}).get_json()
    assert analiz["sizinti"]["durum"] == "sizmis" and analiz["guc_skoru"] <= 10
    assert analiz["oneriler"][0]["kod"] == "SIZINTI_DEGISTIR"

    # 4) Öneriden rehbere
    assert istemci.get("/api/rehber/" + analiz["oneriler"][0]["rehber_slug"]).status_code == 200

    # 5) Quiz (hepsi doğru)
    deneme = istemci.post("/api/quiz/baslat", headers=h).get_json()
    dogru = {str(s["soru_id"]): con.execute("SELECT id FROM quiz_secenek WHERE soru_id = ? AND dogru = 1",
                                            (s["soru_id"],)).fetchone()[0] for s in deneme["sorular"]}
    assert istemci.post(f"/api/quiz/{deneme['deneme_id']}/gonder", headers=h, json={"cevaplar": dogru}).get_json()["puan"] == 100

    # 6) Alışkanlık formu
    assert istemci.put("/api/aliskanlik", headers=h, json=KOTU_ALISKANLIK).status_code == 200

    # 7) Yapay zekâ ile kişisel öneri: analizdeki sızıntı + alışkanlıklar birlikte kullanılır
    oneri = istemci.post("/api/oneri/kisisel", headers=h).get_json()
    assert oneri["kaynak"] == "yapay_zeka"
    assert [m["kod"] for m in oneri["maddeler"]][:2] == ["SIZINTI_DEGISTIR", "TEKRAR_KULLANMA"]
    assert "Deniz" not in sahte_llm.istemler[0] and "Parola123" not in sahte_llm.istemler[0]

    # 8) Güvenlik skoru: 4 bileşen de dolu; sızmış parola yüzünden en fazla 49
    skor = istemci.get("/api/skor", headers=h).get_json()
    assert all(b["puan"] is not None for b in skor["bilesenler"])
    assert skor["toplam"] <= 49 and skor["seviye"] == "riskli"

    # 9) Rapor: tüm modüllerin verisi tek yerde; CSV indirilebilir
    rapor = istemci.get("/api/rapor", headers=h).get_json()
    assert rapor["analiz"]["sizmis_sayisi"] == 1 and rapor["quiz"]["en_iyi"] == 100
    assert rapor["oneriler"]["kaynak"] == "yapay_zeka"
    assert rapor["bildirimler"][0]["tur"] == "tehlike"
    assert "GÜVENLİK SKORU" in istemci.get("/api/rapor/disari-aktar?bicim=csv", headers=h).get_data(as_text=True)

    # 10) Panel özetleri
    panel = istemci.get("/api/ben", headers=h).get_json()
    assert panel["son_analizler"][0]["sizinti_sayisi"] == 251682 and panel["en_iyi_quiz_puani"] == 100

    # 11) Kullanıcı parolasını değiştirir: eski analizi siler, yeni güçlü parolayı kontrol ettirir → skor yükselir
    assert istemci.delete(f"/api/analizler/{analiz['analiz_id']}", headers=h).status_code == 200
    istemci.post("/api/analiz", headers=h,
                 json={"parola": "Gece7-Masa!Limon-Tren", "kaydet": True, "sizinti_kontrol": True})
    yeni = istemci.get("/api/skor", headers=h).get_json()
    assert yeni["toplam"] > skor["toplam"] and not any("Sızmış" in k for k in yeni["kurallar"])
    assert len(istemci.get("/api/skor/gecmis", headers=h).get_json()) == 1  # aynı gün: tek kayıt, güncellendi

    # 12) Çıkış: yeni uç noktalar da artık 401
    istemci.post("/api/cikis", headers=h)
    for yol in ("/api/skor", "/api/rapor", "/api/oneri/kisisel", "/api/aliskanlik"):
        assert istemci.get(yol, headers=h).status_code == 401
