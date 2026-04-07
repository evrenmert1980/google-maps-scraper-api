import os
import time
from flask import Flask, request, jsonify
from flask_cors import CORS
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

app = Flask(__name__)
CORS(app) # Dış dünyadan erişim için gerekli

def get_driver():
    """
    Robotun gözlerini profesyonel ayarlarla başlatır.
    """
    chrome_options = Options()
    chrome_options.add_argument("--headless") 
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--lang=en") 
    # Bot olduğumuzu gizlemek için kullanıcı aracısı ekliyoruz
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    return driver

def scrape_google_maps(query, limit=10):
    """
    Stale Element hatası giderilmiş, dayanıklı kazıma fonksiyonu.
    """
    driver = get_driver()
    results = []
    
    try:
        search_url = f"https://www.google.com/maps/search/{query}"
        driver.get(search_url)
        time.sleep(5) 

        for i in range(limit):
            try:
                # Her döngüde listeyi yeniden buluyoruz (Stale Element hatasını engeller)
                listings = driver.find_elements(By.CLASS_NAME, "hfpxzc")
                
                if i >= len(listings):
                    break
                
                # İlgili öğeye odaklan ve tıkla
                driver.execute_script("arguments[0].scrollIntoView();", listings[i])
                driver.execute_script("arguments[0].click();", listings[i])
                time.sleep(3) # Panelin açılması için yeterli süre
                
                # Veri toplama
                try:
                    name = driver.find_element(By.CLASS_NAME, "DUwDvf").text
                    info_elements = driver.find_elements(By.CLASS_NAME, "Io6YTe")
                    
                    address = "N/A"
                    phone = "N/A"
                    website = "N/A"

                    if len(info_elements) > 0:
                        address = info_elements[0].text
                    
                    for el in info_elements:
                        text = el.text
                        if text.startswith("+") or (text.replace(" ", "").isdigit() and len(text) > 7):
                            phone = text
                        elif "." in text and " " not in text and "Google" not in text:
                            website = text

                    results.append({
                        "name": name,
                        "address": address,
                        "phone": phone,
                        "website": website
                    })
                    print(f"[{i+1}] Başarıyla çekildi: {name}")

                except Exception as inner_e:
                    print(f"Detay çekme hatası: {inner_e}")
                    continue

            except Exception as outer_e:
                print(f"Liste öğesi hatası: {outer_e}")
                continue

    except Exception as e:
        print(f"Genel Sistem Hatası: {e}")
    
    finally:
        driver.quit()
    
    return results

# --- API ENDPOINT (RapidAPI Bağlantı Noktası) ---

@app.route('/search', methods=['GET'])
def search():
    query = request.args.get('query')
    limit = request.args.get('limit', default=5, type=int)
    
    if not query:
        return jsonify({"error": "Query parameter is required"}), 400
    
    print(f"API İSTEĞİ GELDİ: Query='{query}', Limit={limit}")
    data = scrape_google_maps(query, limit)
    return jsonify({"total_results": len(data), "data": data})

@app.route('/', methods=['GET'])
def health_check():
    return jsonify({"status": "Server is running", "message": "Global Lead Scraper API is active."})

if __name__ == "__main__":
    # Port 5000 üzerinden yerel sunucuyu başlatıyoruz
    app.run(host='0.0.0.0', port=5000, debug=False)