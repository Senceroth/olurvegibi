import requests
import os

from telegram_ortak import telegram_gonder, temiz

# GITHUB SECRETS ÜZERİNDEN GELEN VERİLER
HAFIZA_DOSYASI = "hafiza_gamerpower.txt"

def hafiza_oku():
    """Daha önce gönderilen fırsat ID'lerini dosyadan okur."""
    if not os.path.exists(HAFIZA_DOSYASI):
        return []
    with open(HAFIZA_DOSYASI, "r") as f:
        return f.read().splitlines()

def hafiza_yaz(yeni_id):
    """Yeni fırsat ID'sini dosyaya kaydeder."""
    with open(HAFIZA_DOSYASI, "a") as f:
        f.write(f"{yeni_id}\n")


def firsatlari_tara():
    """GamerPower API üzerinden PC fırsatlarını kontrol eder."""
    print("GamerPower taranıyor (Hafızalı Mod)...")
    url = "https://www.gamerpower.com/api/giveaways"
    params = {"platform": "pc", "type": "game", "sort-by": "newest"}
    
    eski_idler = hafiza_oku()
    
    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            
            for item in reversed(data[:15]):
                if item.get("status") == "Active":
                    oyun_id = str(item.get("id"))
                    
                    # EĞER BU ID HAFIZADA YOKSA -> YENİ FIRSAT!
                    if oyun_id not in eski_idler:
                        baslik = item.get("title")
                        platformlar = item.get("platforms")
                        deger = item.get("worth")
                        link = item.get("open_giveaway_url")
                        resim = item.get("thumbnail")
                        
                        mesaj = (
                            f"🚨 <b>YENİ BEDAVA OYUN!</b> 🚨\n\n"
                            f"🎮 <b>{temiz(baslik)}</b>\n"
                            f"🏢 Platform: {temiz(platformlar)}\n"
                            f"💰 Değeri: {temiz(deger)}\n\n"
                            f"<a href=\"{temiz(link)}\">👉 Hemen Kap</a>"
                        )
                        
                        if telegram_gonder(mesaj, resim):
                            print(f"Yeni fırsat gönderildi: {baslik}")
                            hafiza_yaz(oyun_id)
                            eski_idler.append(oyun_id)
                        else:
                            print(f"ULAŞMADI, tekrar denenecek: {baslik}")
                    else:
                        print(f"Eski fırsat, atlanıyor: {item.get('title')}")
        else:
            print(f"API Hatası: {response.status_code}")
            
    except Exception as e:
        print(f"Bağlantı Hatası: {e}")

if __name__ == "__main__":
    firsatlari_tara()
