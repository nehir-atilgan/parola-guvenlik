"""Kişisel Güvenlik Önerisi uç noktaları (Hafta 10). Hepsi giriş gerektirir.

GET  /api/aliskanlik              🔒 kendi alışkanlık bilgileri (doldurulmadıysa null)
PUT  /api/aliskanlik              🔒 alışkanlık formunu kaydeder
GET  /api/oneri/kisisel           🔒 son kişisel öneri (yoksa null)
POST /api/oneri/kisisel           🔒 yeni kişisel öneri üretir (yapay zekâ veya yedek kural yöntemi)
GET  /api/ai-gunluk               🔒 kendi yapay zekâ çağrılarının kaydı (şeffaflık)
GET  /api/yonetici/ai-gunluk      🔒 yönetici: tüm yapay zekâ çağrıları
"""
from flask import Blueprint, g, jsonify, request

from app.api.yetki import giris_gerekli, rol_gerekli
from app.servisler import oneri_servisi
from app.servisler.oneri_servisi import OneriHatasi
from app.veri import get_db
from app.veri.repolar import aliskanlik_repo, kisisel_oneri_repo

bp = Blueprint("kisisel", __name__, url_prefix="/api")


@bp.errorhandler(OneriHatasi)
def oneri_hatasi(hata):
    return jsonify(hata=hata.mesaj), hata.durum


@bp.get("/aliskanlik")
@giris_gerekli
def aliskanlik_getir():
    return jsonify(oneri_servisi.aliskanlik_json(aliskanlik_repo.getir(get_db(), g.kullanici["id"])))


@bp.put("/aliskanlik")
@giris_gerekli
def aliskanlik_kaydet():
    temiz = oneri_servisi.aliskanlik_dogrula(request.get_json(silent=True))
    satir = aliskanlik_repo.kaydet(get_db(), g.kullanici["id"], temiz)
    return jsonify(oneri_servisi.aliskanlik_json(satir))


@bp.get("/oneri/kisisel")
@giris_gerekli
def kisisel_oneri_getir():
    con = get_db()
    return jsonify(oneri_servisi.oneri_json(con, kisisel_oneri_repo.son_oneri(con, g.kullanici["id"])))


@bp.post("/oneri/kisisel")
@giris_gerekli
def kisisel_oneri_uret():
    con = get_db()
    oneri_servisi.kisisel_oneri_uret(con, g.kullanici["id"])
    return jsonify(oneri_servisi.oneri_json(con, kisisel_oneri_repo.son_oneri(con, g.kullanici["id"]))), 201


def _gunluk_json(r, yonetici=False):
    veri = {"id": r["id"], "tarih": r["tarih"], "amac": r["amac"], "model": r["model"], "durum": r["durum"],
            "hata": r["hata"], "sure_ms": r["sure_ms"], "istem": r["istem"], "yanit": r["yanit"]}
    if yonetici:
        veri["kullanici_id"] = r["kullanici_id"]
    return veri


@bp.get("/ai-gunluk")
@giris_gerekli
def ai_gunlugum():
    return jsonify([_gunluk_json(r) for r in kisisel_oneri_repo.gunluk_listele(get_db(), g.kullanici["id"], limit=20)])


@bp.get("/yonetici/ai-gunluk")
@rol_gerekli("yonetici")
def ai_gunluk_tumu():
    return jsonify([_gunluk_json(r, yonetici=True) for r in kisisel_oneri_repo.gunluk_listele(get_db(), limit=100)])
