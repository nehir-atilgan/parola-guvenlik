// Farkındalık Raporu sayfası (Hafta 11-12): skor, metrikler, öneriler, bildirimler, dışa aktarma.

const $ = (id) => document.getElementById(id);
const SEVIYE = { zayif: "Zayıf", orta: "Orta", guclu: "Güçlü" };
const SEVIYE_RENGI = { zayif: "#dc2626", orta: "#f59e0b", guclu: "#16a34a" };
const BILDIRIM_SIMGE = { tehlike: "⚠", uyari: "!", bilgi: "ℹ" };

function el(etiket, metin, sinif) {
  const e = document.createElement(etiket);
  if (metin !== undefined && metin !== null) e.textContent = metin;
  if (sinif) e.className = sinif;
  return e;
}

const ayAdi = (ay) => {
  const [yil, a] = ay.split("-");
  return new Date(+yil, +a - 1, 1).toLocaleDateString("tr-TR", { month: "short", year: "2-digit" });
};
const gunAdi = (gun) => new Date(gun + "T00:00:00").toLocaleDateString("tr-TR", { day: "numeric", month: "short" });

function bildirimleriGoster(liste) {
  const ul = $("bildirimler");
  ul.innerHTML = "";
  liste.forEach((b) => {
    const li = el("li", null, "bildirim " + b.tur);
    li.append(el("span", BILDIRIM_SIMGE[b.tur], "bildirim-simge"), el("span", b.metin));
    if (b.baglanti) {
      const a = el("a", "Git →", "yazdirma-yok");
      a.href = b.baglanti;
      li.appendChild(a);
    }
    ul.appendChild(li);
  });
}

function skoruGoster(skor, gecmis) {
  grafik.gosterge($("gosterge"), skor.toplam);
  $("gosterge-metin").textContent = skor.toplam === null
    ? skor.mesaj
    : `${SEVIYE_AD[skor.seviye]} seviye (${skor.toplam}/100)`;
  $("gosterge-metin").style.color = grafik.skorRengi(skor.toplam);

  const ul = $("bilesenler");
  ul.innerHTML = "";
  skor.bilesenler.forEach((b) => {
    const li = el("li", null, "bilesen" + (b.puan === null ? " eksik" : ""));
    const ust = el("div", null, "bilesen-ust");
    ust.append(el("strong", b.ad), el("span", b.puan === null ? "veri yok" : `${b.puan}/100 · ağırlık %${b.etkin_agirlik}`, "soluk kucuk"));
    const ray = el("div", null, "cubuk ince");
    const dolgu = el("div");
    dolgu.style.width = (b.puan || 0) + "%";
    dolgu.style.background = grafik.skorRengi(b.puan);
    ray.appendChild(dolgu);
    li.append(ust, ray);
    if (b.tamamla) {
      const a = el("a", b.tamamla.metin + " →", "kucuk");
      a.href = b.tamamla.sayfa;
      li.appendChild(a);
    } else {
      li.appendChild(el("p", b.aciklama, "soluk kucuk"));
    }
    ul.appendChild(li);
  });
  const kurallar = $("skor-kurallar");
  kurallar.innerHTML = "";
  skor.kurallar.forEach((k) => kurallar.appendChild(el("li", "Kural: " + k)));

  grafik.cizgi($("trend"), gecmis.map((g) => ({ etiket: gunAdi(g.gun), deger: g.toplam })));
}

