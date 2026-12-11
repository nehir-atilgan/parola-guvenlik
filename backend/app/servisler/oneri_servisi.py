"""YAPAY ZEKÂ BİLEŞENİ — Kişisel Güvenlik Önerisi (Hafta 10).

AKIŞ
----
  1. ALIŞKANLIK VERİSİ  : kullanıcının beyanı (aliskanlik) + kaydedilmiş analizlerin istatistiği
                          + quiz konu başarısı → anonim bir PROFİL (yalnızca sayılar ve kategoriler).
  2. ADAY ÖNERİLER      : profilden, KURAL TABANLI olarak en fazla 5 katalog önerisi seçilir.
                          Hangi önerinin verileceğine yapay zekâ değil, bu kurallar karar verir.
  3. İSTEM (prompt)     : profil + adaylar yapay zekâya gönderilir; yapay zekâdan yalnızca her
                          adayı kullanıcının durumuna göre AÇIKLAMASI ve kısa bir özet istenir.
  4. ÇIKTI DOĞRULAMA    : yanıt JSON mu, kodlar aday listesinde mi, metin uzunlukları uygun mu,
                          bağlantı/HTML/e-posta içeriyor mu? Geçersiz maddeler atılır.
  5. YEDEK (fallback)   : anahtar yoksa, servis hata verirse veya çıktı geçersizse açıklamalar
                          kural tabanlı şablonlardan üretilir. Kullanıcı her zaman bir öneri alır
                          ve önerinin kaynağı ("yapay_zeka" / "kural") açıkça gösterilir.
  6. GÜNLÜK             : her çağrı ai_gunluk tablosuna yazılır (istem, yanıt, durum, süre).

GİZLİLİK
--------
Yapay zekâya ad, e-posta, parola, parola özeti veya tarih GÖNDERİLMEZ. Profil yalnızca
yuvarlanmış sayılar ve sabit kategori değerlerinden oluşur (istem_olustur testlerle denetlenir).

NEDEN YAPAY ZEKÂ?
-----------------
Kurallar NE önerileceğini güvenilir biçimde seçer; ancak "neden bu öneri size özel?" açıklaması
kişinin tüm verisine bakan doğal bir dil gerektirir. Yapay zekâ bu açıklamayı üretir. Yapay zekâ
olmadan da sistem çalışır (yedek şablonlar), yalnızca açıklamalar daha genel olur.
"""
import json
import re
import time

import requests
from flask import current_app

from app.veri.repolar import aliskanlik_repo, analiz_repo, kisisel_oneri_repo, oneri_repo, quiz_repo

AMAC = "kisisel_oneri"
EN_FAZLA_MADDE = 5
SAATLIK_SINIR = 10                  # kullanıcı başına saatte en fazla üretim (maliyet ve kötüye kullanım)
ZAYIF_KONU_ESIGI = 60               # quizde %60'ın altı "zorlanılan konu" sayılır
METIN_EN_KISA, METIN_EN_UZUN = 20, 400

SISTEM_ISTEMI = (
    "Sen bir siber güvenlik farkındalık asistanısın. Türkçe, sade, nazik ve somut yazarsın. "
    "Yalnızca sana verilen verilere dayanırsın; veride olmayan bir bilgiyi uydurmazsın. "
    "Korkutucu dil, bağlantı (URL), ürün/marka adı ve HTML kullanmazsın. "
    "Yanıtını YALNIZCA istenen JSON biçiminde verirsin."
)


class OneriHatasi(Exception):
    def __init__(self, mesaj, durum=400):
        super().__init__(mesaj)
        self.mesaj = mesaj
        self.durum = durum


class CiktiHatasi(Exception):
    """Yapay zekâ çıktısı doğrulamadan geçemedi."""


# ===================================================================== 1) alışkanlık verisi

ALISKANLIK_SECENEKLERI = {
    "iki_faktor": ("hepsi", "bazilari", "hicbiri"),
    "tekrar_kullanim": ("hic", "bazen", "sik"),
}
EVET_HAYIR = ("parola_yoneticisi", "sizintida_degistirir", "parola_paylasir")


