import os
from datetime import datetime, timedelta, timezone

import requests

from telegram_ortak import telegram_gonder, temiz

# GITHUB SECRETS ÜZERİNDEN GELEN VERİLER
YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY") 
HAFIZA_DOSYASI = "hafiza_youtube.txt"
SON_SAAT = 48  # Bu kadar saat içinde yayınlanan bütün videolara bakılır

# KESİN VE DOĞRULANMIŞ KANAL ID'LERİ (ESKİLER VE YENİLER BİR ARADA)
KANALLAR = {
    # --- MEVCUT (ESKİ USUL) KANALLAR ---
    "GamingBolt": "UCXa_bzvv7Oo1glaW9FldDhQ",
    "IGN": "UCKy1dAqELo0zrOtPkf0eTMw",
    "PlayStation": "UC-2Y8dQb0S6DtpxNgAKoJKA", 
    "GameSpot": "UCbu2SsF-Or3Rsn3NxqODImw",    
    
    # --- ESKİ EKLENEN (@ HANDLE) KANALLAR ---
    "SplatterCatGaming": "@Splattercatgaming",
    "VGaming4": "@vgaming4",
    "GameTrailers": "@GameTrailers",
    "GameJoy Explained": "@GameJoyExplained",
    "Idlecub": "@idlecub",
    "Gohjoe": "@Gohjoe",
    "GameClips4K": "@GameClips4KYTT",
    "FLEEKAZOID": "@FLEEKAZOID",
    "Kaganath": "@Kaganath",
    "Wanderbots": "@wanderbots",

    # --- YENİ EKLENEN KANALLAR ---
    "Indie Games Hub": "@IndieHub01",
    "PowerNana": "@powernana",
    "SvalPlay": "@SvalPlay",
    "Nookrium": "@Nookrium",
    "Kaiffu": "@Kaiffu",
    "Jacob Forster": "@JacobForster",
    "Ben the Human": "@BenoutofContext",
    "Fisk": "@Fisk",
    "SuperJoshua06": "@SuperJoshua06",
    "Orbital Potato": "@orbitalpotato",
    "Skoottie": "@Skoottie",
    "Asmongold TV": "@AsmonTV",
    "GameForce": "@GameForceTube"
}

def hafiza_oku():
    """Daha önce gönderilen videoların listesini okur."""
    if not os.path.exists(HAFIZA_DOSYASI): return set()
    with open(HAFIZA_DOSYASI, "r") as f:
        return set(f.read().splitlines())

def hafiza_yaz(video_id):
    """Yeni gönderilen video ID'sini dosyaya kaydeder."""
    with open(HAFIZA_DOSYASI, "a") as f:
        f.write(f"{video_id}\n")


def get_uploads_playlist_id(kanal_id):
    """
    Kanalın 'Yüklenenler' listesinin gerçek ID'sini API'den sorar.
    """
    url = "https://www.googleapis.com/youtube/v3/channels"
    
    # EĞER "@" İLE BAŞLIYORSA YENİ SİSTEMLE (forHandle) SOR
    if kanal_id.startswith("@"):
        params = {
            "key": YOUTUBE_API_KEY,
            "forHandle": kanal_id,
            "part": "contentDetails"
        }
    # EĞER "UC" İLE BAŞLIYORSA ESKİ SİSTEMLE (id) SOR
    else:
        params = {
            "key": YOUTUBE_API_KEY,
            "id": kanal_id,
            "part": "contentDetails"
        }
        
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        # Eğer ID yanlışsa API 'items' dizisini boş döndürür
        if "items" not in data or len(data["items"]) == 0:
            print(f"Hata: Bu Kanal ID veya Handle ({kanal_id}) geçersiz!")
            return None
            
        return data['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    except Exception as e:
        print(f"Playlist ID Bulma Hatası: {type(e).__name__}")
        return None

def en_iyi_kapak(snippet):
    kapaklar = snippet.get("thumbnails", {})
    for boy in ("maxres", "standard", "high", "medium", "default"):
        if boy in kapaklar:
            return kapaklar[boy]["url"]
    return None

def son_videolari_getir(kanal_adi, kanal_id):
    """Son SON_SAAT saatte yayınlanan videoları eskiden yeniye döndürür."""
    uploads_id = get_uploads_playlist_id(kanal_id)
    if not uploads_id:
        print(f"Hata: {kanal_adi} için liste bulunamadı.")
        return []

    url = "https://www.googleapis.com/youtube/v3/playlistItems"
    params = {
        "key": YOUTUBE_API_KEY,
        "playlistId": uploads_id,
        "part": "snippet,contentDetails",
        "maxResults": 50  # 5 ile 50 arasında kota farkı yok
    }
    try:
        data = requests.get(url, params=params, timeout=15).json()
        if "error" in data:
            print(f"API Hatası ({kanal_adi}): {data['error']['message']}")
            return []

        sinir = datetime.now(timezone.utc) - timedelta(hours=SON_SAAT)
        videolar = []
        for item in data.get("items", []):
            tarih = item["contentDetails"].get("videoPublishedAt")
            if not tarih:  # gizli ya da silinmiş video
                continue
            tarih = datetime.fromisoformat(tarih.replace("Z", "+00:00"))
            if tarih < sinir:
                continue
            snippet = item["snippet"]
            v_id = snippet["resourceId"]["videoId"]
            videolar.append({
                "id": v_id,
                "baslik": snippet["title"],
                "link": f"https://www.youtube.com/watch?v={v_id}",
                "kapak": en_iyi_kapak(snippet),
                "tarih": tarih
            })
        return sorted(videolar, key=lambda v: v["tarih"])
    except Exception as e:
        print(f"Hata ({kanal_adi}): {type(e).__name__}")
        return []

def videolari_kontrol_et():
    if not YOUTUBE_API_KEY:
        print("API Key Eksik!")
        return

    eski_videolar = hafiza_oku()
    gonderilen = ulasmayan = 0

    for kanal_adi, kanal_id in KANALLAR.items():
        print(f"Kontrol ediliyor: {kanal_adi}...")
        for video in son_videolari_getir(kanal_adi, kanal_id):
            if video["id"] in eski_videolar:
                continue
            mesaj = (
                f"▶️ <b>YENİ VİDEO! ({temiz(kanal_adi)})</b>\n\n"
                f"<b>{temiz(video['baslik'])}</b>\n\n"
                f"<a href=\"{temiz(video['link'])}\">İzle</a>"
            )
            # Yalnızca gerçekten ulaşan video hafızaya yazılır, kalan sonraki turda denenir
            if telegram_gonder(mesaj, video["kapak"]):
                hafiza_yaz(video["id"])
                eski_videolar.add(video["id"])
                gonderilen += 1
                print(f"--> GÖNDERİLDİ: {video['baslik']}")
            else:
                ulasmayan += 1
                print(f"--> ULAŞMADI, tekrar denenecek: {video['baslik']}")
    print(f"Bitti: {gonderilen} gönderildi, {ulasmayan} ulaşmadı.")

if __name__ == "__main__":
    videolari_kontrol_et()
