from flask import Blueprint, jsonify

from app.config import SURUM
from app.veri import get_db
from app.veri.repolar import oneri_repo

bp = Blueprint("api", __name__, url_prefix="/api")

# Sitenin modülleri (ana sayfadaki kartlar). "giris": True olanlar için hesap gerekir.
MODULLER = [
    {"kod": "analiz", "ad": "Parola Gücü Analizi", "aciklama": "Parolanızın ne kadar güçlü olduğunu ölçün.", "sayfa": "analiz.html", "giris": False},
    {"kod": "sizinti", "ad": "Sızıntı Kontrolü", "aciklama": "Parolanız bilinen veri sızıntılarında var mı?", "sayfa": "sizinti.html", "giris": False},
    {"kod": "rehber", "ad": "Farkındalık Rehberi", "aciklama": "Güçlü parola, 2FA, oltalama ve daha fazlası.", "sayfa": "rehber.html", "giris": False},
    {"kod": "quiz", "ad": "Farkındalık Quizi", "aciklama": "10 soruda bilginizi test edin.", "sayfa": "quiz.html", "giris": True},
    {"kod": "oneri", "ad": "Kişisel Öneriler", "aciklama": "Alışkanlıklarınıza göre yapay zekâ destekli öneriler.", "sayfa": "oneri.html", "giris": True},
    {"kod": "rapor", "ad": "Güvenlik Skoru ve Rapor", "aciklama": "Güvenlik durumunuzu tek sayfada görün, raporu indirin.", "sayfa": "rapor.html", "giris": True},
]


@bp.get("/saglik")
def saglik():
    """Backend'in ve veritabanının çalıştığını gösteren basit kontrol."""
    get_db().execute("SELECT 1")
    return jsonify(durum="calisiyor", veritabani="bagli", surum=SURUM)


@bp.get("/moduller")
def moduller():
    return jsonify(MODULLER)


@bp.get("/oneriler")
def oneriler():
    """Veritabanındaki öneri kataloğu (veri erişim katmanının uçtan uca çalıştığını gösterir)."""
    return jsonify([dict(o) for o in oneri_repo.listele(get_db())])