def aliskanlik_dogrula(veri):
    """Formdan gelen alışkanlık verisini doğrular; temiz bir sözlük döndürür."""
    if not isinstance(veri, dict):
        raise OneriHatasi("Alışkanlık bilgileri gönderilmedi.")
    temiz = {}
    for alan, secenekler in ALISKANLIK_SECENEKLERI.items():
        if veri.get(alan) not in secenekler:
            raise OneriHatasi(f"'{alan}' için geçerli bir seçim yapın.")
        temiz[alan] = veri[alan]
    for alan in EVET_HAYIR:
        if not isinstance(veri.get(alan), bool):
            raise OneriHatasi(f"'{alan}' için evet ya da hayır seçin.")
        temiz[alan] = veri[alan]
    return temiz


def aliskanlik_json(satir):
    if satir is None:
        return None
    return {
        "iki_faktor": satir["iki_faktor"],
        "parola_yoneticisi": bool(satir["parola_yoneticisi"]),
        "tekrar_kullanim": satir["tekrar_kullanim"],
        "sizintida_degistirir": bool(satir["sizintida_degistirir"]),
        "parola_paylasir": bool(satir["parola_paylasir"]),
        "guncelleme_tarihi": satir["guncelleme_tarihi"],
    }


def profil_olustur(con, kullanici_id):
    """Kullanıcının anonim güvenlik profili. KİŞİSEL VERİ İÇERMEZ (ad, e-posta, parola, tarih yok)."""
    ist = analiz_repo.ozet_istatistik(con, kullanici_id)
    quiz = quiz_repo.ozet(con, kullanici_id)
    konular = [dict(k) for k in quiz_repo.konu_basarisi(con, kullanici_id)]
    aliskanlik = aliskanlik_json(aliskanlik_repo.getir(con, kullanici_id))
    if aliskanlik:
        aliskanlik.pop("guncelleme_tarihi")

    analiz = None
    if ist["sayi"]:
        eksik = [ad for ad, oran in (("büyük harf", ist["buyuk_harf_orani"]), ("rakam", ist["rakam_orani"]),
                                     ("özel karakter", ist["ozel_karakter_orani"])) if oran < 50]
        analiz = {
            "kaydedilen_analiz_sayisi": ist["sayi"],
            "ortalama_guc_skoru": int(ist["ortalama"]),
            "en_dusuk_guc_skoru": ist["en_dusuk"],
            "ortalama_uzunluk": ist["ortalama_uzunluk"],
            "12_karakterden_kisa_orani": round(100 * ist["kisa_sayisi"] / ist["sayi"]),
            "cogunlukla_eksik_karakter_turleri": eksik,
            "sizinti_kontrol_edilen": ist["kontrol_edilen_sayisi"] or 0,
            "sizintida_gorulen": ist["sizmis_sayisi"] or 0,
        }

    farkindalik = None
    if quiz["sayi"]:
        zayif = sorted((k for k in konular if k["basari"] < ZAYIF_KONU_ESIGI), key=lambda k: k["basari"])
        farkindalik = {
            "cozulen_quiz_sayisi": quiz["sayi"],
            "ortalama_puan": int(quiz["ortalama"]),
            "zorlanilan_konular": [{"konu": k["baslik"], "slug": k["slug"], "basari_yuzde": int(k["basari"])}
                                   for k in zayif[:3]],
        }
    return {"aliskanlik": aliskanlik, "parola_analizleri": analiz, "farkindalik_quizi": farkindalik}


# ===================================================================== 2) aday öneriler (kurallar)

