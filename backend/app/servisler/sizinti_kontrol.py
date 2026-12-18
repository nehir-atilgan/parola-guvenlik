"""SIZINTI KONTROLÜ — Have I Been Pwned "Pwned Passwords" entegrasyonu (Hafta 9).

k-ANONİMLİK (güvenli sorgu)
---------------------------
Parolanın kendisi ya da tam özeti hiçbir zaman dışarı gönderilmez:

  1. Parolanın SHA-1 özeti alınır:          "Parola123" → 0B3E8...C21A (40 karakter, büyük harf)
  2. Özet ikiye bölünür:                     önek = ilk 5 karakter, sonek = kalan 35 karakter
  3. HIBP'ye YALNIZCA önek gönderilir:       GET https://api.pwnedpasswords.com/range/0B3E8
  4. HIBP bu önekle başlayan TÜM özetlerin soneklerini döndürür (~800-1000 satır, "SONEK:SAYI").
  5. Karşılaştırma bizim tarafımızda yapılır: listede bizim sonekimiz varsa parola sızmıştır.

Aynı önek yüzlerce farklı parolaya ait olduğundan HIBP hangi parolanın sorgulandığını bilemez.
"Add-Padding: true" başlığı yanıta sahte satırlar (sayısı 0) ekletir; böylece yanıt boyutundan
bile bilgi sızmaz. Bu sahte satırlar sonuçtan çıkarılır.

İKİ KULLANIM YOLU
-----------------
  • sizinti.html  → özet TARAYICIDA alınır, backend'e yalnızca önek gelir (/api/sizinti/<onek>).
                    Parola bilgisayardan hiç çıkmaz.
  • analiz.html   → parola zaten analiz için backend'e geldiği için özet backend'de alınır;
                    HIBP'ye yine yalnızca önek gider (parola_sizinti_sayisi).

HATA YÖNETİMİ
-------------
  zaman aşımı           → SizintiHatasi(504)   "servis yanıt vermedi"
  bağlantı hatası       → SizintiHatasi(503)   "servise ulaşılamadı"
  HIBP 429 (hız sınırı) → SizintiHatasi(503)   "çok fazla istek"
  beklenmeyen yanıt     → SizintiHatasi(502)
  Bizim uç noktamız da IP başına dakikada en fazla N istek kabul eder (HizSiniri → 429);
  böylece site, başkalarının kullanabileceği açık bir "vekil sunucu"ya dönüşmez.
  Aynı önek kısa süre içinde tekrar sorulursa yanıt önbellekten verilir (OnBellek).
"""
import hashlib
import re
import threading
import time
from collections import OrderedDict, deque

import requests
from flask import current_app

ONEK_DESENI = re.compile(r"^[0-9A-F]{5}$")
SATIR_DESENI = re.compile(r"^([0-9A-F]{35}):(\d+)$")


class SizintiHatasi(Exception):
    """Sızıntı servisi kullanılamadığında fırlatılır. durum: HTTP durum kodu önerisi."""

    def __init__(self, mesaj, durum=503):
        super().__init__(mesaj)
        self.mesaj = mesaj
        self.durum = durum


# ----------------------------------------------------------------- özet (hash)

def sha1_parcala(parola):
    """Parolanın SHA-1 özetini (önek, sonek) olarak döndürür. Parola hiçbir yere yazılmaz."""
    ozet = hashlib.sha1(parola.encode("utf-8")).hexdigest().upper()
    return ozet[:5], ozet[5:]


def onek_dogrula(onek):
    """Önek tam olarak 5 onaltılık (hex) karakter olmalı. Küçük harf kabul edilir."""
    onek = (onek or "").strip().upper()
    if not ONEK_DESENI.match(onek):
        raise SizintiHatasi("Önek 5 karakterlik onaltılık (0-9, A-F) bir değer olmalıdır.", durum=400)
    return onek


# ----------------------------------------------------------------- önbellek ve hız sınırı

