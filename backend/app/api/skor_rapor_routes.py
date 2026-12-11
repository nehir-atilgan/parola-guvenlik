"""Kişisel Güvenlik Skoru (Hafta 11) ve Farkındalık Raporu (Hafta 12) uç noktaları. Hepsi giriş gerektirir.

GET /api/skor                          🔒 güncel skor ve bileşenleri (bugünün skoru geçmişe yazılır)
GET /api/skor/gecmis                   🔒 son 30 günün skorları (trend)
GET /api/bildirimler                   🔒 dikkat edilmesi gereken durumlar
GET /api/rapor                         🔒 farkındalık raporunun tamamı
GET /api/rapor/disari-aktar?bicim=csv  🔒 raporu dosya olarak indirir (csv veya json)
"""
from datetime import date

from flask import Blueprint, Response, g, jsonify, request

from app.api.yetki import giris_gerekli
from app.servisler import rapor_servisi, skor_servisi
from app.veri import get_db
from app.veri.repolar import skor_repo

bp = Blueprint("skor_rapor", __name__, url_prefix="/api")


@bp.get("/skor")
@giris_gerekli
def skor():
    return jsonify(skor_servisi.guvenlik_skoru(get_db(), g.kullanici["id"]))


@bp.get("/skor/gecmis")
@giris_gerekli
def skor_gecmisi():
    return jsonify([dict(r) for r in skor_repo.gecmis(get_db(), g.kullanici["id"])])


@bp.get("/bildirimler")
@giris_gerekli
def bildirimler():
    return jsonify(rapor_servisi.bildirimler(get_db(), g.kullanici["id"]))


@bp.get("/rapor")
@giris_gerekli
def rapor():
    return jsonify(rapor_servisi.rapor_olustur(get_db(), g.kullanici))


@bp.get("/rapor/disari-aktar")
@giris_gerekli
def disari_aktar():
    bicim = request.args.get("bicim", "csv")
    if bicim not in ("csv", "json"):
        return jsonify(hata="Desteklenen biçimler: csv, json."), 400
    veri = rapor_servisi.rapor_olustur(get_db(), g.kullanici)
    dosya = f"farkindalik-raporu-{date.today().isoformat()}.{bicim}"
    if bicim == "csv":
        govde, tur = rapor_servisi.csv_olustur(veri), "text/csv; charset=utf-8"
    else:
        govde, tur = rapor_servisi.json_olustur(veri), "application/json; charset=utf-8"
    return Response(govde, mimetype=tur.split(";")[0], headers={
        "Content-Type": tur,
        "Content-Disposition": f'attachment; filename="{dosya}"',
    })