def aday_oneriler(profil):
    """Profilden öncelik sırasıyla en fazla 5 aday öneri. Her aday: {kod, gerekce, rehber_slug}.
    'gerekce' kuralın neden tetiklendiğini söyler; hem istemde hem yedek açıklamada kullanılır."""
    a = profil["aliskanlik"] or {}
    p = profil["parola_analizleri"] or {}
    f = profil["farkindalik_quizi"] or {}
    adaylar = []

    def ekle(kosul, kod, gerekce, rehber_slug=None):
        if kosul and kod not in {x["kod"] for x in adaylar}:
            adaylar.append({"kod": kod, "gerekce": gerekce, "rehber_slug": rehber_slug})

    ekle(p.get("sizintida_gorulen", 0) > 0, "SIZINTI_DEGISTIR",
         f"Kaydedilen analizlerden {p.get('sizintida_gorulen')} tanesindeki parola sızıntılarda görülmüş.")
    ekle(a.get("tekrar_kullanim") in ("bazen", "sik"), "TEKRAR_KULLANMA",
         "Aynı parolayı birden fazla hesapta " + ("sık sık" if a.get("tekrar_kullanim") == "sik" else "bazen")
         + " kullandığını belirtti.")
    ekle(a and not a.get("parola_yoneticisi"), "PAROLA_YONETICI", "Parola yöneticisi kullanmıyor.")
    ekle(a.get("iki_faktor") in ("bazilari", "hicbiri"), "IKI_FAKTOR",
         "İki adımlı doğrulama " + ("hiçbir hesabında açık değil." if a.get("iki_faktor") == "hicbiri"
                                    else "yalnızca bazı hesaplarında açık."))
    ekle(p and p.get("12_karakterden_kisa_orani", 0) >= 50, "UZUNLUK_ARTIR",
         f"Analiz edilen parolaların %{p.get('12_karakterden_kisa_orani')}'i 12 karakterden kısa.")
    ekle(p and p.get("ortalama_guc_skoru", 100) < 70, "PAROLA_CUMLESI",
         f"Parolalarının ortalama güç skoru {p.get('ortalama_guc_skoru')}/100.")
    ekle(a.get("parola_paylasir"), "PAROLA_PAYLASMA", "Parolalarını başkalarıyla paylaştığını belirtti.")
    zayif = (f.get("zorlanilan_konular") or [None])[0]
    ekle(zayif is not None, "FARKINDALIK_TEKRAR",
         f"Quizde en çok '{zayif['konu']}' konusunda zorlanmış (başarı %{zayif['basari_yuzde']})." if zayif else "",
         zayif["slug"] if zayif else None)
    ekle(p and p.get("sizinti_kontrol_edilen", 0) == 0, "SIZINTI_KONTROL_ET",
         "Analizlerinde hiç sızıntı kontrolü yapılmamış.")
    ekle(a and not a.get("sizintida_degistirir"), "SIZINTI_DEGISTIR",
         "Bir sızıntı haberi aldığında parolasını değiştirmediğini belirtti.")
    return adaylar[:EN_FAZLA_MADDE]


def kural_aciklamasi(aday, katalog):
    """YEDEK açıklama: kural gerekçesi + katalog açıklaması (yapay zekâ olmadan)."""
    return f"{aday['gerekce']} {katalog[aday['kod']]['aciklama']}".strip()


def kural_ozeti(profil, adaylar):
    if not adaylar:
        return "Verdiğiniz bilgilere göre güvenlik alışkanlıklarınız iyi durumda. Böyle devam edin!"
    return (f"Verilerinize göre öncelikli {len(adaylar)} adım belirlendi. "
            "En üstteki öneriden başlamanız riskinizi en hızlı azaltır.")


# ===================================================================== 3) istem (prompt)

def istem_olustur(profil, adaylar):
    """Yapay zekâya gönderilecek istem. Yalnızca anonim profil ve aday kodları içerir."""
    profil_istem = json.loads(json.dumps(profil))  # derin kopya
    for konu in ((profil_istem.get("farkindalik_quizi") or {}).get("zorlanilan_konular") or []):
        konu.pop("slug", None)  # iç tanımlayıcı, yapay zekâya gerekmez
    aday_listesi = [{"kod": a["kod"], "neden_secildi": a["gerekce"]} for a in adaylar]
    return (
        "Aşağıda bir kullanıcının ANONİM parola güvenliği profili ve kurallarla seçilmiş öneriler var.\n"
        "Görevin: her öneri için, kullanıcının verisine dayanarak 1-2 cümlelik KİŞİSEL bir açıklama ve "
        "en fazla 2 cümlelik genel bir özet yazmak. Yeni öneri ekleme, kodları değiştirme, sırayı koru.\n\n"
        f"PROFİL:\n{json.dumps(profil_istem, ensure_ascii=False, indent=1)}\n\n"
        f"ÖNERİLER:\n{json.dumps(aday_listesi, ensure_ascii=False, indent=1)}\n\n"
        "Yanıt biçimi (yalnızca JSON, başka metin yok):\n"
        '{"ozet": "...", "maddeler": [{"kod": "...", "aciklama": "..."}]}\n'
        f"Her açıklama {METIN_EN_KISA}-{METIN_EN_UZUN} karakter olmalı."
    )


