// Sızıntı Kontrolü sayfası (Hafta 9).
// Parola TARAYICIDAN ÇIKMAZ: SHA-1 özeti burada alınır, sunucuya yalnızca ilk 5 karakter gider,
// dönen listeyle karşılaştırma da burada yapılır.

const $ = (id) => document.getElementById(id);
const girdi = $("parola");

function mesajGoster(metin, tur) {
  $("mesaj").textContent = metin;
  $("mesaj").className = "mesaj " + tur;
  $("mesaj").hidden = false;
}

// Web Crypto API ile SHA-1 (büyük harfli onaltılık metin)
async function sha1(metin) {
  if (!window.crypto || !crypto.subtle) {
    throw new Error("Tarayıcınız güvenli özet hesaplamayı desteklemiyor. Sayfayı https:// veya 127.0.0.1 adresinden açın.");
  }
  const tampon = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(metin));
  return Array.from(new Uint8Array(tampon)).map((b) => b.toString(16).padStart(2, "0")).join("").toUpperCase();
}

function sonucGoster(sayi) {
  const kutu = $("sonuc-kutu");
  if (sayi > 0) {
    kutu.className = "sizinti-sonuc sizmis";
    $("sonuc-baslik").textContent = "⚠ Bu parola sızıntılarda görülmüş";
    $("sonuc-metin").textContent =
      `Bu parola bilinen veri sızıntılarında ${sayi.toLocaleString("tr-TR")} kez görülmüş. ` +
      "Saldırganlar bu listeleri ilk önce dener. Bu parolayı kullandığınız her hesapta hemen değiştirin.";
    $("sonuc-baglanti").hidden = false;
  } else {
    kutu.className = "sizinti-sonuc temiz";
    $("sonuc-baslik").textContent = "✓ Bilinen sızıntılarda bulunamadı";
    $("sonuc-metin").textContent =
      "Bu parola bilinen sızıntı veritabanında yok. Bu, parolanın güçlü olduğu anlamına gelmez; " +
      "gücünü Parola Analizi sayfasında ölçebilirsiniz.";
    $("sonuc-baglanti").hidden = true;
  }
  $("sonuc").hidden = false;
}

$("goster").addEventListener("click", () => {
  const gizli = girdi.type === "password";
  girdi.type = gizli ? "text" : "password";
  $("goster").textContent = gizli ? "Gizle" : "Göster";
  $("goster").setAttribute("aria-pressed", String(gizli));
});

$("sizinti-formu").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("mesaj").hidden = true;
  $("sonuc").hidden = true;
  if (!girdi.value) return mesajGoster("Kontrol için bir parola girin.", "hata");

  const btn = e.target.querySelector("button[type=submit]");
  btn.disabled = true;
  btn.textContent = "Kontrol ediliyor…";
  try {
    const ozet = await sha1(girdi.value);
    const onek = ozet.slice(0, 5);
    const sonek = ozet.slice(5);
    $("onek-goster").textContent = onek; // kullanıcı gönderilen tek bilginin bu olduğunu görür

    const yanit = await api.sizintiOnek(onek);
    $("liste-boyutu").textContent = yanit.kayit_sayisi.toLocaleString("tr-TR");
    sonucGoster(yanit.sonekler[sonek] || 0);
  } catch (hata) {
    mesajGoster(hata.message, "hata");
  } finally {
    btn.disabled = false;
    btn.textContent = "Kontrol et";
  }
});
