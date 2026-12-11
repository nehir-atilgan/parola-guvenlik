"""kisisel_oneri, kisisel_oneri_madde ve ai_gunluk tabloları için CRUD (Hafta 10)."""


def kaydet(con, kullanici_id, kaynak, model, ozet, maddeler):
    """CREATE: öneriyi ve maddelerini TEK İŞLEMDE kaydeder.

    maddeler: [{"kod", "aciklama", "rehber_slug"}, ...] öncelik sırasıyla.
    Katalogda olmayan bir kod gelirse INSERT ... SELECT satır üretmez; bu durumda
    işlem geri alınır (yarım öneri kalmaz).
    """
    with con:
        oneri_id = con.execute(
            "INSERT INTO kisisel_oneri (kullanici_id, kaynak, model, ozet) VALUES (?, ?, ?, ?)",
            (kullanici_id, kaynak, model, ozet),
        ).lastrowid
        for oncelik, m in enumerate(maddeler, start=1):
            eklenen = con.execute(
                """INSERT INTO kisisel_oneri_madde (oneri_id, katalog_id, oncelik, aciklama, rehber_slug)
                   SELECT ?, id, ?, ?, ? FROM oneri WHERE kod = ?""",
                (oneri_id, oncelik, m["aciklama"], m.get("rehber_slug"), m["kod"]),
            ).rowcount
            if eklenen != 1:
                raise ValueError(f"Katalogda olmayan öneri kodu: {m['kod']}")
    return oneri_id


def son_oneri(con, kullanici_id):
    """READ: kullanıcının en son kişisel önerisi (yoksa None)."""
    return con.execute(
        """SELECT * FROM kisisel_oneri WHERE kullanici_id = ?
           ORDER BY olusturma_tarihi DESC, id DESC LIMIT 1""",
        (kullanici_id,),
    ).fetchone()


def maddeler(con, oneri_id):
    """READ: önerinin maddeleri, katalog bilgisiyle birlikte (JOIN)."""
    return con.execute(
        """SELECT m.oncelik, o.kod, o.baslik, m.aciklama,
                  COALESCE(m.rehber_slug, k.slug) AS rehber_slug
           FROM kisisel_oneri_madde AS m
           JOIN oneri AS o ON o.id = m.katalog_id
           LEFT JOIN rehber_konu AS k ON k.id = o.rehber_konu_id
           WHERE m.oneri_id = ?
           ORDER BY m.oncelik""",
        (oneri_id,),
    ).fetchall()


# ------------------------------------------------------------------ yapay zekâ günlüğü

def gunluk_yaz(con, kullanici_id, amac, model, istem, durum, yanit=None, hata=None, sure_ms=0):
    """CREATE: her yapay zekâ çağrısı (başarılı ya da değil) kayda geçer."""
    imlec = con.execute(
        """INSERT INTO ai_gunluk (kullanici_id, amac, model, istem, yanit, durum, hata, sure_ms)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (kullanici_id, amac, model, istem, (yanit or "")[:4000] or None, durum, hata, max(0, int(sure_ms))),
    )
    con.commit()
    return imlec.lastrowid


def son_bir_saatteki_cagri_sayisi(con, kullanici_id, amac):
    """Maliyet ve kötüye kullanım sınırı için: son 60 dakikadaki üretim sayısı."""
    return con.execute(
        """SELECT COUNT(*) FROM ai_gunluk
           WHERE kullanici_id = ? AND amac = ? AND tarih > datetime('now', '-60 minutes')""",
        (kullanici_id, amac),
    ).fetchone()[0]


def gunluk_listele(con, kullanici_id=None, limit=50):
    """READ: günlük kayıtları, en yeni önce (yönetici tümünü, kullanıcı kendisininkini görür)."""
    if kullanici_id is None:
        return con.execute("SELECT * FROM ai_gunluk ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return con.execute(
        "SELECT * FROM ai_gunluk WHERE kullanici_id = ? ORDER BY id DESC LIMIT ?", (kullanici_id, limit)
    ).fetchall()