# ===================================================================== 4) yapay zekâ çağrısı

def _llm_istek(istem):
    """Yapılandırılmış LLM servisine tek çağrı; ham metin yanıtı döndürür.
    LLM_API_URL "anthropic.com" içeriyorsa Anthropic Messages API, aksi hâlde OpenAI uyumlu
    /chat/completions biçimi kullanılır (OpenAI, Google Gemini'nin OpenAI uyumlu ucu, Groq, Ollama …).
    Testlerde bu fonksiyon sahtesiyle değiştirilir."""
    ayar = current_app.config
    url, anahtar, model = ayar["LLM_API_URL"], ayar["LLM_API_KEY"], ayar["LLM_MODEL"]
    if "anthropic.com" in url:
        yanit = requests.post(
            url, timeout=ayar["LLM_ZAMAN_ASIMI"],
            headers={"x-api-key": anahtar, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": model, "max_tokens": 900, "temperature": 0.3, "system": SISTEM_ISTEMI,
                  "messages": [{"role": "user", "content": istem}]},
        )
        yanit.raise_for_status()
        return "".join(b.get("text", "") for b in yanit.json().get("content", []) if b.get("type") == "text")
    yanit = requests.post(
        url, timeout=ayar["LLM_ZAMAN_ASIMI"],
        headers={"Authorization": f"Bearer {anahtar}", "content-type": "application/json"},
        json={"model": model, "max_tokens": 900, "temperature": 0.3,
              "messages": [{"role": "system", "content": SISTEM_ISTEMI}, {"role": "user", "content": istem}]},
    )
    yanit.raise_for_status()
    return yanit.json()["choices"][0]["message"]["content"]


# ===================================================================== 5) çıktı doğrulama

