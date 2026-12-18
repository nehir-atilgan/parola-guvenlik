"""aliskanlik tablosu için CRUD (Hafta 10). Kullanıcı başına tek satır (1-1 ilişki)."""

ALANLAR = ("iki_faktor", "parola_yoneticisi", "tekrar_kullanim", "sizintida_degistirir", "parola_paylasir")


def getir(con, kullanici_id):
    """READ: kullanıcının alışkanlıkları (form hiç doldurulmadıysa None)."""
    return con.execute("SELECT * FROM aliskanlik WHERE kullanici_id = ?", (kullanici_id,)).fetchone()


def kaydet(con, kullanici_id, veri):
    """CREATE veya UPDATE (UPSERT): satır yoksa ekler, varsa günceller.
    veri: ALANLAR'daki anahtarları içeren, servis katmanında doğrulanmış sözlük."""
    con.execute(
        """INSERT INTO aliskanlik (kullanici_id, iki_faktor, parola_yoneticisi, tekrar_kullanim,
                                   sizintida_degistirir, parola_paylasir)
           VALUES (?, ?, ?, ?, ?, ?)
           ON CONFLICT (kullanici_id) DO UPDATE SET
               iki_faktor = excluded.iki_faktor,
               parola_yoneticisi = excluded.parola_yoneticisi,
               tekrar_kullanim = excluded.tekrar_kullanim,
               sizintida_degistirir = excluded.sizintida_degistirir,
               parola_paylasir = excluded.parola_paylasir,
               guncelleme_tarihi = datetime('now')""",
        (kullanici_id, veri["iki_faktor"], int(veri["parola_yoneticisi"]), veri["tekrar_kullanim"],
         int(veri["sizintida_degistirir"]), int(veri["parola_paylasir"])),
    )
    con.commit()
    return getir(con, kullanici_id)


def sil(con, kullanici_id):
    imlec = con.execute("DELETE FROM aliskanlik WHERE kullanici_id = ?", (kullanici_id,))
    con.commit()
    return imlec.rowcount
