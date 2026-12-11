"""KİŞİSEL GÜVENLİK SKORU (Hafta 11).

Kullanıcının genel güvenlik durumunu 0-100 arası TEK bir sayıyla özetler.

BİLEŞENLER VE AĞIRLIKLAR
------------------------
  Bileşen       Ağırlık  Nasıl hesaplanır                                         Veri kaynağı
  Parola gücü     %35    Kaydedilen son 5 analizin ortalama güç skoru              analiz_kaydi
  Sızıntı         %20    Sızıntı kontrolü yapılmış son 5 analizden temiz olanların analiz_kaydi
                         yüzdesi                                                   (sizinti_durumu)
  Farkındalık     %20    Son 3 quiz puanının ortalaması                            quiz_sonucu
  Alışkanlıklar   %25    2FA 30 + parola yöneticisi 25 + parola tekrarı 25 +        aliskanlik
                         sızıntıda değiştirme 10 + paylaşmama 10

  Parola gücü en büyük ağırlığı alır çünkü saldırıların çoğu zayıf parolayla başlar.
  Alışkanlıklar ikinci sıradadır: tek bir güçlü parola, aynı parolayı her yerde kullanan
  birini korumaz.

İŞ KURALLARI
------------
  K1. Eksik bileşen: verisi olmayan bileşen hesaba katılmaz; ağırlıklar kalan bileşenlere
      oranlanır (ör. quiz yoksa diğer üç bileşen %100'e tamamlanır). Kullanıcıya hangi
      bileşenin eksik olduğu ve nasıl tamamlanacağı söylenir.
  K2. En az 2 bileşen gerekir; tek bir veriden "genel güvenlik" sonucu çıkarılmaz.
  K3. Son kontrol edilen analizlerde SIZMIŞ parola varsa toplam en fazla 49 olur ("riskli").
      Sızmış parola, diğer her şey mükemmel olsa bile acil bir risktir.
  K4. İki adımlı doğrulama hiçbir hesapta açık değilse toplam en fazla 74 olur ("iyi" olamaz).

SEVİYE:  0-49 riskli · 50-74 gelişmeli · 75-100 iyi
"""
from app.veri.repolar import aliskanlik_repo, analiz_repo, quiz_repo, skor_repo

AGIRLIKLAR = {"parola": 35, "sizinti": 20, "farkindalik": 20, "aliskanlik": 25}
ADLAR = {"parola": "Parola gücü", "sizinti": "Sızıntı durumu", "farkindalik": "Farkındalık", "aliskanlik": "Alışkanlıklar"}
TAMAMLAMA = {
    "parola": ("Bir parola analizini geçmişinize kaydedin.", "analiz.html"),
    "sizinti": ("Bir analizi sızıntı kontrolüyle birlikte kaydedin.", "analiz.html"),
    "farkindalik": ("Farkındalık quizini çözün.", "quiz.html"),
    "aliskanlik": ("Alışkanlık formunu doldurun.", "oneri.html"),
}
SEVIYELER = (("riskli", 0), ("gelismeli", 50), ("iyi", 75))
EN_AZ_BILESEN = 2
SIZINTI_UST_SINIR = 49
IKI_FAKTOR_UST_SINIR = 74

ALISKANLIK_PUANLARI = {
    "iki_faktor": {"hepsi": 30, "bazilari": 15, "hicbiri": 0},
    "parola_yoneticisi": {True: 25, False: 0},
    "tekrar_kullanim": {"hic": 25, "bazen": 10, "sik": 0},
    "sizintida_degistirir": {True: 10, False: 0},
    "parola_paylasir": {False: 10, True: 0},
}


def seviye_belirle(skor):
    if skor is None:
        return None
    seviye = SEVIYELER[0][0]
    for ad, alt in SEVIYELER:
        if skor >= alt:
            seviye = ad
    return seviye


# ------------------------------------------------------------------ bileşenler

def aliskanlik_puani(aliskanlik):
    """Alışkanlık satırından 0-100 puan ve madde madde döküm."""
    if aliskanlik is None:
        return None, []
    dokum = []
    toplam = 0
    for alan, tablo in ALISKANLIK_PUANLARI.items():
        deger = aliskanlik[alan]
        deger = bool(deger) if isinstance(next(iter(tablo)), bool) else deger
        puan = tablo[deger]
        toplam += puan
        dokum.append({"alan": alan, "puan": puan, "en_fazla": max(tablo.values())})
    return toplam, dokum


