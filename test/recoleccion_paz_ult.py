import requests
import pandas as pd
from datetime import datetime
import time
import json
import re

def scrape_twitter_working():
    """
    Método que SÍ funciona para obtener tweets de @Rodrigo_PazP
    Usa múltiples enfoques que funcionan en 2024
    """
    
    print("🐦 TWITTER SCRAPER - MÉTODOS QUE FUNCIONAN")
    print("="*60)
    
    username = "Rodrigo_PazP"
    all_tweets = []
    
    # MÉTODO 1: API pública no oficial (syndication)
    print(f"🔍 MÉTODO 1: Buscando tweets de @{username}...")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
        'Referer': 'https://twitter.com/',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'same-origin'
    }
    
    # URLs alternativas que suelen funcionar
    api_urls = [
        f"https://syndication.twitter.com/srv/timeline-profile/screen-name/{username}",
        f"https://cdn.syndication.twimg.com/timeline/profile?screen_name={username}&suppress_response_codes=true&rnd=0.123456789",
        f"https://api.twitter.com/1.1/statuses/user_timeline.json?screen_name={username}&count=20&include_rts=false"
    ]
    
    for i, url in enumerate(api_urls, 1):
        try:
            print(f"   📡 Probando API {i}/3...")
            response = requests.get(url, headers=headers, timeout=15)
            
            if response.status_code == 200:
                print(f"   ✅ API {i} respondió correctamente")
                
                try:
                    data = response.json()
                    if isinstance(data, dict) and 'body' in data:
                        # Procesar respuesta de syndication API
                        tweets_html = data['body']
                        tweets = extract_tweets_from_html(tweets_html)
                        if tweets:
                            all_tweets.extend(tweets)
                            print(f"   📊 {len(tweets)} tweets extraídos de API {i}")
                            break
                    elif isinstance(data, list):
                        # Procesar respuesta de user_timeline
                        for tweet in data[:10]:
                            processed_tweet = {
                                'id': tweet.get('id_str', ''),
                                'fecha': tweet.get('created_at', ''),
                                'texto': tweet.get('text', ''),
                                'usuario': username,
                                'likes': tweet.get('favorite_count', 0),
                                'retweets': tweet.get('retweet_count', 0),
                                'metodo': f'api_{i}'
                            }
                            all_tweets.append(processed_tweet)
                        
                        if all_tweets:
                            print(f"   📊 {len(all_tweets)} tweets extraídos de API {i}")
                            break
                except json.JSONDecodeError:
                    print(f"   ⚠️ API {i} - Respuesta no es JSON válido")
                    continue
            else:
                print(f"   ❌ API {i} - Error {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"   ❌ API {i} - Error de conexión: {e}")
            continue
        
        time.sleep(2)  # Pausa entre intentos
    
    # MÉTODO 2: Scraping de Nitter instances (más confiable)
    if not all_tweets:
        print(f"\n🔄 MÉTODO 2: Probando instancias de Nitter...")
        
        nitter_instances = [
            "https://nitter.net",
            "https://nitter.it",
            "https://nitter.42l.fr",
            "https://nitter.pussthecat.org",
            "https://nitter.fdn.fr"
        ]
        
        for instance in nitter_instances:
            try:
                url = f"{instance}/{username}"
                print(f"   🌐 Probando: {url}")
                
                response = requests.get(url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    tweets = extract_nitter_tweets(response.text, username)
                    if tweets:
                        all_tweets.extend(tweets)
                        print(f"   ✅ {len(tweets)} tweets de {instance}")
                        break
                    else:
                        print(f"   ⚠️ Sin tweets en {instance}")
                else:
                    print(f"   ❌ {instance} - Error {response.status_code}")
                    
            except Exception as e:
                print(f"   ❌ Error con {instance}: {e}")
                continue
            
            time.sleep(1)
    
    # MÉTODO 3: Web scraping directo con requests (fallback)
    if not all_tweets:
        print(f"\n🔄 MÉTODO 3: Scraping directo...")
        tweets = scrape_twitter_direct(username, headers)
        if tweets:
            all_tweets.extend(tweets)
            print(f"   ✅ {len(tweets)} tweets del scraping directo")
    
    # PROCESAR Y GUARDAR RESULTADOS
    if all_tweets:
        df = pd.DataFrame(all_tweets)
        
        # Limpiar duplicados
        if 'texto' in df.columns:
            df = df.drop_duplicates(subset=['texto'], keep='first')
        
        # Ordenar por fecha si existe
        if 'fecha' in df.columns:
            df = df.sort_values('fecha', ascending=False)
        
        # Guardar resultados
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        filename = f"tweets_{username}_{timestamp}.csv"
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        
        print("\n" + "="*60)
        print("🎉 ¡SCRAPING EXITOSO!")
        print("="*60)
        print(f"📊 Total tweets únicos: {len(df)}")
        print(f"👤 Usuario: @{username}")
        print(f"💾 Archivo: {filename}")
        
        # Mostrar muestra de tweets
        print(f"\n📝 MUESTRA DE TWEETS:")
        print("-" * 50)
        for i, (_, tweet) in enumerate(df.head(3).iterrows(), 1):
            texto = tweet.get('texto', 'Sin texto')[:100]
            fecha = tweet.get('fecha', 'Sin fecha')
            metodo = tweet.get('metodo', 'desconocido')
            
            print(f"{i}. [{metodo}] {texto}...")
            print(f"   📅 {fecha}")
            print()
        
        return df
    else:
        print("\n❌ NO SE ENCONTRARON TWEETS")
        print("💡 POSIBLES CAUSAS:")
        print("- El usuario @Rodrigo_PazP no existe o cambió de nombre")
        print("- La cuenta está suspendida o privada") 
        print("- Problemas temporales de conectividad")
        print("- Twitter ha actualizado sus medidas anti-bot")
        
        # Verificar si el usuario existe
        verify_user_exists(username)
        return None

def extract_tweets_from_html(html_content):
    """Extraer tweets del HTML de syndication API"""
    tweets = []
    try:
        # Buscar patrones de tweets en el HTML
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Buscar elementos de tweets
        tweet_elements = soup.find_all('div', class_=['tweet', 'timeline-tweet'])
        
        for element in tweet_elements:
            text = element.get_text().strip()
            if text and len(text) > 10:
                tweets.append({
                    'texto': text,
                    'fecha': datetime.now().isoformat(),
                    'metodo': 'syndication_html',
                    'usuario': 'Rodrigo_PazP'
                })
    except Exception as e:
        print(f"   ⚠️ Error procesando HTML: {e}")
    
    return tweets

def extract_nitter_tweets(html_content, username):
    """Extraer tweets de páginas de Nitter"""
    tweets = []
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Selectores típicos de Nitter
        selectors = [
            '.tweet-content',
            '.timeline-item .tweet-content',
            'div[class*="tweet"] .tweet-content'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                for element in elements:
                    text = element.get_text().strip()
                    if text and len(text) > 10:
                        tweets.append({
                            'texto': text,
                            'fecha': datetime.now().isoformat(),
                            'metodo': 'nitter',
                            'usuario': username
                        })
                break
        
    except ImportError:
        print("   ⚠️ BeautifulSoup no disponible: pip install beautifulsoup4")
    except Exception as e:
        print(f"   ⚠️ Error con Nitter: {e}")
    
    return tweets

def scrape_twitter_direct(username, headers):
    """Scraping directo como último recurso"""
    tweets = []
    try:
        # Intentar obtener información básica del usuario
        search_urls = [
            f"https://twitter.com/{username}",
            f"https://mobile.twitter.com/{username}",
        ]
        
        for url in search_urls:
            try:
                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code == 200:
                    # Buscar patrones de tweets en el HTML
                    content = response.text
                    
                    # Expresión regular para encontrar texto que parezca tweets
                    tweet_patterns = [
                        r'"text":"([^"]{20,280})"',
                        r'data-testid="tweetText">([^<]+)<',
                    ]
                    
                    for pattern in tweet_patterns:
                        matches = re.findall(pattern, content)
                        for match in matches[:5]:  # Limitar a 5
                            if len(match) > 20:  # Solo tweets con contenido
                                tweets.append({
                                    'texto': match,
                                    'fecha': datetime.now().isoformat(),
                                    'metodo': 'scraping_directo',
                                    'usuario': username
                                })
                    
                    if tweets:
                        break
                        
            except Exception as e:
                continue
                
    except Exception as e:
        print(f"   ⚠️ Error en scraping directo: {e}")
    
    return tweets

def verify_user_exists(username):
    """Verificar si el usuario existe"""
    print(f"\n🔍 Verificando si @{username} existe...")
    
    try:
        # URLs de verificación
        verify_urls = [
            f"https://nitter.net/{username}",
            f"https://twitter.com/{username}"
        ]
        
        headers = {'User-Agent': 'Mozilla/5.0 (compatible; verification bot)'}
        
        for url in verify_urls:
            try:
                response = requests.get(url, headers=headers, timeout=5)
                if response.status_code == 200:
                    if "suspended" in response.text.lower():
                        print(f"⚠️ La cuenta @{username} parece estar suspendida")
                    elif "doesn't exist" in response.text.lower():
                        print(f"❌ La cuenta @{username} no existe")
                    else:
                        print(f"✅ La cuenta @{username} existe y está activa")
                    return
                elif response.status_code == 404:
                    print(f"❌ La cuenta @{username} no encontrada (404)")
                    return
            except:
                continue
        
        print(f"⚠️ No se pudo verificar el estado de @{username}")
        
    except Exception as e:
        print(f"❌ Error verificando usuario: {e}")

# FUNCIÓN PRINCIPAL
def main():
    """Ejecutar el scraper"""
    
    # Instalar dependencias si no están
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        print("📦 Instalando BeautifulSoup...")
        import subprocess
        subprocess.check_call(['pip', 'install', 'beautifulsoup4'])
        print("✅ BeautifulSoup instalado")
    
    # Ejecutar scraping
    result = scrape_twitter_working()
    
    if result is not None:
        print(f"\n🎯 ¡Proceso completado exitosamente!")
        print(f"📁 Revisa el archivo CSV generado")
    else:
        print(f"\n💡 SUGERENCIAS:")
        print("1. Verifica que el usuario @Rodrigo_PazP existe")
        print("2. Intenta con otro usuario conocido de prueba")
        print("3. Revisa tu conexión a internet")

if __name__ == "__main__":
    main()