_YASAK_DESENLER = [
    (re.compile(r"https?://|www\.", re.I), "bağlantı içeriyor"),
    (re.compile(r"<[a-z/!]", re.I), "HTML içeriyor"),
    (re.compile(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", re.I), "e-posta adresi içeriyor"),
]


def _metin_dogrula(metin, alan):
    if not isinstance(metin, str):
        raise CiktiHatasi(f"{alan} metin değil")
    metin = " ".join(metin.split())
    if not METIN_EN_KISA <= len(metin) <= METIN_EN_UZUN:
        raise CiktiHatasi(f"{alan} uzunluğu uygun değil ({len(metin)} karakter)")
    for desen, neden in _YASAK_DESENLER:
        if desen.search(metin):
            raise CiktiHatasi(f"{alan} {neden}")
    return metin


def ciktiyi_dogrula(ham, adaylar):
    """Yapay zekâ yanıtını doğrular. Dönen: {"ozet": str, "aciklamalar": {kod: metin}}.

    - Yanıt bir JSON nesnesi olmalı (```json çiti veya önünde/arkasında metin varsa ayıklanır).
    - Yalnızca aday listesindeki kodlar kabul edilir; uydurulan kodlar atılır.
    - Geçersiz bir madde tüm yanıtı düşürmez; o madde yedek açıklamayla doldurulur.
    - Özet geçersizse veya hiçbir madde geçerli değilse CiktiHatasi.
    """
    if not isinstance(ham, str) or "{" not in ham:
        raise CiktiHatasi("yanıtta JSON yok")
    try:
        veri = json.loads(ham[ham.index("{"): ham.rindex("}") + 1])
    except (ValueError, json.JSONDecodeError):
        raise CiktiHatasi("JSON ayrıştırılamadı")
    if not isinstance(veri, dict) or not isinstance(veri.get("maddeler"), list):
        raise CiktiHatasi("beklenen alanlar yok")

    ozet = _metin_dogrula(veri.get("ozet"), "özet")
    gecerli_kodlar = {a["kod"] for a in adaylar}
    aciklamalar = {}
    for madde in veri["maddeler"]:
        if not isinstance(madde, dict) or madde.get("kod") not in gecerli_kodlar or madde["kod"] in aciklamalar:
            continue
        try:
            aciklamalar[madde["kod"]] = _metin_dogrula(madde.get("aciklama"), madde["kod"])
        except CiktiHatasi:
            continue
    if adaylar and not aciklamalar:
        raise CiktiHatasi("geçerli madde yok")
    return {"ozet": ozet, "aciklamalar": aciklamalar}


# ===================================================================== ana fonksiyon

def kisisel_oneri_uret(con, kullanici_id):
    """Profil → adaylar → (yapay zekâ | yedek) → doğrulama → kayıt. Kayıt id'sini döndürür."""
    profil = profil_olustur(con, kullanici_id)
    if not any(profil.values()):
        raise OneriHatasi("Kişisel öneri için önce alışkanlık formunu doldurun, bir analizi kaydedin "
                          "veya quiz çözün.")
    if kisisel_oneri_repo.son_bir_saatteki_cagri_sayisi(con, kullanici_id, AMAC) >= SAATLIK_SINIR:
        raise OneriHatasi(f"Bir saatte en fazla {SAATLIK_SINIR} öneri üretilebilir. Biraz sonra tekrar deneyin.", 429)

    adaylar = aday_oneriler(profil)
    katalog = {o["kod"]: o for o in oneri_repo.listele(con)}
    ayar = current_app.config
    istem = istem_olustur(profil, adaylar)
    model = ayar["LLM_MODEL"]

    kaynak, ozet, aciklamalar = "kural", kural_ozeti(profil, adaylar), {}
    if not adaylar:
        durum, yanit, hata, sure = "atlandi", None, "öneri gerektiren bir durum yok", 0
    elif not ayar["LLM_API_KEY"]:
        durum, yanit, hata, sure = "atlandi", None, "LLM_API_KEY tanımlı değil (yedek yöntem kullanıldı)", 0
    else:
        baslangic = time.monotonic()
        yanit = hata = None
        try:
            yanit = _llm_istek(istem)
            dogrulanmis = ciktiyi_dogrula(yanit, adaylar)
            kaynak, ozet, aciklamalar, durum = "yapay_zeka", dogrulanmis["ozet"], dogrulanmis["aciklamalar"], "basarili"
        except CiktiHatasi as h:
            durum, hata = "gecersiz_cikti", str(h)
        except (requests.RequestException, KeyError, ValueError, TypeError) as h:
            durum, hata = "hata", f"{type(h).__name__}: {str(h)[:200]}"
        sure = (time.monotonic() - baslangic) * 1000

    kisisel_oneri_repo.gunluk_yaz(con, kullanici_id, AMAC, model, istem, durum, yanit, hata, sure)

    maddeler = [{"kod": a["kod"], "rehber_slug": a["rehber_slug"],
                 "aciklama": aciklamalar.get(a["kod"]) or kural_aciklamasi(a, katalog)} for a in adaylar]
    return kisisel_oneri_repo.kaydet(con, kullanici_id, kaynak, model if kaynak == "yapay_zeka" else None,
                                     ozet, maddeler)


def oneri_json(con, satir):
    """Kayıtlı öneriyi API yanıtına çevirir; kaynağı ve yapay zekâ kullanımını açıkça belirtir."""
    if satir is None:
        return None
    yapay_zeka = satir["kaynak"] == "yapay_zeka"
    return {
        "id": satir["id"],
        "tarih": satir["olusturma_tarihi"],
        "kaynak": satir["kaynak"],
        "model": satir["model"],
        "ozet": satir["ozet"],
        "seffaflik": (f"Açıklamalar yapay zekâ ({satir['model']}) ile kişiselleştirildi; hangi önerilerin "
                      "verileceğini kurallar belirledi. Yapay zekâya ad, e-posta veya parola gönderilmedi."
                      if yapay_zeka else
                      "Öneriler ve açıklamalar kural tabanlı yöntemle üretildi (yapay zekâ kullanılmadı)."),
        "maddeler": [dict(m) for m in kisisel_oneri_repo.maddeler(con, satir["id"])],
    }