def bilesenleri_hesapla(con, kullanici_id):
    """Her bileşenin 0-100 puanı (veri yoksa None) ve açıklaması."""
    son_analizler = analiz_repo.kullanici_analizleri(con, kullanici_id, limit=5)
    kontrol_edilenler = analiz_repo.son_kontrol_edilenler(con, kullanici_id, limit=5)
    puanlar = quiz_repo.son_puanlar(con, kullanici_id, limit=3)
    aliskanlik = aliskanlik_repo.getir(con, kullanici_id)

    b = {}
    if son_analizler:
        ort = round(sum(a["guc_skoru"] for a in son_analizler) / len(son_analizler))
        b["parola"] = (ort, f"Son {len(son_analizler)} analizin ortalama güç skoru.")
    if kontrol_edilenler:
        temiz = sum(a["sizinti_durumu"] == "temiz" for a in kontrol_edilenler)
        b["sizinti"] = (round(100 * temiz / len(kontrol_edilenler)),
                        f"Sızıntı kontrolü yapılan son {len(kontrol_edilenler)} analizden {temiz} tanesi temiz.")
    if puanlar:
        b["farkindalik"] = (round(sum(puanlar) / len(puanlar)), f"Son {len(puanlar)} quiz puanının ortalaması.")
    puan, dokum = aliskanlik_puani(aliskanlik)
    if puan is not None:
        b["aliskanlik"] = (puan, "Alışkanlık formundaki yanıtlarınıza göre.")
    return b, {"aliskanlik_dokumu": dokum, "sizmis_var": any(a["sizinti_durumu"] == "sizmis" for a in kontrol_edilenler),
               "iki_faktor_yok": aliskanlik is not None and aliskanlik["iki_faktor"] == "hicbiri"}


def skor_hesapla(bilesenler, sizmis_var=False, iki_faktor_yok=False):
    """Saf fonksiyon (veritabanı kullanmaz): bileşen puanlarından toplam skoru ve uygulanan kuralları hesaplar.

    bilesenler: {"parola": 80, "sizinti": 100, ...}  (eksik bileşen anahtarı yoktur)
    """
    mevcut = {ad: p for ad, p in bilesenler.items() if p is not None}
    kurallar = []
    if len(mevcut) < EN_AZ_BILESEN:
        return None, kurallar

    agirlik_toplami = sum(AGIRLIKLAR[ad] for ad in mevcut)
    toplam = round(sum(AGIRLIKLAR[ad] * p for ad, p in mevcut.items()) / agirlik_toplami)
    if len(mevcut) < len(AGIRLIKLAR):
        kurallar.append("Eksik bileşenlerin ağırlığı diğer bileşenlere oranlandı.")
    if sizmis_var and toplam > SIZINTI_UST_SINIR:
        toplam = SIZINTI_UST_SINIR
        kurallar.append(f"Sızmış parola bulunduğu için skor en fazla {SIZINTI_UST_SINIR}.")
    if iki_faktor_yok and toplam > IKI_FAKTOR_UST_SINIR:
        toplam = IKI_FAKTOR_UST_SINIR
        kurallar.append(f"İki adımlı doğrulama hiç kullanılmadığı için skor en fazla {IKI_FAKTOR_UST_SINIR}.")
    return max(0, min(100, toplam)), kurallar


def guvenlik_skoru(con, kullanici_id, kaydet=True):
    """Güncel skor ve ayrıntıları. kaydet=True ise bugünün skoru skor_gecmisi'ne yazılır (UPSERT)."""
    b, ek = bilesenleri_hesapla(con, kullanici_id)
    puanlar = {ad: deger[0] for ad, deger in b.items()}
    toplam, kurallar = skor_hesapla(puanlar, ek["sizmis_var"], ek["iki_faktor_yok"])
    mevcut_agirlik = sum(AGIRLIKLAR[ad] for ad in b) or 1

    bilesenler = []
    for ad, agirlik in AGIRLIKLAR.items():
        var = ad in b
        bilesenler.append({
            "kod": ad, "ad": ADLAR[ad], "agirlik": agirlik,
            "etkin_agirlik": round(100 * agirlik / mevcut_agirlik) if var else 0,
            "puan": b[ad][0] if var else None,
            "aciklama": b[ad][1] if var else TAMAMLAMA[ad][0],
            "tamamla": None if var else {"metin": TAMAMLAMA[ad][0], "sayfa": TAMAMLAMA[ad][1]},
        })

    if kaydet and toplam is not None:
        skor_repo.gunluk_kaydet(con, kullanici_id, toplam, puanlar)

    return {
        "toplam": toplam,
        "seviye": seviye_belirle(toplam),
        "bilesenler": bilesenler,
        "kurallar": kurallar,
        "aliskanlik_dokumu": ek["aliskanlik_dokumu"],
        "eksik_veri": toplam is None,
        "mesaj": None if toplam is not None else
        f"Skorun hesaplanması için en az {EN_AZ_BILESEN} bileşenin verisi gerekli. Aşağıdaki adımlardan birini tamamlayın.",
    }
