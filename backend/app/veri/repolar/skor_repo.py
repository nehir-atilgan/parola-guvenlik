"""skor_gecmisi tablosu için CRUD (Hafta 11)."""

BILESENLER = ("parola", "sizinti", "farkindalik", "aliskanlik")


def gunluk_kaydet(con, kullanici_id, toplam, bilesenler, gun=None):
    """UPSERT: bugünün (veya verilen günün) skorunu yazar; aynı gün tekrar hesaplanırsa günceller."""
    con.execute(
        """INSERT INTO skor_gecmisi (kullanici_id, gun, toplam, parola, sizinti, farkindalik, aliskanlik)
           VALUES (?, COALESCE(?, date('now')), ?, ?, ?, ?, ?)
           ON CONFLICT (kullanici_id, gun) DO UPDATE SET
               toplam = excluded.toplam, parola = excluded.parola, sizinti = excluded.sizinti,
               farkindalik = excluded.farkindalik, aliskanlik = excluded.aliskanlik""",
        (kullanici_id, gun, toplam, *(bilesenler.get(b) for b in BILESENLER)),
    )
    con.commit()


def gecmis(con, kullanici_id, limit=30):
    """READ: son `limit` günün skorları, eskiden yeniye (grafik soldan sağa çizilir)."""
    return con.execute(
        """SELECT * FROM (
               SELECT gun, toplam, parola, sizinti, farkindalik, aliskanlik FROM skor_gecmisi
               WHERE kullanici_id = ? ORDER BY gun DESC LIMIT ?
           ) ORDER BY gun""",
        (kullanici_id, limit),
    ).fetchall()


def onceki(con, kullanici_id):
    """READ: bugünden önceki en son kayıt (skor düştü mü bildirimi için)."""
    return con.execute(
        """SELECT gun, toplam FROM skor_gecmisi
           WHERE kullanici_id = ? AND gun < date('now') ORDER BY gun DESC LIMIT 1""",
        (kullanici_id,),
    ).fetchone()
