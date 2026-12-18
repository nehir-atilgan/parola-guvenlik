// Kişisel Güvenlik Önerileri sayfası (Hafta 10).

const $ = (id) => document.getElementById(id);
const form = $("aliskanlik-formu");
const EVET_HAYIR = ["parola_yoneticisi", "sizintida_degistirir", "parola_paylasir"];
const SECMELI = ["iki_faktor", "tekrar_kullanim"];
const AI_DURUM = { basarili: "Yapay zekâ kullanıldı", gecersiz_cikti: "Yapay zekâ çıktısı geçersizdi → kural yöntemi",
  hata: "Yapay zekâ servisine ulaşılamadı → kural yöntemi", atlandi: "Yapay zekâ kullanılmadı → kural yöntemi" };

function mesajGoster(metin, tur) {
  $("mesaj").textContent = metin;
  $("mesaj").className = "mesaj " + tur;
  $("mesaj").hidden = false;
}

function eleman(etiket, metin, sinif) {
  const e = document.createElement(etiket);
  if (metin !== undefined) e.textContent = metin; // textContent: yapay zekâ metni HTML olarak işlenmez
  if (sinif) e.className = sinif;
  return e;
}

const tarihMetni = (t) => new Date(t.replace(" ", "T") + "Z").toLocaleString("tr-TR");

// ------------------------------------------------------------ alışkanlık formu

function formuDoldur(a) {
  if (!a) return;
  SECMELI.forEach((alan) => { form.querySelector(`input[name=${alan}][value=${a[alan]}]`).checked = true; });
  EVET_HAYIR.forEach((alan) => { form.querySelector(`input[name=${alan}][value=${a[alan] ? "evet" : "hayir"}]`).checked = true; });
  $("aliskanlik-tarih").textContent = "Son güncelleme: " + tarihMetni(a.guncelleme_tarihi);
  $("aliskanlik-tarih").hidden = false;
}

function formuOku() {
  const veri = {};
  for (const alan of [...SECMELI, ...EVET_HAYIR]) {
    const secili = form.querySelector(`input[name=${alan}]:checked`);
    if (!secili) return null;
    veri[alan] = EVET_HAYIR.includes(alan) ? secili.value === "evet" : secili.value;
  }
  return veri;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const veri = formuOku();
  if (!veri) return mesajGoster("Lütfen tüm soruları yanıtlayın.", "hata");
  const btn = form.querySelector("button[type=submit]");
  btn.disabled = true;
  try {
    formuDoldur(await api.aliskanlikKaydet(veri));
    mesajGoster("Alışkanlıklarınız kaydedildi. Şimdi kişisel öneri üretebilirsiniz.", "basari");
  } catch (hata) {
    mesajGoster(hata.message, "hata");
  } finally {
    btn.disabled = false;
  }
});

// ------------------------------------------------------------ öneri

function oneriGoster(o) {
  $("oneri-bos").hidden = !!o;
  $("oneri").hidden = !o;
  if (!o) return;
  const yz = o.kaynak === "yapay_zeka";
  $("kaynak").textContent = yz ? "🤖 Yapay zekâ ile kişiselleştirildi" : "📋 Kural tabanlı";
  $("kaynak").className = "rozet " + (yz ? "yz" : "");
  $("oneri-tarih").textContent = tarihMetni(o.tarih);
  $("ozet").textContent = o.ozet;
  $("seffaflik").textContent = "ℹ " + o.seffaflik;

  const liste = $("maddeler");
  liste.innerHTML = "";
  if (o.maddeler.length === 0) liste.appendChild(eleman("li", "Şu an için ek bir öneri yok. 👏"));
  o.maddeler.forEach((m) => {
    const li = document.createElement("li");
    li.append(eleman("strong", m.baslik), eleman("p", m.aciklama, "soluk kucuk"));
    if (m.rehber_slug) {
      const a = eleman("a", "Rehberde oku →", "kucuk");
      a.href = "rehber.html?konu=" + encodeURIComponent(m.rehber_slug);
      li.appendChild(a);
    }
    liste.appendChild(li);
  });
}

async function gunluguYukle() {
  const liste = $("gunluk");
  const kayitlar = await api.istek("/ai-gunluk");
  liste.innerHTML = "";
  if (kayitlar.length === 0) liste.appendChild(eleman("li", "Henüz kayıt yok.", "soluk"));
  kayitlar.forEach((k) => {
    const li = document.createElement("li");
    const d = document.createElement("details");
    d.append(eleman("summary", `${tarihMetni(k.tarih)} · ${AI_DURUM[k.durum] || k.durum} · ${k.model}`), eleman("pre", k.istem, "istem-kutu"));
    li.appendChild(d);
    liste.appendChild(li);
  });
}

$("uret").addEventListener("click", async () => {
  $("mesaj").hidden = true;
  const btn = $("uret");
  btn.disabled = true;
  btn.textContent = "Öneriler hazırlanıyor…";
  try {
    oneriGoster(await api.kisiselOneriUret());
    await gunluguYukle();
  } catch (hata) {
    mesajGoster(hata.message, "hata");
  } finally {
    btn.disabled = false;
    btn.textContent = "Kişisel öneri üret";
  }
});

(async () => {
  const sonuc = await oturum.sayfayiKoru();
  if (!sonuc) return;
  try {
    const [aliskanlik, oneri] = await Promise.all([api.aliskanlik(), api.kisiselOneri()]);
    formuDoldur(aliskanlik);
    oneriGoster(oneri);
    await gunluguYukle();
  } catch (hata) {
    mesajGoster(hata.message, "hata");
  }
  $("yukleniyor").hidden = true;
  $("icerik").hidden = false;
})();