function metrikleriGoster(r) {
  const a = r.analiz;
  $("m-sayi").textContent = a.sayi;
  $("m-ort").textContent = a.sayi ? `${a.ortalama}/100` : "–";
  $("m-aralik").textContent = a.sayi ? `En düşük ${a.en_dusuk} · en yüksek ${a.en_yuksek} · ort. ${a.ortalama_uzunluk} karakter` : "";
  $("m-sizinti").textContent = a.kontrol_edilen_sayisi ? `${a.sizmis_sayisi || 0} sızmış` : "–";
  $("m-sizinti-not").textContent = a.kontrol_edilen_sayisi ? `${a.kontrol_edilen_sayisi} analizde kontrol edildi` : "Henüz sızıntı kontrolü yapılmadı";
  $("m-quiz").textContent = r.quiz.sayi ? `${r.quiz.en_iyi}/100` : "–";
  $("m-quiz-not").textContent = r.quiz.sayi ? `En iyi puan · ${r.quiz.sayi} quiz, ortalama ${r.quiz.ortalama}` : "Henüz quiz çözülmedi";

  const toplam = a.sayi || 1;
  grafik.yatayCubuklar($("dagilim"), ["zayif", "orta", "guclu"].map((s) => ({
    etiket: SEVIYE[s], deger: (100 * a.seviye_dagilimi[s]) / toplam, metin: String(a.seviye_dagilimi[s]), renk: SEVIYE_RENGI[s],
  })));
  grafik.yatayCubuklar($("karakter"), [["Küçük harf", "kucuk_harf_orani"], ["Büyük harf", "buyuk_harf_orani"],
    ["Rakam", "rakam_orani"], ["Özel karakter", "ozel_karakter_orani"]].map(([etiket, k]) => ({
    etiket, deger: a[k] || 0, metin: a.sayi ? `%${a[k]}` : "–",
  })));

  const konular = r.quiz.konu_basarisi;
  $("konular-bos").hidden = konular.length > 0;
  grafik.yatayCubuklar($("konular"), konular.map((k) => ({
    etiket: k.baslik, deger: k.basari, metin: `%${k.basari} (${k.dogru_sayisi}/${k.soru_sayisi})`, renk: grafik.skorRengi(k.basari),
  })));

  $("aylik-bos").hidden = a.aylik_trend.length > 0;
  grafik.sutunlar($("aylik"), a.aylik_trend.map((m) => ({
    etiket: ayAdi(m.ay), deger: m.sayi, ust: `${m.sayi} · ort ${m.ortalama}`, renk: grafik.skorRengi(m.ortalama),
  })));
}

function onerileriGoster(o) {
  $("oneri-kaynak").textContent = o.kaynak === "yapay_zeka"
    ? "🤖 Yapay zekâ ile kişiselleştirilmiş öneriler" + (o.tarih ? " · " + new Date(o.tarih.replace(" ", "T") + "Z").toLocaleDateString("tr-TR") : "")
    : "📋 Kural tabanlı öneriler";
  $("oneri-ozet").textContent = o.ozet;
  const ol = $("oneriler");
  ol.innerHTML = "";
  o.maddeler.forEach((m) => {
    const li = el("li");
    li.append(el("strong", m.baslik), el("p", m.aciklama, "soluk kucuk"));
    if (m.rehber_slug) {
      const a = el("a", "Rehberde oku →", "kucuk yazdirma-yok");
      a.href = "rehber.html?konu=" + encodeURIComponent(m.rehber_slug);
      li.appendChild(a);
    }
    ol.appendChild(li);
  });
}

document.querySelectorAll("[data-bicim]").forEach((btn) =>
  btn.addEventListener("click", async () => {
    btn.disabled = true;
    try {
      const { blob, ad } = await api.disariAktar(btn.dataset.bicim);
      const url = URL.createObjectURL(blob);
      const a = el("a");
      a.href = url;
      a.download = ad;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (hata) {
      $("mesaj").textContent = hata.message;
      $("mesaj").hidden = false;
    } finally {
      btn.disabled = false;
    }
  }));
$("yazdir").addEventListener("click", () => window.print());

(async () => {
  const sonuc = await oturum.sayfayiKoru();
  if (!sonuc) return;
  try {
    const r = await api.rapor();
    $("kim").textContent = r.kullanici.ad_soyad;
    $("tarih").textContent = r.olusturma_tarihi;
    bildirimleriGoster(r.bildirimler);
    skoruGoster(r.skor, r.skor_gecmisi);
    metrikleriGoster(r);
    onerileriGoster(r.oneriler);
    $("icerik").hidden = false;
  } catch (hata) {
    $("mesaj").textContent = hata.message;
    $("mesaj").hidden = false;
  }
  $("yukleniyor").hidden = true;
})();