class OnBellek:
    """Süreli ve boyutu sınırlı basit önbellek (en eski kayıt önce atılır). Thread-güvenli."""

    def __init__(self, sure_saniye=600, en_fazla=1000):
        self.sure = sure_saniye
        self.en_fazla = en_fazla
        self._veri = OrderedDict()
        self._kilit = threading.Lock()

    def al(self, anahtar):
        with self._kilit:
            kayit = self._veri.get(anahtar)
            if kayit is None:
                return None
            zaman, deger = kayit
            if time.monotonic() - zaman > self.sure:
                del self._veri[anahtar]
                return None
            return deger

    def koy(self, anahtar, deger):
        with self._kilit:
            self._veri[anahtar] = (time.monotonic(), deger)
            self._veri.move_to_end(anahtar)
            while len(self._veri) > self.en_fazla:
                self._veri.popitem(last=False)

    def temizle(self):
        with self._kilit:
            self._veri.clear()


class HizSiniri:
    """Kayan pencere: bir anahtar (IP) için son `pencere` saniyede en fazla `sinir` istek."""

    def __init__(self, sinir=30, pencere=60):
        self.sinir = sinir
        self.pencere = pencere
        self._istekler = {}
        self._kilit = threading.Lock()

    def izin_ver(self, anahtar, sinir=None):
        sinir = sinir or self.sinir
        simdi = time.monotonic()
        with self._kilit:
            kuyruk = self._istekler.setdefault(anahtar, deque())
            while kuyruk and simdi - kuyruk[0] > self.pencere:
                kuyruk.popleft()
            if len(kuyruk) >= sinir:
                return False
            kuyruk.append(simdi)
            if len(self._istekler) > 10_000:  # bellek şişmesin: boş kuyrukları at
                for k in [k for k, v in self._istekler.items() if not v]:
                    del self._istekler[k]
            return True

    def temizle(self):
        with self._kilit:
            self._istekler.clear()


onbellek = OnBellek()
hiz_siniri = HizSiniri()


# ----------------------------------------------------------------- harici API çağrısı

def _http_getir(url, zaman_asimi, kullanici_ajani):
    """HIBP'ye tek bir GET isteği. Testlerde bu fonksiyon sahtesiyle değiştirilir (ağ kullanılmaz)."""
    return requests.get(
        url,
        timeout=zaman_asimi,
        headers={"Add-Padding": "true", "User-Agent": kullanici_ajani},
    )


def _yaniti_ayristir(metin):
    """'SONEK:SAYI' satırlarını sözlüğe çevirir; dolgu satırlarını (sayı 0) atar."""
    sonekler = {}
    for satir in metin.splitlines():
        eslesme = SATIR_DESENI.match(satir.strip().upper())
        if eslesme is None:
            continue  # boş veya bozuk satır: yok sayılır
        sayi = int(eslesme.group(2))
        if sayi > 0:
            sonekler[eslesme.group(1)] = sayi
    return sonekler


def onek_sorgula(onek):
    """Bir önekle başlayan sızmış özetlerin {sonek: görülme sayısı} sözlüğü.

    Yalnızca 5 karakterlik önek dışarı gönderilir. Sonuç önbelleğe alınır.
    """
    onek = onek_dogrula(onek)
    kayit = onbellek.al(onek)
    if kayit is not None:
        return kayit

    ayar = current_app.config
    url = ayar["HIBP_API_URL"].rstrip("/") + "/" + onek
    try:
        yanit = _http_getir(url, ayar["HIBP_ZAMAN_ASIMI"], ayar["HIBP_KULLANICI_AJANI"])
    except requests.Timeout:
        raise SizintiHatasi("Sızıntı servisi zamanında yanıt vermedi. Lütfen biraz sonra tekrar deneyin.", 504)
    except requests.RequestException:
        raise SizintiHatasi("Sızıntı servisine şu anda ulaşılamıyor. İnternet bağlantısını kontrol edin.", 503)

    if yanit.status_code == 429:
        raise SizintiHatasi("Sızıntı servisine çok fazla istek gönderildi. Bir dakika sonra tekrar deneyin.", 503)
    if yanit.status_code != 200:
        raise SizintiHatasi(f"Sızıntı servisi beklenmeyen bir yanıt verdi (HTTP {yanit.status_code}).", 502)

    sonekler = _yaniti_ayristir(yanit.text)
    onbellek.koy(onek, sonekler)
    return sonekler


def parola_sizinti_sayisi(parola):
    """Parolanın bilinen sızıntılarda kaç kez görüldüğü (0 = görülmedi).

    Özet bu sunucuda alınır; HIBP'ye yalnızca önek gider, karşılaştırma burada yapılır.
    """
    onek, sonek = sha1_parcala(parola)
    return onek_sorgula(onek).get(sonek, 0)
