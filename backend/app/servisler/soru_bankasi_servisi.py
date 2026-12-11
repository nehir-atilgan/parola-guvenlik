"""Quiz soru bankası yönetimi: yalnızca YÖNETİCİ soru ekler ve kaldırır.

Yetki kontrolü API katmanında (@rol_gerekli("yonetici")) yapılır; bu modül iş kurallarını uygular.

Kurallar
--------
1. Yeni soru: konu geçerli olmalı, soru metni 10-300, açıklama 10-500 karakter,
   tam 4 seçenek (her biri 1-150 karakter, birbirinden farklı) ve tam 1 doğru cevap.
2. Aynı metinde ikinci bir soru eklenemez.
3. Kaldırma:
   - Hiçbir quizde çıkmamış soru tamamen SİLİNİR.
   - Daha önce bir quizde çıkmış soru silinmez, PASİF yapılır (aktif=0). Böylece kullanıcıların
     geçmiş sonuçları ve soru soru geri bildirimleri bozulmaz; soru yeni quizlerde çıkmaz.
     Açık (devam eden) bir denemede bulunan soru o denemede görünmeye devam eder.
4. Banka quiz için yetersiz kalamaz: kaldırma sonrası en az SORU_SAYISI (10) aktif soru
   kalmalı ve her rehber konusunun en az 1 aktif sorusu olmalı (her quiz tüm konuları kapsar).
5. Pasif soru yeniden etkinleştirilebilir.
"""
import sqlite3

from app.servisler.quiz_servisi import SORU_SAYISI, QuizHatasi
from app.veri.repolar import quiz_repo

SECENEK_SAYISI = 4


def _metin(veri, alan, ad, en_az, en_cok):
    deger = veri.get(alan)
    if not isinstance(deger, str) or not deger.strip():
        raise QuizHatasi(f"{ad} boş olamaz.")
    deger = " ".join(deger.split())  # baştaki/sondaki ve tekrarlanan boşluklar temizlenir
    if not en_az <= len(deger) <= en_cok:
        raise QuizHatasi(f"{ad} {en_az}-{en_cok} karakter olmalıdır.")
    return deger


def _soru_json(r, secenekler):
    return {
        "id": r["id"],
        "metin": r["metin"],
        "aciklama": r["aciklama"],
        "aktif": bool(r["aktif"]),
        "kullanim_sayisi": r["kullanim_sayisi"],
        "konu": {"id": r["konu_id"], "slug": r["konu_slug"], "baslik": r["konu_baslik"]},
        "secenekler": [{"id": s["id"], "metin": s["metin"], "dogru": bool(s["dogru"])} for s in secenekler],
    }


def listele(con):
    sorular = quiz_repo.yonetici_sorulari(con)
    secenekler = {}
    for s in quiz_repo.secenekler(con, [r["id"] for r in sorular]):
        secenekler.setdefault(s["soru_id"], []).append(s)
    return [_soru_json(r, secenekler.get(r["id"], [])) for r in sorular]


def _tek_soru(con, soru_id):
    return next((s for s in listele(con) if s["id"] == soru_id), None)


def ekle(con, veri):
    if not isinstance(veri, dict):
        raise QuizHatasi("Geçersiz istek.")

    konu_id = veri.get("konu_id")
    if isinstance(konu_id, bool) or not isinstance(konu_id, int):
        raise QuizHatasi("Bir rehber konusu seçin.")
    if con.execute("SELECT 1 FROM rehber_konu WHERE id = ?", (konu_id,)).fetchone() is None:
        raise QuizHatasi("Seçilen rehber konusu bulunamadı.")

    metin = _metin(veri, "metin", "Soru metni", 10, 300)
    aciklama = _metin(veri, "aciklama", "Açıklama", 10, 500)

    secenekler = veri.get("secenekler")
    if not isinstance(secenekler, list) or len(secenekler) != SECENEK_SAYISI:
        raise QuizHatasi(f"Tam {SECENEK_SAYISI} seçenek girilmelidir.")
    temiz = [_metin({"s": s}, "s", f"{i}. seçenek", 1, 150) for i, s in enumerate(secenekler, start=1)]
    if len({s.casefold() for s in temiz}) != len(temiz):
        raise QuizHatasi("Seçenekler birbirinden farklı olmalıdır.")

    dogru = veri.get("dogru_index")
    if isinstance(dogru, bool) or not isinstance(dogru, int) or not 0 <= dogru < SECENEK_SAYISI:
        raise QuizHatasi("Doğru cevabı işaretleyin.")

    try:
        soru_id = quiz_repo.soru_ekle(con, konu_id, metin, aciklama, temiz, dogru)
    except sqlite3.IntegrityError:
        raise QuizHatasi("Bu metinde bir soru zaten var.", durum=409)
    return _tek_soru(con, soru_id)


def kaldir(con, soru_id):
    """Soruyu bankadan kaldırır. Dönüş: {"islem": "silindi" | "pasif"}."""
    soru = quiz_repo.soru_getir(con, soru_id)
    if soru is None:
        raise QuizHatasi("Soru bulunamadı.", durum=404)

    if soru["aktif"]:
        if quiz_repo.aktif_soru_sayisi(con) - 1 < SORU_SAYISI:
            raise QuizHatasi(
                f"Bu soru kaldırılamaz: quiz için en az {SORU_SAYISI} aktif soru gerekir. Önce yeni soru ekleyin.",
                durum=409,
            )
        if quiz_repo.aktif_soru_sayisi(con, soru["konu_id"]) - 1 < 1:
            raise QuizHatasi(
                "Bu soru kaldırılamaz: konunun son aktif sorusu. Her quiz tüm konuları kapsar; "
                "önce bu konuya yeni bir soru ekleyin.",
                durum=409,
            )

    if quiz_repo.soru_kullanimda_mi(con, soru_id):
        quiz_repo.soru_aktiflik_ayarla(con, soru_id, False)
        return {"islem": "pasif", "soru": _tek_soru(con, soru_id)}
    quiz_repo.soru_sil(con, soru_id)
    return {"islem": "silindi", "soru_id": soru_id}


def etkinlestir(con, soru_id):
    if quiz_repo.soru_getir(con, soru_id) is None:
        raise QuizHatasi("Soru bulunamadı.", durum=404)
    quiz_repo.soru_aktiflik_ayarla(con, soru_id, True)
    return _tek_soru(con, soru_id)
