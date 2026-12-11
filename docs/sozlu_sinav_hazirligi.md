# Sözlü Sınav Hazırlığı (Hafta 9–15)

Ders paketindeki her haftanın "Sözlü Sınav Soruları" için **birinci ağızdan** kısa cevaplar ve cevabı destekleyen kod/belge. Ezberlemek yerine her cevabı ilgili dosyayı açarak kendi cümlelerinle anlatmaya çalış.

> İpucu: Her cevapta "**ne** yaptım → **neden** → **nerede** (dosya/fonksiyon) → **nasıl doğruladım** (test)" sırasını izle.

---

## Hafta 9 — Harici API: Sızıntı Sorgu (HIBP)

**Teorik kavramlar:** REST (kaynak + HTTP yöntemi, durumsuz istekler) · API kimlik doğrulama (anahtar, token; HIBP Pwned Passwords anahtar istemez, LLM ister) · rate limit (birim zamanda istek sınırı; 429) · hata yönetimi (zaman aşımı, yeniden deneme, zarif bozulma).

1. **Sorguyu güvenli yapmak için ne yaptın?**
   k-anonimlik: parolanın SHA-1 özetini alıp yalnızca ilk 5 karakterini gönderiyorum. HIBP bu önekle başlayan yüzlerce özetin sonunu döndürüyor; karşılaştırmayı ben yapıyorum. `Add-Padding` başlığıyla yanıt boyutu da bilgi vermiyor. Sızıntı sayfasında özet tarayıcıda alınıyor, parola bilgisayardan hiç çıkmıyor. → `sizinti_kontrol.py: sha1_parcala, onek_sorgula`, `js/sizinti.js: sha1` · Test: `test_yalnizca_onek_gonderilir` (URL'de sonek ve parola olmadığını doğrular).
2. **API başarısızsa ne oluyor?**
   Zaman aşımı 504, bağlantı hatası 503, HIBP'nin 429'u 503, beklenmeyen kod 502 olarak anlamlı Türkçe mesaja çevriliyor. Analiz sayfasında servis çökse de analiz sonucu yine dönüyor; sızıntı bölümü "kontrol edilemedi" diyor ve kayıt `sizinti_durumu = 'hata'` ile yazılıyor. Hatalı yanıt önbelleğe alınmıyor. → `onek_sorgula`, `analiz_routes._sizinti_kontrolu`
3. **API anahtarını nasıl ve nerede sakladın?**
   HIBP Pwned Passwords anahtar istemiyor (yalnızca User-Agent). Yapay zekâ anahtarı (`LLM_API_KEY`) yalnızca `.env` / Render ortam değişkeninde; `.env` `.gitignore`'da, depoda yalnızca boş `.env.example` var. `render.yaml`'da `sync: false` ile işaretli; değer panelden elle giriliyor. Anahtar yanıtlarda ve günlükte görünmüyor (`test_api_anahtari_yanitlarda_ve_gunlukte_gorunmez`).
4. **API çağrısı başarısızsa ne oluyor?** (2. soruyla aynı; ek olarak)
   Kendi uç noktamızda da IP başına dakikada 30 istek sınırı var (429): sitemiz başkalarının HIBP'yi sorgulamak için kullanabileceği açık bir vekile dönüşmesin. Aynı önek 10 dakika önbellekte; HIBP'ye gereksiz yük gitmiyor.
5. **Yanıtı nasıl ayrıştırdın?**
   Yanıt düz metin; her satır `SONEK:SAYI`. `_yaniti_ayristir` her satırı `^[0-9A-F]{35}:\d+$` düzenli ifadesiyle eşleştiriyor; bozuk/boş satırları atlıyor, sayısı 0 olan dolgu satırlarını atıyor, sonucu `{sonek: sayi}` sözlüğüne koyuyor. Sözlükte arama O(1). → Test: `test_dolgu_satirlari_ve_bozuk_satirlar_atilir`.

**Sık hatalar ve nasıl kaçındım:** Anahtarı koda gömmek (ortam değişkeni) · hataları yakalamamak (her hata türü ayrı) · zaman aşımını yönetmemek (`timeout=5`).

---

## Hafta 10 — Yapay Zekâ Bileşeni: Kişisel Güvenlik Önerisi

**Teorik kavramlar:** Model/LLM API (metin girip metin alan web servisi) · istem tasarımı (rol, görev, bağlam, kısıt, çıktı biçimi) · çıktı doğrulama (yapay zekâ çıktısına güvenmemek) · etik/şeffaflık (kullanıcıya YZ kullanıldığını ve ne gönderildiğini söylemek).

1. **Öneriyi neye dayandırdın?**
   Üç veri kaynağı: kullanıcının alışkanlık formu (2FA, parola yöneticisi, tekrar kullanım, paylaşma), kaydettiği analizlerin istatistiği (ortalama skor, kısa parola oranı, sızıntı) ve quiz konu başarısı. Bunlardan **kurallar** öncelik sırasıyla en fazla 5 öneri seçiyor (`aday_oneriler`). Yapay zekâ seçmiyor, yalnızca açıklıyor.
2. **Hassas veriyi yapay zekâya göndermemek için ne yaptın?**
   Profil yalnızca yuvarlanmış sayılar ve sabit kategorilerden oluşuyor; ad, e-posta, parola, özet ve tarih yok. Rehber `slug`'ını bile istemden çıkarıyorum. Bunu bir testle kanıtlıyorum: "Zeynep Yıldız" adlı, "Zeynep2001!" parolasını analiz eden kullanıcının isteminde bu değerlerin hiçbiri geçmiyor (`test_istem_kisisel_veri_icermez`). Gönderilen her istem `ai_gunluk`'ta duruyor; denetlenebilir.
3. **İstemini nasıl tasarladın?**
   Sistem istemi: rol (farkındalık asistanı), dil ve ton, yasaklar (uydurma, URL, marka, HTML yok), yalnızca JSON. Kullanıcı istemi: görev, anonim profil (JSON), aday öneriler ve *neden seçildikleri*, kesin çıktı şeması ve karakter sınırı. Sıcaklık 0,3 (tutarlı yanıt). → `istem_olustur`, `SISTEM_ISTEMI`
4. **Yapay zekâ çıktısı hatalıysa ne yapıyorsun?**
   `ciktiyi_dogrula`: JSON mu (çit ve fazlalık metin ayıklanır), kodlar aday listesinde mi (uydurma atılır), metin 20–400 karakter mi, URL/HTML/e-posta var mı? Geçersiz madde atılıp yerine kural açıklaması konuyor; hiç geçerli madde yoksa veya servis hata verdiyse tamamen kural yöntemine düşüyor. Kullanıcı her durumda öneri alıyor, kaynağı rozetle görüyor. Frontend metni `textContent` ile basıyor (XSS yok).
5. **Bu işlevi yapay zekâ olmadan yapabilir miydin, farkı ne?**
   Evet — yedek yöntem tam olarak bu: kural gerekçesi + katalog açıklaması. Fark kişiselleştirme: yapay zekâ birden fazla veriyi tek bir anlamlı açıklamada birleştirebiliyor. Bedeli: dış bağımlılık, gecikme, maliyet ve doğrulama ihtiyacı. Bu yüzden YZ'yi "olmazsa olmaz" değil "olursa daha iyi" katmanı olarak tasarladım.

**Sık hatalar ve nasıl kaçındım:** Çıktıyı körlemesine kullanmak (doğrulama) · istemi belgelememek (`ai_gunluk` + bu belge) · hatalı çıktıyı yönetmemek (yedek yöntem, 4 durum).

---

## Hafta 11 — Kişisel Güvenlik Skoru

**Teorik kavramlar:** Veri modeli (varlıklar, ilişkiler, kısıtlar) · iş kuralı/doğrulama (sistemin "olması gereken" kararları) · modülerlik (skor servisi diğer modüllerin verisini okur ama onları değiştirmez).

1. **Skoru nasıl bileşenlere ayırdın?** Parola gücü %35, alışkanlıklar %25, sızıntı %20, farkındalık %20. Her bileşen 0–100; toplam ağırlıklı ortalama. → `skor_servisi.AGIRLIKLAR`, `guvenlik_skoru.md` §1
2. **Skoru nasıl gösterdin?** Rapor sayfasında yarım daire gösterge (renk seviyeye göre), her bileşen için çubuk + açıklama + etkin ağırlık, eksik bileşen için "tamamla" bağlantısı, 30 günlük trend çizgisi; panelde skor kartı. Kütüphane kullanmadan SVG (`grafik.js`).
3. **Bu modülün verisini nasıl modelledin?** Skor her seferinde güncel veriden hesaplanıyor (tek doğru kaynak). `skor_gecmisi` yalnızca günlük fotoğraf: `UNIQUE (kullanici_id, gun)` + UPSERT; bileşenler JSON değil ayrı sütunlar, `CHECK 0–100`. → `009_guvenlik_skoru.sql`
4. **Hangi iş kuralını neden koydun?** K1 eksik bileşen oranlanır (quiz çözmeyene 0 vermek haksız); K2 en az 2 bileşen; **K3 sızmış parola varsa en fazla 49** (diğer her şey mükemmel olsa da acil risk); K4 2FA hiç yoksa en fazla 74.
5. **Bu modülü diğer modüllerle nasıl entegre ettin?** Analiz (`guc_skoru`), sızıntı (`sizinti_durumu` — Hafta 9'da tam da bunun için eklendi), quiz (`quiz_sonucu`), alışkanlık (`aliskanlik`) verisini okuyor. Rapor ve panel skoru gösteriyor; öneri modülü de aynı verileri kullanıyor. Final testinde sızmış analiz silinince skorun yükseldiği doğrulanıyor.

---

## Hafta 12 — Raporlama/Bildirim: Farkındalık Raporu

**Teorik kavramlar:** Toplulaştırma (COUNT, AVG, MIN, MAX, SUM, GROUP BY) · görselleştirme (doğru grafik türü, sıfırdan başlayan eksen) · raporlama (kişiye özel, dışa aktarılabilir).

1. **Raporu nasıl kişiselleştirdin?** Tüm sorgular `kullanici_id` ile; bildirimler kullanıcının durumuna göre (sızıntı, skor düşüşü, eski analiz, zayıf konu, eksik veri); öneri listesi kullanıcının son kişisel önerisi.
2. **Hangi metriği öne çıkardın?** Güvenlik skorunu (en üstte gösterge) ve **tehlike bildirimlerini** (sızmış parola). Kullanıcının ilk görmesi gereken "ne kadar riskteyim ve önce ne yapmalıyım".
3. **Hangi metrikleri neden seçtin?** Ortalama/en düşük skor (genel durum + en zayıf halka), kısa parola oranı (en etkili iyileştirme), karakter türü oranları (somut eksik), sızıntı kontrolü/sızmış sayısı, quiz konu başarısı (bilgi eksiği), aylık trend (gelişim).
4. **Görseli hangi veriden ürettin?** `ozet_istatistik` (tek SQL'de 13 toplulaştırma), `seviye_dagilimi` (GROUP BY seviye), `aylik_trend` (GROUP BY ay), `konu_basarisi` (4 tablo JOIN + GROUP BY), `skor_gecmisi`. Tarayıcı hesap yapmıyor, yalnızca çiziyor.
5. **Yanlış/eksik veri sonucu nasıl etkiler?** Veri yoksa skor "yetersiz veri", grafikler yerine yönlendirme; `AVG` NULL'ları atlar, 0'a bölme yapılmaz; hiç verisi olmayan kullanıcının raporu ve CSV'si çökmez (test edildi). Yanıltıcı görselden kaçınmak için çubuklar 0'dan başlar, gerçek sayılar yazar. Eksik toplulaştırmanın gerçek örneği: H-08 (cevapsız sorular konu başarısını eksik saydırıyordu).

---

## Hafta 13 — Test ve Hata Ayıklama

**Teorik kavramlar:** Birim/entegrasyon testi · edge case · regresyon testi · test kapsamı.

1. **Birim ve entegrasyon testi farkı nedir?** Birim testi tek bir fonksiyonu yalıtılmış dener (ör. `skor_hesapla({...})` — veritabanı yok). Entegrasyon testi parçaların birlikte çalışmasını dener (Flask istemcisi → API → servis → gerçek SQLite). Uçtan uca test bir kullanıcı senaryosunun tamamıdır (`test_final_entegrasyon.py`).
2. **Hangi senaryoları test ettin, neden?** Kritik iş kuralları (sızıntı → skor ≤10, skor kuralları, quiz puanı), güvenlik (başkasının verisi, 401/403, istemde kişisel veri yok, anahtar sızmıyor), hata yolları (dış servis çökmesi, bozuk YZ çıktısı), sınır değerler. Çünkü hata olursa kullanıcıya en çok zarar verecek yerler bunlar.
3. **Bir sınır durumu örnekle.** 128 karakterlik parola kabul, 129 red. Ya da: yapay zekâ 200 döndürüyor ama içerik beklenen biçimde değil (KeyError) → çökmeden kural yöntemine düşüyor (`test_beklenmeyen_servis_yaniti_yedege_duser`).
4. **Bulduğun bir hatayı nasıl ayıkladın?** H-15: Demo skor geçmişinde 15 yerine 14 gün vardı. Sorguyla yeniden ürettim → bugünün kaydının sahte bir değerle ezildiğini gördüm → hipotez: iki farklı saat kaynağı → kodda geçmiş günler Python `date.today()` (yerel, UTC+3), bugün SQLite `date('now')` (UTC) ile yazılıyordu; gece 00–03 arası "dün" = UTC'ye göre "bugün" → tek kaynağa (SQLite UTC) geçtim → regresyon testi ekledim. (Alternatif: H-08, `hata_listesi.md`'de adım adım.)
5. **Neden %100 kapsam hedeflenmez?** Kapsam "satır çalıştı mı?" der, "doğru mu?" demez. Son %3 için kullanılmayan yardımcı fonksiyonlara ve "olamaz" dallarına yapay test yazmak bakım yükü getirir, güven getirmez. Öncelik kritik kurallar, sınırlar ve hata yolları. Bizde %97.

---

## Hafta 14 — Dokümantasyon, Arayüz İyileştirme ve Dağıtım Hazırlığı

**Teorik kavramlar:** Teknik dokümantasyon · ortam değişkeni/gizli yönetimi · dağıtım · erişilebilirlik.

1. **README'de hangi bölümler olmalı?** Ne yaptığı ve hangi problemi çözdüğü, canlı link ve demo hesapları, kurulum adımları (komut komut), yapılandırma (ortam değişkenleri), modüller, mimari özeti, test komutları, klasör yapısı, belgelere bağlantılar, sorun giderme.
2. **Ortam değişkenlerini neden kullanıyorsun?** Gizli değerler (SECRET_KEY, LLM_API_KEY) koda/depoya girmesin; aynı kod farklı ortamlarda (yerel/test/canlı) farklı ayarla çalışsın (ör. `PROXY_ARKASINDA` yerelde 0, canlıda 1). Testler kendi ayarını kullanıyor (`TestConfig`: anahtar boş).
3. **Projeni başka biri nasıl çalıştırır?** README'deki 7 komut: venv, `pip install`, `.env` kopyala, `ornek-veri`, `python run.py`, `127.0.0.1:5000`. Anahtar gerekmez; yapay zekâ isteğe bağlı. Ya da "Deploy to Render" düğmesi.
4. **Hangi kullanılabilirlik iyileştirmesini yaptın?** "İçeriğe geç" bağlantısı ve görünür odak (klavye kullanıcıları), menüde bulunulan sayfanın işaretlenmesi (`aria-current`), mobil düzen (H-12), yazdırma/PDF düzeni, eksik veride "şunu yapın" bağlantıları, renk dışında metinle de seviye bilgisi.
5. **Dağıtımda karşılaşabileceğin bir sorun nedir?** (a) Ücretsiz sunucu uyuyor → ilk açılış 30–60 sn. (b) SQLite canlıda kalıcı değil → yeniden başlatmada sıfırlanıyor. (c) Vekil arkasında IP herkes için aynı görünüyordu → hız sınırı herkesi tek kişi sayardı (H-07, ProxyFix ile çözüldü). (d) Kurum ağı HIBP'yi engelleyebilir → zarif bozulma.

---

## Hafta 15 — Final Entegrasyon ve Savunma

**Teorik kavramlar:** Sistem entegrasyonu · sürüm yönetimi (semver, etiket) · teknik savunma.

1. **Sistemin tamamını uçtan uca anlat.** → [final_teknik_rapor.md](final_teknik_rapor.md) §2 ve [demo_senaryosu.md](demo_senaryosu.md). Kısaca: kayıt/giriş → sızıntı kontrolü (k-anonimlik) → analiz (skor + sızıntı kuralı + öneriler) → rehber → quiz → alışkanlık → yapay zekâ önerisi → skor → rapor/dışa aktarma; hepsi tek veritabanında `kullanici_id` ile bağlı, 3 katmanlı backend.
2. **Mimari kararlarının artı/eksilerini değerlendir.** → final rapor §4 tablosu (SQLite, saf SQL, frontend/backend ayrımı, tek servis yayın, kurallar + YZ, bağımlılıksız grafikler).
3. **Yapay zekâyı nerede, neden kullandın?** Ürün içinde: yalnızca kişisel öneri açıklamalarında (kişiselleştirme için; kurallar seçer, YZ açıklar, doğrulanır, yedekli). Geliştirmede: kod, test ve belgelerin ilk taslağı; hepsi testlerle doğrulandı, değiştirilen/reddedilen öneriler `ai_kullanim_gunlugu.md`'de.
4. **Projeyi nasıl ölçeklendirirsin?** SQLite → PostgreSQL (eşzamanlı yazma, kalıcılık); bellek içi hız sınırı/önbellek → Redis (birden çok sunucu işlemi); YZ çağrıları → kuyruk + arka plan işçisi; statik dosyalar → CDN; okuma ağırlıklı rapor sorguları için özet tablolar. Katmanlı yapı sayesinde yalnızca veri katmanı ve yapılandırma değişir.
5. **Yeniden yapsan neyi farklı yapardın?** Sızıntı durumunu (H-06) baştan ayrı sütun tasarlardım; tarih/saat dilimini baştan tek kaynakta toplardım (H-15); bir ORM yerine saf SQL'i korurdum ama sorguları için baştan "istatistik repo" katmanı ayırırdım; e-posta bildirimi ve kalıcı veritabanı için baştan PostgreSQL ile başlardım; erişilebilirliği son haftaya değil ilk arayüz haftasına koyardım.

**Sık hatalar ve nasıl kaçındım:** Son gün büyük değişiklik yapmak (1.0.0'da yalnızca sürüm ve belge) · demoyu prova etmemek (demo senaryosu + hazırlık notu) · YZ katkısını açıklayamamak (günlük + satır satır açıklamalar).
