from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import time
import pandas as pd
from datetime import datetime

# Configurar el navegador
options = Options()
options.add_argument("--headless")  # Quita esto si quieres ver el navegador
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])

# Iniciar el navegador
driver = webdriver.Chrome(options=options)

# OPCIONES DE BÚSQUEDA para @Rodrigo_PazP:

# OPCIÓN 1: Tweets DE @Rodrigo_PazP
query = "@Rodrigo_PazP"

# OPCIÓN 2: Tweets que mencionan a @Rodrigo_PazP  
# query = "@Rodrigo_PazP"

# OPCIÓN 3: Tweets DE @Rodrigo_PazP sobre "tuto"
# query = "from:Rodrigo_PazP tuto"

# OPCIÓN 4: Solo el perfil de @Rodrigo_PazP (tweets recientes)
# query = "Rodrigo_PazP"

print(f"🔍 Buscando: {query}")

# URL de búsqueda de Twitter
url = f"https://twitter.com/search?q={query}&src=typed_query&f=live"

try:
    # Cargar la página
    driver.get(url)
    time.sleep(8)  # Esperar más tiempo para que cargue
    
    print("📱 Página cargada, haciendo scroll...")
    
    # Hacer scroll para cargar más tweets
    tweets_data = []
    
    for scroll in range(5):  # Aumenté a 5 scrolls
        print(f"📜 Scroll {scroll + 1}/5...")
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(4)  # Esperar más tiempo
        
        # Extraer tweets después de cada scroll
        tweets = driver.find_elements(By.XPATH, '//div[@data-testid="tweetText"]')
        usernames = driver.find_elements(By.XPATH, '//div[@data-testid="User-Name"]')
        timestamps = driver.find_elements(By.XPATH, '//time')
        
        print(f"   Encontrados: {len(tweets)} tweets")
    
    print("\n" + "="*60)
    print("📋 EXTRAYENDO TWEETS...")
    print("="*60)
    
    # Extraer todos los tweets finales
    tweets = driver.find_elements(By.XPATH, '//article[@data-testid="tweet"]')
    
    for i, tweet_element in enumerate(tweets):
        try:
            # Extraer texto del tweet
            try:
                tweet_text = tweet_element.find_element(By.XPATH, './/div[@data-testid="tweetText"]').text
            except:
                tweet_text = "Sin texto"
            
            # Extraer nombre de usuario
            try:
                username = tweet_element.find_element(By.XPATH, './/div[@data-testid="User-Name"]//span').text
            except:
                username = "Usuario desconocido"
            
            # Extraer timestamp
            try:
                timestamp = tweet_element.find_element(By.XPATH, './/time').get_attribute('datetime')
            except:
                timestamp = datetime.now().isoformat()
            
            # Extraer métricas (likes, retweets, etc.)
            try:
                metrics = tweet_element.find_elements(By.XPATH, './/div[@role="group"]//span')
                likes = metrics[2].text if len(metrics) > 2 else "0"
                retweets = metrics[1].text if len(metrics) > 1 else "0"
                replies = metrics[0].text if len(metrics) > 0 else "0"
            except:
                likes = retweets = replies = "0"
            
            tweet_data = {
                'numero': i + 1,
                'usuario': username,
                'texto': tweet_text,
                'timestamp': timestamp,
                'likes': likes,
                'retweets': retweets,
                'replies': replies,
                'fecha_extraccion': datetime.now().isoformat()
            }
            
            tweets_data.append(tweet_data)
            
            print(f"\n--- Tweet {i+1} ---")
            print(f"👤 Usuario: {username}")
            print(f"📝 Texto: {tweet_text[:100]}...")
            print(f"📅 Fecha: {timestamp}")
            print(f"❤️ Likes: {likes} | 🔄 RT: {retweets} | 💬 Replies: {replies}")
            
        except Exception as e:
            print(f"❌ Error en tweet {i+1}: {e}")
            continue
    
    print("\n" + "="*60)
    print(f"✅ EXTRACCIÓN COMPLETADA: {len(tweets_data)} tweets")
    print("="*60)
    
    # Guardar en CSV
    if tweets_data:
        df = pd.DataFrame(tweets_data)
        filename = f"tweets_{query.replace(':', '_')}_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"💾 Guardado en: {filename}")
        
        # Mostrar estadísticas
        print(f"📊 Usuarios únicos: {df['usuario'].nunique()}")
        print(f"📝 Promedio caracteres: {df['texto'].str.len().mean():.0f}")
    
except Exception as e:
    print(f"❌ Error general: {e}")

finally:
    driver.quit()
    print("🏁 Navegador cerrado")