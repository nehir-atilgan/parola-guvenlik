// Küçük, bağımlılıksız grafik yardımcıları (Hafta 11-12). Harici kütüphane kullanılmaz:
// grafikler SVG veya düz HTML/CSS ile çizilir, metinler textContent ile eklenir.

const SVG_NS = "http://www.w3.org/2000/svg";
const SEVIYE_RENK = { riskli: "#dc2626", gelismeli: "#d97706", iyi: "#16a34a" };
const SEVIYE_AD = { riskli: "Riskli", gelismeli: "Gelişmeli", iyi: "İyi" };

function svgEleman(ad, nitelikler = {}) {
  const e = document.createElementNS(SVG_NS, ad);
  Object.entries(nitelikler).forEach(([k, v]) => e.setAttribute(k, v));
  return e;
}

const grafik = {
  skorRengi(skor) {
    if (skor === null || skor === undefined) return "#94a3b8";
    return skor >= 75 ? SEVIYE_RENK.iyi : skor >= 50 ? SEVIYE_RENK.gelismeli : SEVIYE_RENK.riskli;
  },

  // Yarım daire gösterge (0-100). skor null ise gri ve "?".
  gosterge(svg, skor) {
    svg.innerHTML = "";
    const r = 80, cx = 100, cy = 100;
    const yay = (oran) => {
      const aci = Math.PI * (1 - oran);
      return [cx + r * Math.cos(aci), cy - r * Math.sin(aci)];
    };
    const [bx, by] = yay(0);
    const [sx, sy] = yay(1);
    svg.appendChild(svgEleman("path", { d: `M${bx},${by} A${r},${r} 0 0 1 ${sx},${sy}`, fill: "none",
      stroke: "#e4e7eb", "stroke-width": 16, "stroke-linecap": "round" }));
    if (skor !== null && skor > 0) {
      const [ex, ey] = yay(Math.min(skor, 100) / 100);
      svg.appendChild(svgEleman("path", { d: `M${bx},${by} A${r},${r} 0 0 1 ${ex},${ey}`, fill: "none",
        stroke: grafik.skorRengi(skor), "stroke-width": 16, "stroke-linecap": "round" }));
    }
    const metin = svgEleman("text", { x: cx, y: cy - 8, "text-anchor": "middle", "font-size": 40, "font-weight": 700, fill: "#1f2933" });
    metin.textContent = skor === null ? "?" : String(skor);
    svg.appendChild(metin);
  },

  // Yatay çubuklar: [{etiket, deger (0-100), metin, renk}]
  yatayCubuklar(kutu, satirlar) {
    kutu.innerHTML = "";
    satirlar.forEach((s) => {
      const satir = document.createElement("div");
      satir.className = "yc-satir";
      const etiket = document.createElement("span");
      etiket.className = "yc-etiket";
      etiket.textContent = s.etiket;
      etiket.title = s.etiket; // kısaltılan uzun etiketin tamamı fareyle görülebilir
      const ray = document.createElement("span");
      ray.className = "yc-ray";
      const dolgu = document.createElement("span");
      dolgu.className = "yc-dolgu";
      dolgu.style.width = Math.max(0, Math.min(100, s.deger || 0)) + "%";
      dolgu.style.background = s.renk || "var(--vurgu)";
      ray.appendChild(dolgu);
      const deger = document.createElement("span");
      deger.className = "yc-deger";
      deger.textContent = s.metin;
      satir.append(etiket, ray, deger);
      kutu.appendChild(satir);
    });
  },

  // Dikey sütunlar: [{etiket, deger, ust (sütun üstü metin)}], en büyük değer tam yükseklik
  sutunlar(kutu, veriler) {
    kutu.innerHTML = "";
    const enBuyuk = Math.max(1, ...veriler.map((v) => v.deger));
    veriler.forEach((v) => {
      const sutun = document.createElement("div");
      sutun.className = "sutun";
      const ust = document.createElement("span");
      ust.className = "sutun-ust";
      ust.textContent = v.ust;
      const cubuk = document.createElement("span");
      cubuk.className = "sutun-cubuk";
      cubuk.style.height = Math.round((v.deger / enBuyuk) * 100) + "%";
      cubuk.style.background = v.renk || "var(--vurgu)";
      const alt = document.createElement("span");
      alt.className = "sutun-alt";
      alt.textContent = v.etiket;
      sutun.append(ust, cubuk, alt);
      kutu.appendChild(sutun);
    });
  },

  // Çizgi grafik: noktalar [{etiket, deger}] (0-100 ölçeği), seviye bantları arka planda
  cizgi(kutu, noktalar) {
    kutu.innerHTML = "";
    if (noktalar.length === 0) {
      const p = document.createElement("p");
      p.className = "soluk";
      p.textContent = "Henüz skor geçmişi yok. Skor ilk kez hesaplandığında burada görünür.";
      kutu.appendChild(p);
      return;
    }
    const G = 600, Y = 180, sol = 34, sag = 30, ust = 10, alt = 26;
    const svg = svgEleman("svg", { viewBox: `0 0 ${G} ${Y}`, class: "cizgi-svg", preserveAspectRatio: "none" });
    const y = (d) => ust + (Y - ust - alt) * (1 - d / 100);
    const x = (i) => noktalar.length === 1 ? (sol + G - sag) / 2 : sol + (G - sol - sag) * (i / (noktalar.length - 1));
    [[0, 50, "#fef2f2"], [50, 75, "#fffbeb"], [75, 100, "#f0fdf4"]].forEach(([a, b, renk]) =>
      svg.appendChild(svgEleman("rect", { x: sol, y: y(b), width: G - sol - sag, height: y(a) - y(b), fill: renk })));
    [0, 50, 75, 100].forEach((d) => {
      const t = svgEleman("text", { x: sol - 6, y: y(d) + 4, "text-anchor": "end", "font-size": 11, fill: "#616e7c" });
      t.textContent = d;
      svg.appendChild(t);
    });
    const yol = noktalar.map((n, i) => `${i ? "L" : "M"}${x(i)},${y(n.deger)}`).join(" ");
    svg.appendChild(svgEleman("path", { d: yol, fill: "none", stroke: "#2563eb", "stroke-width": 2.5 }));
    const adim = Math.ceil(noktalar.length / 8);
    noktalar.forEach((n, i) => {
      const daire = svgEleman("circle", { cx: x(i), cy: y(n.deger), r: 4, fill: grafik.skorRengi(n.deger) });
      const baslik = svgEleman("title");
      baslik.textContent = `${n.etiket}: ${n.deger}`;
      daire.appendChild(baslik);
      svg.appendChild(daire);
      if (i % adim === 0 || i === noktalar.length - 1) {
        const t = svgEleman("text", { x: x(i), y: Y - 8, "text-anchor": "middle", "font-size": 11, fill: "#616e7c" });
        t.textContent = n.etiket;
        svg.appendChild(t);
      }
    });
    kutu.appendChild(svg);
  },
};
