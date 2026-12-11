import pytest

from app import create_app
from app.config import TestConfig
from app.veri import baglanti_ac


@pytest.fixture
def app(tmp_path):
    """Her test için boş, geçici bir veritabanıyla uygulama (migration'lar uygulanmış)."""
    return create_app(TestConfig, VERITABANI=str(tmp_path / "test.db"))


@pytest.fixture
def istemci(app):
    return app.test_client()


@pytest.fixture
def con(app):
    baglanti = baglanti_ac(app.config["VERITABANI"])
    yield baglanti
    baglanti.close()


# ---------------------------------------------------------------- Hafta 9: harici servisler

class SahteYanit:
    def __init__(self, metin="", durum=200):
        self.text = metin
        self.status_code = durum


@pytest.fixture(autouse=True)
def dis_servisleri_kapat(monkeypatch):
    """Testler İNTERNETE ÇIKMAZ. Varsayılan olarak sızıntı servisi "ulaşılamıyor" gibi davranır;
    veri gereken testler `sahte_hibp` fikstürüyle kendi yanıtlarını verir.
    Her testte önbellek ve hız sınırı sayaçları sıfırlanır."""
    import requests

    from app.servisler import sizinti_kontrol

    def baglanti_yok(*_a, **_k):
        raise requests.ConnectionError("testlerde ağ kapalı")

    monkeypatch.setattr(sizinti_kontrol, "_http_getir", baglanti_yok)
    sizinti_kontrol.onbellek.temizle()
    sizinti_kontrol.hiz_siniri.temizle()


@pytest.fixture
def sahte_hibp(monkeypatch):
    """HIBP'yi taklit eder. `sizmis` sözlüğündeki parolalar sızmış sayılır.
    Gönderilen URL'ler `istekler` listesinde tutulur (yalnızca önek gittiğini doğrulamak için)."""
    import hashlib

    from app.servisler import sizinti_kontrol

    class Sahte:
        sizmis = {"Parola123": 251682, "qwerty": 23597311}
        istekler = []
        durum = 200

        def __call__(self, url, zaman_asimi, kullanici_ajani):
            self.istekler.append(url)
            onek = url.rsplit("/", 1)[1]
            satirlar = ["0" * 35 + ":0", "F" * 35 + ":3"]  # dolgu satırı ve ilgisiz bir kayıt
            for parola, sayi in self.sizmis.items():
                ozet = hashlib.sha1(parola.encode()).hexdigest().upper()
                if ozet.startswith(onek):
                    satirlar.append(f"{ozet[5:]}:{sayi}")
            return SahteYanit("\r\n".join(satirlar), self.durum)

    sahte = Sahte()
    sahte.istekler = []
    monkeypatch.setattr(sizinti_kontrol, "_http_getir", sahte)
    return sahte


# ---------------------------------------------------------------- Hafta 10-12: yardımcılar

@pytest.fixture
def oturum_ac(istemci):
    """Yeni bir kullanıcı kaydeder, giriş yapar ve Authorization başlığını döndürür."""
    def _ac(eposta="ayse@ornek.test", ad_soyad="Ayşe Kaya"):
        istemci.post("/api/kayit", json={"ad_soyad": ad_soyad, "eposta": eposta, "parola": "GucluParola1"})
        token = istemci.post("/api/giris", json={"eposta": eposta, "parola": "GucluParola1"}).get_json()["token"]
        return {"Authorization": f"Bearer {token}"}
    return _ac


IYI_ALISKANLIK = {"iki_faktor": "hepsi", "parola_yoneticisi": True, "tekrar_kullanim": "hic",
                  "sizintida_degistirir": True, "parola_paylasir": False}
KOTU_ALISKANLIK = {"iki_faktor": "hicbiri", "parola_yoneticisi": False, "tekrar_kullanim": "sik",
                   "sizintida_degistirir": False, "parola_paylasir": True}


@pytest.fixture
def sahte_llm(monkeypatch, app):
    """Yapay zekâ servisini taklit eder. `yanit` değiştirilerek farklı çıktılar denenir;
    gönderilen istemler `istemler` listesinde tutulur."""
    import json as _json

    from app.servisler import oneri_servisi

    app.config["LLM_API_KEY"] = "test-anahtari"

    class Sahte:
        istemler = []
        hata = None
        yanit = None

        def __call__(self, istem):
            self.istemler.append(istem)
            if self.hata:
                raise self.hata
            if self.yanit is not None:
                return self.yanit
            # Varsayılan: istemdeki her öneri koduna geçerli bir açıklama
            kodlar = _json.loads(istem.split("ÖNERİLER:\n")[1].split("\n\nYanıt")[0])
            return "```json\n" + _json.dumps({
                "ozet": "Hesaplarınızı korumak için birkaç kolay adım atabilirsiniz.",
                "maddeler": [{"kod": k["kod"], "aciklama": "Sizin verilerinize göre bu adım riskinizi belirgin biçimde azaltır."}
                             for k in kodlar],
            }, ensure_ascii=False) + "\n```"

    sahte = Sahte()
    sahte.istemler = []
    monkeypatch.setattr(oneri_servisi, "_llm_istek", sahte)
    return sahte
