"""Sentetik (uydurma) örnek veri üretir.

KVKK uyumu:
- Gerçek kişi adı, gerçek e-posta veya gerçek parola KULLANILMAZ.
- Adlar "Test Kullanıcı N", e-postalar ayrılmış `.test` alan adındadır (gerçek posta alamaz).
- Analiz kayıtları gerçek parolalardan değil, rastgele üretilmiş ölçümlerden oluşur.
- Rastgelelik sabit tohumla (seed=42) üretilir: her çalıştırmada aynı veri oluşur.
- Hafta 9-12: analizlere sızıntı durumu ve son 5 aya yayılmış tarihler, kullanıcılara alışkanlık
  bilgisi, demo kullanıcıya gerçek quiz denemeleri ve 14 günlük skor geçmişi eklenir
  (rapor ve skor sayfaları ilk açılışta boş görünmesin diye).
"""
import random

from werkzeug.security import generate_password_hash

from app.servisler import quiz_servisi, skor_servisi
from app.servisler.parola_analiz import entropi_hesapla, oneri_kodlari_sec, seviye_belirle
from app.veri.repolar import aliskanlik_repo, analiz_repo, kullanici_repo, quiz_repo, skor_repo

KULLANICI_SAYISI = 8

# Arayüzü denemek için parolası bilinen iki DEMO hesabı (yalnızca yerel geliştirme içindir).
DEMO_HESAPLARI = [
    {"ad_soyad": "Demo Yönetici", "eposta": "yonetici@ornek.test", "parola": "Yonetici123", "rol": "yonetici"},
    {"ad_soyad": "Demo Kullanıcı", "eposta": "kullanici@ornek.test", "parola": "Kullanici123", "rol": "kullanici"},
]


def yukle(con, tohum=42):
    """Örnek veriyi yükler. Tablolarda zaten kullanıcı varsa hiçbir şey yapmaz."""
    if con.execute("SELECT COUNT(*) FROM kullanici").fetchone()[0] > 0:
        return {"durum": "atlandi", "neden": "veritabanında zaten kullanıcı var"}

    rnd = random.Random(tohum)
    sayac = {"kullanici": 0, "analiz": 0, "analiz_oneri": 0, "quiz": 0, "aliskanlik": 0, "skor_gecmisi": 0}

    hesaplar = [
        (h["ad_soyad"], h["eposta"], h["parola"], h["rol"]) for h in DEMO_HESAPLARI
    ] + [
        (f"Test Kullanıcı {n}", f"test{n}@ornek.test", f"OrnekGiris-{n}-{rnd.random()}", "kullanici")
        for n in range(1, KULLANICI_SAYISI + 1)
    ]

    for ad_soyad, eposta, parola, rol in hesaplar:
        kid = kullanici_repo.olustur(con, ad_soyad, eposta, generate_password_hash(parola), rol)
        sayac["kullanici"] += 1

        for _ in range(rnd.randint(1, 4)):
            uzunluk = rnd.randint(5, 20)
            ozellik = {k: rnd.random() < 0.6 for k in ("buyuk_harf", "kucuk_harf", "rakam", "ozel_karakter")}
            skor = min(100, uzunluk * 4 + 8 * sum(ozellik.values()))
            sizinti = rnd.choice([0, 0, 0, rnd.randint(1, 250000)]) if skor < 60 else 0
            kontrol = sizinti > 0 or rnd.random() < 0.6
            # Seviye, entropi ve öneriler gerçek analiz modülüyle aynı kurallarla belirlenir.
            olcum = {"uzunluk": uzunluk, "guc_skoru": skor, "guc_seviyesi": seviye_belirle(skor),
                     "sizinti_sayisi": sizinti, "entropi_bit": entropi_hesapla(uzunluk, ozellik),
                     "sizinti_durumu": ("sizmis" if sizinti else "temiz") if kontrol else "yapilmadi", **ozellik}
            kodlar = oneri_kodlari_sec(olcum)
            aid = analiz_repo.onerileriyle_kaydet(con, kid, olcum, kodlar)
            gun_once = rnd.randint(0, 150)
            con.execute("UPDATE analiz_kaydi SET analiz_tarihi = datetime('now', ?) WHERE id = ?",
                        (f"-{gun_once} days", aid))
            sayac["analiz"] += 1
            sayac["analiz_oneri"] += len(kodlar)

        for _ in range(rnd.randint(0, 2)):
            soru = 10
            quiz_repo.olustur(con, kid, rnd.randint(3, soru), soru)
            sayac["quiz"] += 1

        if rol == "yonetici" or rnd.random() < 0.7:
            aliskanlik_repo.kaydet(con, kid, {
                "iki_faktor": rnd.choice(["hepsi", "bazilari", "hicbiri"]),
                "parola_yoneticisi": rnd.random() < 0.4,
                "tekrar_kullanim": rnd.choice(["hic", "bazen", "sik"]),
                "sizintida_degistirir": rnd.random() < 0.6,
                "parola_paylasir": rnd.random() < 0.3,
            })
            sayac["aliskanlik"] += 1
    con.commit()

    demo = kullanici_repo.eposta_ile_getir(con, DEMO_HESAPLARI[1]["eposta"])
    sayac["quiz"] += _demo_quizleri(con, demo["id"], rnd)
    sayac["skor_gecmisi"] += _demo_skor_gecmisi(con, demo["id"], rnd)
    return {"durum": "yuklendi", **sayac}


