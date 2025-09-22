# ALTERNATIVA 1: Usar snscrape (más confiable)
# pip install snscrape

import subprocess
import pandas as pd
from datetime import datetime

def scrape_with_snscrape():
    """Usar snscrape como alternativa más confiable"""
    
    try:
        # Comando para snscrape
        cmd = [
            'snscrape', 
            '--jsonl', 
            'twitter-search', 
            'from:Rodrigo_PazP',
            '--max-results', '50'
        ]
        
        print("🔍 Usando snscrape...")
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ snscrape ejecutado correctamente")
            # Procesar JSON lines
            lines = result.stdout.strip().split('\n')
            tweets_data = []
            
            for line in lines:
                if line:
                    import json
                    tweet = json.loads(line)
                    tweets_data.append({
                        'id': tweet.get('id'),
                        'fecha': tweet.get('date'),
                        'texto': tweet.get('content'),
                        'usuario': tweet.get('user', {}).get('username'),
                        'likes': tweet.get('likeCount', 0),
                        'retweets': tweet.get('retweetCount', 0)
                    })
            
            if tweets_data:
                df = pd.DataFrame(tweets_data)
                filename = f"tweets_snscrape_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
                df.to_csv(filename, index=False, encoding='utf-8-sig')
                print(f"✅ {len(tweets_data)} tweets guardados en {filename}")
                return True
            else:
                print("❌ No se encontraron tweets")
                return False
        else:
            print(f"❌ Error en snscrape: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        print("💡 Instala snscrape: pip install snscrape")
        return False

# ALTERNATIVA 2: Usar requests + BeautifulSoup (básico)
import requests
from bs4 import BeautifulSoup

def scrape_with_requests():
    """Scraping básico con requests (limitado)"""
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36'
    }
    
    try:
        # Intentar obtener página de perfil
        url = "https://nitter.net/Rodrigo_PazP"  # Usar Nitter (front-end alternativo)
        print(f"🔍 Intentando: {url}")
        
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            tweets = soup.find_all('div', class_='tweet-content')
            
            print(f"✅ Encontrados {len(tweets)} tweets en Nitter")
            
            tweets_data = []
            for i, tweet in enumerate(tweets[:10]):
                text = tweet.get_text().strip()
                if text:
                    tweets_data.append({
                        'numero': i + 1,
                        'texto': text,
                        'fuente': 'nitter',
                        'fecha': datetime.now().isoformat()
                    })
            
            if tweets_data:
                df = pd.DataFrame(tweets_data)
                filename = f"tweets_nitter_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
                df.to_csv(filename, index=False, encoding='utf-8-sig')
                print(f"✅ Guardados en {filename}")
                return True
        else:
            print(f"❌ Error HTTP: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error con requests: {e}")
    
    return False

# ALTERNATIVA 3: Twint (si funciona)
def scrape_with_twint():
    """Usar twint si está disponible"""
    try:
        import twint
        
        c = twint.Config()
        c.Username = "Rodrigo_PazP"
        c.Limit = 20
        c.Store_csv = True
        c.Output = f"tweets_twint_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        
        print("🔍 Usando Twint...")
        twint.run.Search(c)
        print(f"✅ Tweets guardados con Twint")
        return True
        
    except ImportError:
        print("❌ Twint no instalado: pip install twint")
        return False
    except Exception as e:
        print(f"❌ Error con Twint: {e}")
        return False

# FUNCIÓN PRINCIPAL QUE PRUEBA TODAS LAS ALTERNATIVAS
def try_all_methods():
    """Probar todos los métodos disponibles"""
    
    print("🚀 PROBANDO TODAS LAS ALTERNATIVAS...")
    print("="*50)
    
    methods = [
        ("snscrape", scrape_with_snscrape),
        ("requests + nitter", scrape_with_requests),
        ("twint", scrape_with_twint)
    ]
    
    for method_name, method_func in methods:
        print(f"\n🔄 Probando {method_name}...")
        try:
            if method_func():
                print(f"✅ {method_name} funcionó!")
                break
            else:
                print(f"❌ {method_name} falló")
        except Exception as e:
            print(f"❌ {method_name} error: {e}")
    
    print("\n🏁 Proceso completado")

if __name__ == "__main__":
    try_all_methods()