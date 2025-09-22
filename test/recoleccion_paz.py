# ==========================================
# RECOLECTOR DE TWEETS OPTIMIZADO PARA CUENTA GRATUITA
# Versión especial para evitar Error 429 (Rate Limit)
# ==========================================

import requests
import pandas as pd
from datetime import datetime, timedelta
import time
import json
import logging
import os
from pathlib import Path
import re
from collections import Counter
import matplotlib.pyplot as plt
import seaborn as sns
try:
    from wordcloud import WordCloud
    WORDCLOUD_AVAILABLE = True
except ImportError:
    WORDCLOUD_AVAILABLE = False
    print("⚠️ WordCloud no disponible. Instala con: pip install wordcloud")

class TwitterDataCollectorFree:
    def __init__(self, bearer_token, output_dir="twitter_free"):
        """
        Inicializa el recolector OPTIMIZADO PARA CUENTA GRATUITA
        
        Args:
            bearer_token (str): Token de autenticación de Twitter API
            output_dir (str): Directorio donde guardar los resultados
        """
        self.bearer_token = bearer_token
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Configurar logging
        self.setup_logging()
        
        # Headers para API
        self.headers = {'Authorization': f'Bearer {self.bearer_token}'}
        
        # URLs de la API
        self.search_url = 'https://api.twitter.com/2/tweets/search/recent'
        
        # Configuración ULTRA-CONSERVADORA para cuenta gratuita
        self.config = {
            'max_results': 10,  # Solo 10 tweets por request
            'tweet_fields': 'created_at,public_metrics,author_id,text,lang',  # Campos básicos
            'user_fields': 'name,username,verified',  # Sin métricas para evitar rate limit
            'expansions': 'author_id',
            'pause_between_requests': 65,  # 65 segundos entre cada request
            'pause_after_rate_limit': 900,  # 15 minutos
            'max_retries': 2,
            'max_tweets_per_day': 40,  # Límite conservador por día
            'timeout': 30  # Timeout para requests
        }
        
        # Estadísticas de la sesión
        self.session_stats = {
            'tweets_collected': 0,
            'api_calls': 0,
            'rate_limits_hit': 0,
            'errors': 0,
            'start_time': None,
            'end_time': None
        }
    
    def setup_logging(self):
        """Configura el sistema de logging"""
        log_file = self.output_dir / f"twitter_free_{datetime.now().strftime('%Y%m%d_%H%M')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        self.logger.info("🐦🆓 Twitter Collector - MODO CUENTA GRATUITA")
    
    def validate_token_and_limits(self):
        """Valida token y verifica límites de cuenta gratuita"""
        self.logger.info("🔐 Validando token para cuenta gratuita...")
        
        test_params = {
            'query': 'hello',
            'max_results': 10,
            'tweet.fields': 'created_at'
        }
        
        try:
            response = requests.get(
                self.search_url, 
                headers=self.headers, 
                params=test_params,
                timeout=30
            )
            
            if response.status_code == 401:
                self.logger.error("❌ Token inválido o expirado")
                self.logger.info("💡 Verifica tu Bearer Token en: https://developer.twitter.com/")
                return False
                
            elif response.status_code == 403:
                self.logger.error("❌ Sin permisos para Twitter API v2")
                self.logger.info("💡 Asegúrate de tener acceso a Essential (gratuito)")
                return False
                
            elif response.status_code == 429:
                self.logger.warning("⚠️ Ya tienes rate limit activo")
                self.logger.info("⏰ Espera 15 minutos antes de ejecutar")
                return False
                
            elif response.status_code == 200:
                self.logger.info("✅ Token válido - Cuenta gratuita confirmada")
                return True
                
            else:
                self.logger.error(f"❌ Error inesperado: {response.status_code}")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Error de conexión: {e}")
            return False
    
    def make_safe_api_request(self, params, retries=0):
        """
        Hace petición ULTRA-SEGURA para evitar Error 429
        """
        # PAUSA OBLIGATORIA antes de cada request
        if self.session_stats['api_calls'] > 0:
            wait_time = self.config['pause_between_requests']
            self.logger.info(f"😴 Pausa obligatoria: {wait_time} segundos...")
            for i in range(wait_time, 0, -10):
                if i <= 10:
                    self.logger.info(f"⏰ {i}s restantes...")
                    time.sleep(i)
                    break
                else:
                    time.sleep(10)
        
        try:
            self.session_stats['api_calls'] += 1
            self.logger.info(f"📡 API Request #{self.session_stats['api_calls']}")
            
            response = requests.get(
                self.search_url, 
                headers=self.headers, 
                params=params,
                timeout=self.config['timeout']
            )
            
            # ERROR 429 - RATE LIMIT (el que tenías)
            if response.status_code == 429:
                self.session_stats['rate_limits_hit'] += 1
                self.logger.warning(f"🚫 ERROR 429 - RATE LIMIT #{self.session_stats['rate_limits_hit']}")
                self.logger.warning("🕐 INICIANDO ESPERA DE 15 MINUTOS...")
                
                # Mostrar countdown de 15 minutos
                total_wait = 900  # 15 minutos
                for minutes_left in range(15, 0, -1):
                    self.logger.info(f"⏳ Esperando... {minutes_left} minutos restantes")
                    time.sleep(60)  # Esperar 1 minuto
                
                self.logger.info("✅ Espera completada - Reintentando...")
                return self.make_safe_api_request(params, retries)
            
            # ERROR 401 - Token inválido
            elif response.status_code == 401:
                self.logger.error("❌ Token inválido - Verifica tu Bearer Token")
                return None
            
            # ERROR 403 - Sin permisos
            elif response.status_code == 403:
                self.logger.error("❌ Sin permisos - Verifica acceso a API v2")
                return None
            
            # ERROR 400 - Bad Request
            elif response.status_code == 400:
                self.logger.error(f"❌ Bad Request: {response.text}")
                self.logger.info("💡 Posible causa: Query muy complejo o fechas incorrectas")
                return None
            
            # ERRORES DEL SERVIDOR (500+)
            elif response.status_code >= 500:
                if retries < self.config['max_retries']:
                    self.logger.warning(f"⚠️ Error servidor {response.status_code} - Reintentando...")
                    time.sleep(120)  # 2 minutos
                    return self.make_safe_api_request(params, retries + 1)
                else:
                    self.logger.error("❌ Error de servidor persistente")
                    return None
            
            # SUCCESS 200
            elif response.status_code == 200:
                data = response.json()
                tweet_count = len(data.get('data', []))
                self.logger.info(f"✅ ÉXITO: {tweet_count} tweets obtenidos")
                return data
            
            # OTROS ERRORES
            else:
                self.logger.error(f"❌ Error {response.status_code}: {response.text}")
                return None
                
        except requests.exceptions.Timeout:
            self.logger.error("❌ Timeout - Conexión lenta")
            if retries < self.config['max_retries']:
                time.sleep(60)
                return self.make_safe_api_request(params, retries + 1)
            return None
            
        except Exception as e:
            self.logger.error(f"❌ Error inesperado: {e}")
            return None
    
    def collect_tweets_safe(self, query, start_date, end_date):
        """
        Recolección ULTRA-SEGURA para cuenta gratuita
        """
        self.session_stats['start_time'] = datetime.now()
        
        # Validar token
        if not self.validate_token_and_limits():
            return None
        
        # Validar fechas para cuenta gratuita (máximo 7 días)
        now = datetime.utcnow()
        start_dt = datetime.strptime(f"{start_date}T00:00:00Z", '%Y-%m-%dT%H:%M:%SZ')
        end_dt = datetime.strptime(f"{end_date}T23:59:59Z", '%Y-%m-%dT%H:%M:%SZ')
        
        # Verificar límite de 7 días
        if (now - start_dt).days > 7:
            max_date = (now - timedelta(days=7)).strftime('%Y-%m-%d')
            self.logger.error(f"❌ CUENTA GRATUITA: Solo últimos 7 días")
            self.logger.info(f"💡 Fecha más antigua permitida: {max_date}")
            return None
        
        # Ajustar end_date si es futuro
        if end_dt > now:
            end_dt = now
            end_date = now.strftime('%Y-%m-%d')
        
        self.logger.info("="*60)
        self.logger.info("🆓 INICIANDO RECOLECCIÓN PARA CUENTA GRATUITA")
        self.logger.info("="*60)
        self.logger.info(f"🔍 Query: {query}")
        self.logger.info(f"📅 Desde: {start_date}")
        self.logger.info(f"📅 Hasta: {end_date}")
        self.logger.info(f"🐌 Velocidad: {self.config['pause_between_requests']}s entre requests")
        self.logger.info(f"🎯 Límite: {self.config['max_tweets_per_day']} tweets/día")
        self.logger.info("="*60)
        
        all_tweets = []
        current_date = start_dt
        day_number = 0
        
        # Procesar día por día
        while current_date < end_dt:
            day_number += 1
            next_date = current_date + timedelta(days=1)
            if next_date > end_dt:
                next_date = end_dt
                
            self.logger.info(f"📅 DÍA {day_number}: {current_date.strftime('%Y-%m-%d')}")
            
            # Parámetros para la búsqueda del día
            params = {
                'query': query,
                'start_time': current_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                'end_time': next_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                'max_results': self.config['max_results'],
                'tweet.fields': self.config['tweet_fields'],
                'user.fields': self.config['user_fields'],
                'expansions': self.config['expansions']
            }
            
            tweets_today = 0
            next_token = None
            
            # Recolectar tweets del día
            while tweets_today < self.config['max_tweets_per_day']:
                if next_token:
                    params['next_token'] = next_token
                
                # Hacer petición segura
                data = self.make_safe_api_request(params)
                
                if not data:
                    self.logger.warning("⚠️ No se pudo obtener datos")
                    break
                
                # Procesar tweets
                tweet_data = data.get('data', [])
                if not tweet_data:
                    self.logger.info("ℹ️ No más tweets disponibles para este día")
                    break
                
                # Procesar usuarios
                users = {}
                if 'includes' in data and 'users' in data['includes']:
                    for user in data['includes']['users']:
                        users[user['id']] = user
                
                # Procesar cada tweet
                for tweet in tweet_data:
                    if tweets_today >= self.config['max_tweets_per_day']:
                        break
                        
                    processed_tweet = self.process_tweet_safe(tweet, users)
                    all_tweets.append(processed_tweet)
                    tweets_today += 1
                    self.session_stats['tweets_collected'] += 1
                
                self.logger.info(f"✅ Recolectados {len(tweet_data)} tweets (Día: {tweets_today})")
                
                # Verificar next_token
                next_token = data.get('meta', {}).get('next_token')
                if not next_token:
                    break
                
                # Si alcanzamos el límite diario
                if tweets_today >= self.config['max_tweets_per_day']:
                    self.logger.info(f"🎯 Límite diario alcanzado: {tweets_today} tweets")
                    break
            
            self.logger.info(f"📊 Total del día {day_number}: {tweets_today} tweets")
            
            # Pausa entre días (si no es el último día)
            current_date = next_date
            if current_date < end_dt:
                self.logger.info("😴 Pausa de 2 minutos entre días...")
                time.sleep(120)
        
        self.session_stats['end_time'] = datetime.now()
        
        # Convertir a DataFrame
        if all_tweets:
            df = pd.DataFrame(all_tweets)
            df['created_at'] = pd.to_datetime(df['created_at'])
            df = df.sort_values('created_at').reset_index(drop=True)
            
            self.logger.info("="*60)
            self.logger.info("🎉 RECOLECCIÓN COMPLETADA")
            self.logger.info("="*60)
            self.logger.info(f"📊 Total tweets: {len(df)}")
            self.logger.info(f"🔄 API calls: {self.session_stats['api_calls']}")
            self.logger.info(f"⚠️ Rate limits: {self.session_stats['rate_limits_hit']}")
            self.logger.info(f"⏱️ Duración: {self.session_stats['end_time'] - self.session_stats['start_time']}")
            
            self.save_results(df, query)
            return df
        else:
            self.logger.warning("⚠️ No se recolectaron tweets")
            return None
    
    def process_tweet_safe(self, tweet_data, users_dict):
        """Procesa tweet con información básica para cuenta gratuita"""
        author_id = tweet_data.get('author_id')
        author_info = users_dict.get(author_id, {})
        metrics = tweet_data.get('public_metrics', {})
        text = tweet_data.get('text', '')
        
        return {
            'id': tweet_data.get('id'),
            'created_at': tweet_data.get('created_at'),
            'text': text,
            'clean_text': re.sub(r'http[s]?://\S+|@\w+|#\w+', '', text).strip(),
            'lang': tweet_data.get('lang', 'unknown'),
            'like_count': metrics.get('like_count', 0),
            'retweet_count': metrics.get('retweet_count', 0),
            'reply_count': metrics.get('reply_count', 0),
            'quote_count': metrics.get('quote_count', 0),
            'total_engagement': (
                metrics.get('like_count', 0) + 
                metrics.get('retweet_count', 0) + 
                metrics.get('reply_count', 0)
            ),
            'author_id': author_id,
            'author_username': author_info.get('username', 'unknown'),
            'author_name': author_info.get('name', 'unknown'),
            'author_verified': author_info.get('verified', False),
            'word_count': len(text.split()),
            'hashtag_count': len(re.findall(r'#\w+', text)),
            'mention_count': len(re.findall(r'@\w+', text))
        }
    
    def save_results(self, df, query):
        """Guarda resultados optimizados para cuenta gratuita"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        query_clean = re.sub(r'[^\w\-_\.]', '_', query)[:30]
        
        # CSV principal
        csv_file = self.output_dir / f"tweets_{query_clean}_{timestamp}.csv"
        df.to_csv(csv_file, index=False, encoding='utf-8-sig')
        
        # Excel con análisis básico
        excel_file = self.output_dir / f"tweets_analysis_{query_clean}_{timestamp}.xlsx"
        with pd.ExcelWriter(excel_file, engine='xlsxwriter') as writer:
            # Todos los tweets
            df.to_excel(writer, sheet_name='Todos_los_Tweets', index=False)
            
            # Top engagement
            if len(df) > 0:
                top_tweets = df.nlargest(min(20, len(df)), 'total_engagement')
                top_tweets.to_excel(writer, sheet_name='Top_Engagement', index=False)
            
            # Estadísticas por usuario
            if len(df) > 0:
                user_stats = df.groupby('author_username').agg({
                    'id': 'count',
                    'like_count': 'sum',
                    'retweet_count': 'sum',
                    'total_engagement': 'sum'
                }).rename(columns={'id': 'tweet_count'}).sort_values('tweet_count', ascending=False)
                user_stats.to_excel(writer, sheet_name='Stats_Usuarios')
        
        # Estadísticas de sesión
        stats = {
            'fecha_recoleccion': datetime.now().isoformat(),
            'query_usada': query,
            'total_tweets': len(df),
            'usuarios_unicos': df['author_username'].nunique() if len(df) > 0 else 0,
            'api_calls_realizadas': self.session_stats['api_calls'],
            'rate_limits_encontrados': self.session_stats['rate_limits_hit'],
            'duracion_total': str(self.session_stats['end_time'] - self.session_stats['start_time']),
            'configuracion_usada': self.config
        }
        
        stats_file = self.output_dir / f"session_stats_{timestamp}.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"💾 Archivos guardados:")
        self.logger.info(f"   📊 CSV: {csv_file}")
        self.logger.info(f"   📋 Excel: {excel_file}")
        self.logger.info(f"   📄 Stats: {stats_file}")

# ==========================================
# FUNCIÓN PRINCIPAL PARA CUENTA GRATUITA
# ==========================================

def main():
    """
    Función principal ESPECÍFICA PARA CUENTA GRATUITA
    ¡NO modifiques los tiempos de espera!
    """
    
    print("="*70)
    print("🐦🆓 TWITTER COLLECTOR - CUENTA GRATUITA")
    print("="*70)
    print("⚠️  CONFIGURADO ESPECIALMENTE PARA EVITAR ERROR 429")
    print("🐌 Modo ultra-lento: 65 segundos entre requests")
    print("🎯 Límite conservador: 40 tweets por día")
    print("📅 Solo últimos 7 días (límite gratuito)")
    print("="*70)
    
    # ¡CAMBIA SOLO ESTOS VALORES!
    BEARER_TOKEN = 'AAAAAAAAAAAAAAAAAAAAANcw4AEAAAAAh5FIl7NsBEy7qlyCcu02OSQF5Fs%3DWkjdZLP9ZRURV60SJbNmCW6alyX1PbXBYFvNPiQ5JupKtWPu6O'
    
    # Query simplificada (no uses OR, paréntesis complejos, etc.)
#OPCIÓN 1: Solo tweets DE @Rodrigo_PazP
#query = 'from:Rodrigo_PazP -is:retweet'
# OPCIÓN 2: Tweets que MENCIONAN a @Rodrigo_PazP
#query = '@Rodrigo_PazP -is:retweet'
# OPCIÓN 3: Tweets DE @Rodrigo_PazP sobre un tema específico
#query = 'from:Rodrigo_PazP tuto -is:retweet'
# OPCIÓN 4: Combinación - tweets DE él O que lo mencionan
#query = '(from:Rodrigo_PazP OR @Rodrigo_PazP) -is:retweet'
# OPCIÓN 5: Solo tweets DE @Rodrigo_PazP en español
#query = 'from:Rodrigo_PazP lang:es -is:retweet'
    query = '@Rodrigo_PazP lang:es -is:retweet'
    
    # Fechas automáticas para los últimos 7 días
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=6)).strftime('%Y-%m-%d')
    
    print(f"🔍 Buscando: '{query}'")
    print(f"📅 Desde: {start_date}")
    print(f"📅 Hasta: {end_date}")
    print("="*70)
    
    # Crear recolector
    collector = TwitterDataCollectorFree(
        bearer_token=BEARER_TOKEN,
        output_dir="twitter_free_results"
    )
    
    # Recolectar tweets
    df = collector.collect_tweets_safe(
        query=query,
        start_date=start_date,
        end_date=end_date
    )
    
    # Mostrar resultados
    if df is not None and len(df) > 0:
        print("\n" + "="*70)
        print("🎉 ¡RECOLECCIÓN EXITOSA!")
        print("="*70)
        print(f"📊 Total tweets recolectados: {len(df)}")
        print(f"📅 Período: {df['created_at'].min()} → {df['created_at'].max()}")
        print(f"👥 Usuarios únicos: {df['author_username'].nunique()}")
        print(f"❤️ Total likes: {df['like_count'].sum():,}")
        print(f"🔄 Total retweets: {df['retweet_count'].sum():,}")
        print(f"💬 Total replies: {df['reply_count'].sum():,}")
        print(f"🔄 API calls realizadas: {collector.session_stats['api_calls']}")
        
        if collector.session_stats['rate_limits_hit'] > 0:
            print(f"⚠️ Rate limits encontrados: {collector.session_stats['rate_limits_hit']}")
            print("✅ Todos manejados automáticamente")
        else:
            print("✅ Sin rate limits - Configuración perfecta!")
        
        # Top tweets
        if len(df) >= 3:
            print(f"\n🔥 Top 3 tweets por engagement:")
            top_tweets = df.nlargest(3, 'total_engagement')
            for i, (_, tweet) in enumerate(top_tweets.iterrows(), 1):
                print(f"{i}. @{tweet['author_username']}: {tweet['text'][:60]}...")
                print(f"   💪 {tweet['total_engagement']} engagement total")
        
        print(f"\n📁 Archivos guardados en: twitter_free_results/")
        print("="*70)
        
    else:
        print("\n❌ NO SE RECOLECTARON TWEETS")
        print("🔧 POSIBLES CAUSAS:")
        print("1. Token inválido o expirado")
        print("2. No hay tweets para esa búsqueda en el período")
        print("3. Límites de API ya agotados por hoy")
        print("4. Problema de conexión a internet")
        print("\n💡 SOLUCIONES:")
        print("• Verifica tu Bearer Token")
        print("• Intenta una búsqueda más general")
        print("• Espera unas horas si agotaste límites")

if __name__ == "__main__":
    main()