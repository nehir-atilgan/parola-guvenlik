"""FARKINDALIK RAPORU ve BİLDİRİMLER (Hafta 12).

Rapor, diğer tüm modüllerin verisini tek bir yerde toplar:
  Durum özeti  : Kişisel Güvenlik Skoru ve bileşenleri (Hafta 11) + skor trendi
  Metrikler    : toplulaştırma sorguları (COUNT, AVG, MIN, MAX, SUM, GROUP BY) ile
                 analiz istatistikleri, seviye dağılımı, aylık trend, quiz konu başarısı
  Öneri listesi: son kişisel öneri (Hafta 10); yoksa kural tabanlı adaylar
  Bildirimler  : kullanıcının dikkat etmesi gereken durumlar (aşağıda)
  Dışa aktarma : CSV (Excel'de Türkçe karakterlerle açılır) ve JSON

Tüm hesaplar SQL'de veya bu dosyadaki saf fonksiyonlarda yapılır; tarayıcı yalnızca gösterir.

BİLDİRİM KURALLARI (önem sırasıyla)
  tehlike : son kontrol edilen analizlerde sızmış parola var
  uyari   : skor bir önceki güne göre 5 puan veya daha fazla düştü
  uyari   : skor "riskli" seviyede
  bilgi   : son analiz 30 günden eski
  bilgi   : quizde %60'ın altında kalınan konu var
  bilgi   : eksik bileşen (analiz/quiz/alışkanlık hiç yok)
"""
import csv
import io
import json
from datetime import datetime, timezone

from app.config import SURUM
from app.servisler import oneri_servisi, skor_servisi
from app.veri.repolar import analiz_repo, kisisel_oneri_repo, oneri_repo, quiz_repo, skor_repo

ESKI_ANALIZ_GUN = 30
PAROLA_SEVIYE_AD = {"zayif": "Zayıf", "orta": "Orta", "guclu": "Güçlü"}
SKOR_SEVIYE_AD = {"riskli": "Riskli", "gelismeli": "Gelişmeli", "iyi": "İyi"}
DUSUS_ESIGI = 5


