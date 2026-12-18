"""Sızıntı Kontrolü uç noktası (Hafta 9).

GET /api/sizinti/<onek>    herkese açık: SHA-1 özetinin ilk 5 karakteriyle başlayan sızmış özetlerin
                           sonekleri ve görülme sayıları. Karşılaştırmayı TARAYICI yapar.

Bu uç nokta parola veya tam özet KABUL ETMEZ; yalnızca 5 karakterlik önek alır.
Kötüye kullanıma karşı IP başına dakikada SIZINTI_DAKIKA_SINIRI istek (aşılırsa 429).
"""
from flask import Blueprint, current_app, jsonify, request

from app.servisler import sizinti_kontrol
from app.servisler.sizinti_kontrol import SizintiHatasi

bp = Blueprint("sizinti", __name__, url_prefix="/api")


@bp.errorhandler(SizintiHatasi)
def sizinti_hatasi(hata):
    return jsonify(hata=hata.mesaj), hata.durum


def hiz_sinirini_kontrol_et():
    """İzin varsa True. İstemci adresi, canlıda ProxyFix sayesinde gerçek ziyaretçi IP'sidir."""
    return sizinti_kontrol.hiz_siniri.izin_ver(
        request.remote_addr or "bilinmiyor", current_app.config["SIZINTI_DAKIKA_SINIRI"]
    )


@bp.get("/sizinti/<onek>")
def onek_sorgusu(onek):
    onek = sizinti_kontrol.onek_dogrula(onek)  # geçersizse 400 (hız sınırından önce: bozuk istek sayılmaz)
    if not hiz_sinirini_kontrol_et():
        return jsonify(hata="Çok fazla sorgu yaptınız. Bir dakika bekleyip tekrar deneyin."), 429
    sonekler = sizinti_kontrol.onek_sorgula(onek)
    return jsonify(onek=onek, kayit_sayisi=len(sonekler), sonekler=sonekler)
