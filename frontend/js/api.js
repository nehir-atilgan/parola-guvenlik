// Backend ile konuşan tek dosya. Sayfalar backend'e doğrudan değil, bu fonksiyonlar üzerinden erişir.

class ApiHatasi extends Error {
  constructor(mesaj, durum) {
    super(mesaj);
    this.durum = durum; // 401: giriş yok/süre doldu, 403: yetki yok
  }
}

const api = {
  async istek(yol, { yontem = "GET", govde } = {}) {
    const basliklar = {};
    // Content-Type yalnızca gövde gönderilirken eklenir (gereksiz CORS ön-isteğini önler).
    if (govde !== undefined) basliklar["Content-Type"] = "application/json";
    const token = oturum.token();
    if (token) basliklar["Authorization"] = "Bearer " + token;

    const yanit = await fetch(API_URL + yol, {
      method: yontem,
      headers: basliklar,
      body: govde !== undefined ? JSON.stringify(govde) : undefined,
    });
    const veri = await yanit.json().catch(() => ({}));
    if (!yanit.ok) throw new ApiHatasi(veri.hata || "Sunucu hatası: " + yanit.status, yanit.status);
    return veri;
  },

  saglik: () => api.istek("/saglik"),
  moduller: () => api.istek("/moduller"),

  // Kimlik doğrulama
  kayit: (ad_soyad, eposta, parola) => api.istek("/kayit", { yontem: "POST", govde: { ad_soyad, eposta, parola } }),
  giris: (eposta, parola) => api.istek("/giris", { yontem: "POST", govde: { eposta, parola } }),
  cikis: () => api.istek("/cikis", { yontem: "POST" }),
  ben: () => api.istek("/ben"),

  // Parola Gücü Analizi
  analiz: (parola, kaydet = false, sizinti_kontrol = false) =>
    api.istek("/analiz", { yontem: "POST", govde: { parola, kaydet, sizinti_kontrol } }),
  analizlerim: () => api.istek("/analizler"),
  analizSil: (id) => api.istek(`/analizler/${id}`, { yontem: "DELETE" }),

  // Sızıntı Kontrolü (Hafta 9): yalnızca SHA-1 özetinin ilk 5 karakteri gönderilir
  sizintiOnek: (onek) => api.istek("/sizinti/" + encodeURIComponent(onek)),

  // Kişisel Güvenlik Önerisi (Hafta 10)
  aliskanlik: () => api.istek("/aliskanlik"),
  aliskanlikKaydet: (veri) => api.istek("/aliskanlik", { yontem: "PUT", govde: veri }),
  kisiselOneri: () => api.istek("/oneri/kisisel"),
  kisiselOneriUret: () => api.istek("/oneri/kisisel", { yontem: "POST" }),

  // Kişisel Güvenlik Skoru (Hafta 11) ve Farkındalık Raporu (Hafta 12)
  skor: () => api.istek("/skor"),
  skorGecmisi: () => api.istek("/skor/gecmis"),
  rapor: () => api.istek("/rapor"),
  bildirimler: () => api.istek("/bildirimler"),
  disariAktarAdresi: (bicim) => API_URL + "/rapor/disari-aktar?bicim=" + encodeURIComponent(bicim),
  async disariAktar(bicim) {
    // Dosya indirme de token ister; bu yüzden fetch ile alınıp tarayıcıda indirilir.
    const yanit = await fetch(api.disariAktarAdresi(bicim), { headers: { Authorization: "Bearer " + oturum.token() } });
    if (!yanit.ok) {
      const veri = await yanit.json().catch(() => ({}));
      throw new ApiHatasi(veri.hata || "Sunucu hatası: " + yanit.status, yanit.status);
    }
    const dosyaAdi = (yanit.headers.get("Content-Disposition") || "").match(/filename="?([^"]+)"?/);
    return { blob: await yanit.blob(), ad: dosyaAdi ? dosyaAdi[1] : "farkindalik-raporu." + bicim };
  },

  // Farkındalık Rehberi ve Quiz
  rehber: () => api.istek("/rehber"),
  rehberKonusu: (slug) => api.istek("/rehber/" + encodeURIComponent(slug)),
  quizBaslat: () => api.istek("/quiz/baslat", { yontem: "POST" }),
  quizGetir: (id) => api.istek(`/quiz/${id}`),
  quizGonder: (id, cevaplar) => api.istek(`/quiz/${id}/gonder`, { yontem: "POST", govde: { cevaplar } }),
  quizGecmisi: () => api.istek("/quiz/gecmis"),

  // Yönetici
  kullanicilar: () => api.istek("/yonetici/kullanicilar"),
  rolDegistir: (id, rol) => api.istek(`/yonetici/kullanicilar/${id}/rol`, { yontem: "PATCH", govde: { rol } }),

  // Yönetici: quiz soru bankası (kullanıcı rolü bu uç noktalardan 403 alır)
  soruBankasi: () => api.istek("/yonetici/quiz/sorular"),
  soruEkle: (soru) => api.istek("/yonetici/quiz/sorular", { yontem: "POST", govde: soru }),
  soruKaldir: (id) => api.istek(`/yonetici/quiz/sorular/${id}`, { yontem: "DELETE" }),
  soruEtkinlestir: (id) => api.istek(`/yonetici/quiz/sorular/${id}/etkinlestir`, { yontem: "POST" }),
};
