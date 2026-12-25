"""Üç botun ortak Telegram gönderimi. Mesaj gerçekten ulaştıysa True döner."""
import html
import os
import time

import requests

TOKEN = os.environ.get("TG_TOKEN")
CHAT_ID = os.environ.get("TG_CHAT_ID")

ARALIK = 3.2  # Telegram bir gruba dakikada en fazla 20 mesaja izin veriyor
DENEME = 4
_son_gonderim = 0.0


def temiz(metin):
    """Başlıktaki < > & gibi işaretler mesajı bozmasın."""
    return html.escape(str(metin or ""), quote=True)


def _istek(metot, veri):
    """Telegram'a istek atar. (ulasti, hata_kodu) döner."""
    global _son_gonderim
    for deneme in range(DENEME):
        bekle = ARALIK - (time.monotonic() - _son_gonderim)
        if bekle > 0:
            time.sleep(bekle)
        try:
            cevap = requests.post(
                f"https://api.telegram.org/bot{TOKEN}/{metot}", json=veri, timeout=20
            )
            _son_gonderim = time.monotonic()
            sonuc = cevap.json()
        except (requests.RequestException, ValueError) as e:
            # Hata metninde token geçebilir, yalnızca türünü yaz
            _son_gonderim = time.monotonic()
            print(f"Telegram bağlantı hatası: {type(e).__name__}")
            time.sleep(2 * (deneme + 1))
            continue
        if sonuc.get("ok"):
            return True, None
        kod = sonuc.get("error_code")
        print(f"Telegram hatası {kod}: {sonuc.get('description')}")
        if kod == 429:
            time.sleep(sonuc.get("parameters", {}).get("retry_after", 30) + 1)
        elif kod and kod >= 500:
            time.sleep(2 * (deneme + 1))
        else:
            return False, kod
    return False, None


def telegram_gonder(mesaj, resim_url=None):
    if not TOKEN or not CHAT_ID:
        print("Hata: Token veya Chat ID eksik!")
        return False
    if resim_url:
        ulasti, kod = _istek("sendPhoto", {
            "chat_id": CHAT_ID, "photo": resim_url, "caption": mesaj, "parse_mode": "HTML",
        })
        if ulasti:
            return True
        if kod != 400:
            return False
        print("Görsel gönderilemedi, mesaj görselsiz deneniyor.")
    ulasti, _ = _istek("sendMessage", {
        "chat_id": CHAT_ID, "text": mesaj, "parse_mode": "HTML",
    })
    return ulasti