def _demo_quizleri(con, kullanici_id, rnd):
    """Demo kullanıcıya gerçek quiz akışıyla (deneme + cevaplar) iki deneme ekler:
    raporun "konu bazında başarı" grafiği ve kişisel önerinin "zorlanılan konu" kuralı için."""
    sorular = [(s["id"], s["konu_id"]) for s in quiz_repo.aktif_sorular(con)]
    for basari_orani in (0.5, 0.7):
        secilen = quiz_servisi.soru_sec(sorular, rnd=rnd)
        deneme_id = quiz_repo.deneme_olustur(con, kullanici_id, secilen, quiz_servisi.SURE_DAKIKA)
        secenekler = {}
        for s in quiz_repo.secenekler(con, secilen):
            secenekler.setdefault(s["soru_id"], []).append(s)
        cevaplar = {}
        for soru_id, liste in secenekler.items():
            dogru_mu = rnd.random() < basari_orani  # önce bu soru doğru mu yanlış mı cevaplanacak, sonra seçenek
            secenek = rnd.choice([s for s in liste if bool(s["dogru"]) == dogru_mu])
            cevaplar[soru_id] = (secenek["id"], dogru_mu)
        dogru = sum(d for _, d in cevaplar.values())
        quiz_repo.deneme_tamamla(con, deneme_id, kullanici_id, cevaplar, dogru, len(secilen))
    return 2


def _demo_skor_gecmisi(con, kullanici_id, rnd):
    """Son 14 günün skor geçmişi: bugünkü gerçek skora doğru yavaşça yükselen bir eğri."""
    bugun = skor_servisi.guvenlik_skoru(con, kullanici_id, kaydet=True)
    if bugun["toplam"] is None:
        return 0
    for gun in range(14, 0, -1):
        toplam = max(5, min(100, bugun["toplam"] - gun * 2 + rnd.randint(-4, 4)))
        # Gün, SQLite'ın UTC takvimiyle hesaplanır (date('now') ile aynı kaynak). Python'un
        # date.today() yerel saati kullanır; Türkiye'de gece 00-03 arası bir gün ileride olur ve
        # "dün" diye yazılan kayıt bugünün gerçek skorunun üzerine yazılırdı (hata listesi H-15).
        tarih = con.execute("SELECT date('now', ?)", (f"-{gun} days",)).fetchone()[0]
        skor_repo.gunluk_kaydet(con, kullanici_id, toplam, {}, gun=tarih)
    return 15