def _gun_farki(tarih_metni, simdi=None):
    """SQLite 'YYYY-MM-DD HH:MM:SS' (UTC) tarihinden bugüne kaç gün geçtiği."""
    if not tarih_metni:
        return None
    simdi = simdi or datetime.now(timezone.utc)
    tarih = datetime.strptime(tarih_metni[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    return (simdi - tarih).days


def bildirimler(con, kullanici_id, skor=None, simdi=None):
    """Kullanıcıya gösterilecek bildirimlerin listesi: [{tur, metin, baglanti}]."""
    skor = skor or skor_servisi.guvenlik_skoru(con, kullanici_id, kaydet=False)
    ist = analiz_repo.ozet_istatistik(con, kullanici_id)
    liste = []

    def ekle(tur, metin, baglanti=None):
        liste.append({"tur": tur, "metin": metin, "baglanti": baglanti})

    kontrol = analiz_repo.son_kontrol_edilenler(con, kullanici_id, limit=5)
    sizmis = sum(a["sizinti_durumu"] == "sizmis" for a in kontrol)
    if sizmis:
        ekle("tehlike", f"Son analizlerinizden {sizmis} tanesindeki parola veri sızıntılarında görülmüş. "
                        "Bu parolaları kullandığınız her hesapta değiştirin; ardından o analizleri geçmişten silebilirsiniz.",
             "rehber.html?konu=veri-sizintilari")

    onceki = skor_repo.onceki(con, kullanici_id)
    if skor["toplam"] is not None and onceki and onceki["toplam"] - skor["toplam"] >= DUSUS_ESIGI:
        ekle("uyari", f"Güvenlik skorunuz {onceki['toplam']} puandan {skor['toplam']} puana düştü.", "rapor.html")
    if skor["seviye"] == "riskli":
        ekle("uyari", "Güvenlik skorunuz riskli seviyede. Kişisel önerilerinize göz atın.", "oneri.html")

    gun = _gun_farki(ist["son_tarih"], simdi)
    if gun is not None and gun >= ESKI_ANALIZ_GUN:
        ekle("bilgi", f"Son parola analiziniz {gun} gün önce yapıldı. Parolalarınızı yeniden kontrol etmeye ne dersiniz?",
             "analiz.html")

    zayif = [k for k in quiz_repo.konu_basarisi(con, kullanici_id) if k["basari"] < oneri_servisi.ZAYIF_KONU_ESIGI]
    if zayif:
        en_zayif = min(zayif, key=lambda k: k["basari"])
        ekle("bilgi", f"Quizde '{en_zayif['baslik']}' konusunda zorlanıyorsunuz (%{int(en_zayif['basari'])}).",
             "rehber.html?konu=" + en_zayif["slug"])

    for b in skor["bilesenler"]:
        if b["tamamla"]:
            ekle("bilgi", f"{b['ad']} verisi eksik: {b['tamamla']['metin']}", b["tamamla"]["sayfa"])
    return liste


def _oneri_listesi(con, kullanici_id):
    """Son kişisel öneri; yoksa kural tabanlı adaylar (rapor her zaman bir öneri listesi içerir)."""
    son = kisisel_oneri_repo.son_oneri(con, kullanici_id)
    if son is not None:
        o = oneri_servisi.oneri_json(con, son)
        return {"kaynak": o["kaynak"], "tarih": o["tarih"], "ozet": o["ozet"], "maddeler": o["maddeler"]}
    profil = oneri_servisi.profil_olustur(con, kullanici_id)
    adaylar = oneri_servisi.aday_oneriler(profil)
    katalog = {o["kod"]: o for o in oneri_repo.rehber_baglantili_liste(con)}
    return {
        "kaynak": "kural", "tarih": None, "ozet": oneri_servisi.kural_ozeti(profil, adaylar),
        "maddeler": [{"oncelik": i, "kod": a["kod"], "baslik": katalog[a["kod"]]["baslik"],
                      "aciklama": oneri_servisi.kural_aciklamasi(a, katalog),
                      "rehber_slug": a["rehber_slug"] or katalog[a["kod"]]["rehber_slug"]}
                     for i, a in enumerate(adaylar, start=1)],
    }


def rapor_olustur(con, kullanici):
    """Farkındalık raporunun tüm verisi (API ve dışa aktarma aynı veriyi kullanır)."""
    kid = kullanici["id"]
    skor = skor_servisi.guvenlik_skoru(con, kid, kaydet=True)
    ist = analiz_repo.ozet_istatistik(con, kid)
    quiz = quiz_repo.ozet(con, kid)
    return {
        "olusturma_tarihi": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "surum": SURUM,
        "kullanici": {"ad_soyad": kullanici["ad_soyad"]},
        "skor": skor,
        "skor_gecmisi": [dict(r) for r in skor_repo.gecmis(con, kid, limit=30)],
        "analiz": {
            **{k: ist[k] for k in ist.keys()},
            "seviye_dagilimi": {s: analiz_repo.seviye_dagilimi(con, kid).get(s, 0) for s in ("zayif", "orta", "guclu")},
            "aylik_trend": [dict(r) for r in analiz_repo.aylik_trend(con, kid)],
        },
        "quiz": {**{k: quiz[k] for k in quiz.keys()},
                 "konu_basarisi": [dict(r) for r in quiz_repo.konu_basarisi(con, kid)]},
        "oneriler": _oneri_listesi(con, kid),
        "bildirimler": bildirimler(con, kid, skor),
    }


# ------------------------------------------------------------------ dışa aktarma

def csv_olustur(rapor):
    """Raporu bölümler hâlinde CSV'ye çevirir.
    Ayırıcı ';' ve başta UTF-8 BOM: Türkçe Excel dosyayı çift tıklayınca doğru sütunlarla ve
    doğru karakterlerle (ş, ğ, ı) açar."""
    cikti = io.StringIO()
    y = csv.writer(cikti, delimiter=";", lineterminator="\r\n")
    s = rapor["skor"]
    y.writerow(["Parola Güvenliği — Farkındalık Raporu"])
    y.writerow(["Oluşturulma", rapor["olusturma_tarihi"]])
    y.writerow(["Kullanıcı", rapor["kullanici"]["ad_soyad"]])
    y.writerow([])
    y.writerow(["GÜVENLİK SKORU"])
    y.writerow(["Toplam", s["toplam"] if s["toplam"] is not None else "yetersiz veri",
                "Seviye", SKOR_SEVIYE_AD.get(s["seviye"], "-")])
    y.writerow(["Bileşen", "Ağırlık (%)", "Puan", "Açıklama"])
    for b in s["bilesenler"]:
        y.writerow([b["ad"], b["agirlik"], "" if b["puan"] is None else b["puan"], b["aciklama"]])
    for k in s["kurallar"]:
        y.writerow(["Kural", k])
    y.writerow([])
    a = rapor["analiz"]
    y.writerow(["PAROLA ANALİZLERİ"])
    for etiket, anahtar in (("Kaydedilen analiz", "sayi"), ("Ortalama skor", "ortalama"), ("En düşük skor", "en_dusuk"),
                            ("En yüksek skor", "en_yuksek"), ("Ortalama uzunluk", "ortalama_uzunluk"),
                            ("Sızıntı kontrolü yapılan", "kontrol_edilen_sayisi"), ("Sızmış bulunan", "sizmis_sayisi")):
        y.writerow([etiket, "" if a[anahtar] is None else a[anahtar]])
    y.writerow(["Seviye", "Analiz sayısı"])
    for seviye, sayi in a["seviye_dagilimi"].items():
        y.writerow([PAROLA_SEVIYE_AD[seviye], sayi])
    y.writerow(["Ay", "Analiz sayısı", "Ortalama skor"])
    for r in a["aylik_trend"]:
        y.writerow([r["ay"], r["sayi"], r["ortalama"]])
    y.writerow([])
    y.writerow(["FARKINDALIK QUİZİ"])
    y.writerow(["Çözülen quiz", rapor["quiz"]["sayi"], "Ortalama", rapor["quiz"]["ortalama"] or "",
                "En iyi", rapor["quiz"]["en_iyi"] or ""])
    y.writerow(["Konu", "Doğru", "Soru", "Başarı (%)"])
    for k in rapor["quiz"]["konu_basarisi"]:
        y.writerow([k["baslik"], k["dogru_sayisi"], k["soru_sayisi"], int(k["basari"])])
    y.writerow([])
    y.writerow(["ÖNERİLER", "Kaynak: " + ("yapay zekâ" if rapor["oneriler"]["kaynak"] == "yapay_zeka" else "kural tabanlı")])
    for m in rapor["oneriler"]["maddeler"]:
        y.writerow([m["oncelik"], m["baslik"], m["aciklama"]])
    y.writerow([])
    y.writerow(["SKOR GEÇMİŞİ"])
    y.writerow(["Gün", "Toplam", "Parola", "Sızıntı", "Farkındalık", "Alışkanlık"])
    for r in rapor["skor_gecmisi"]:
        y.writerow([r["gun"], r["toplam"], *("" if r[k] is None else r[k]
                                             for k in ("parola", "sizinti", "farkindalik", "aliskanlik"))])
    return "﻿" + cikti.getvalue()


def json_olustur(rapor):
    return json.dumps(rapor, ensure_ascii=False, indent=2)
