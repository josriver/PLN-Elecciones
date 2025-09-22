import praw
import pandas as pd
import os
from datetime import datetime, timezone
import time
import logging
from typing import List, Dict, Optional
import re
from dotenv import load_dotenv

# Cargar variables del archivo .env
load_dotenv()

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('reddit_scraper.log'),
        logging.StreamHandler()
    ]
)

class RedditCandidatesScraper:
    """
    Scraper especializado para recolectar información sobre candidatos
    de la segunda vuelta electoral en Bolivia: Tuto Quiroga y Rodrigo Paz
    """
    
    def __init__(self):
        """Inicializa el scraper con configuración segura"""
        self.reddit = None
        
        # CORREGIDO: Keywords más amplias y precisas
        self.candidates = {
            'tuto_quiroga': [
                'tuto quiroga', 'jorge quiroga', 'quiroga ramirez', 'quiroga',
                'tuto', 'jorge tuto quiroga', 'jorge tuto', 
                'LIBRE 21', 'libre21', 'libre', 'adn', 'accion democratica',
                'ex presidente quiroga', 'tuto presidente'
            ],
            'rodrigo_paz': [
                'rodrigo paz', 'paz zamora', 'rodrigo paz zamora', 'rodrigo',
                'paz', 'zamora', 'PDC', 'partido democrata cristiano',
                'mir', 'movimiento izquierda revolucionaria',
                'ex vicepresidente paz', 'rodrigo presidente'
            ]
        }
        
        # Términos adicionales relacionados con la segunda vuelta
        self.election_terms = [
            'segunda vuelta', 'ballotage', 'elecciones bolivia',
            'presidenciales 2025', 'voto bolivia', 'campaña electoral bolivia',
            'candidatos bolivia', 'presidente bolivia', 'elecciones generales'
        ]
        
        self.setup_reddit_connection()
    
    def setup_reddit_connection(self) -> None:
        """
        Configura la conexión a Reddit usando variables de entorno
        """
        try:
            # IMPORTANTE: .env con las credenciales
            client_id = os.getenv('REDDIT_CLIENT_ID')
            client_secret = os.getenv('REDDIT_CLIENT_SECRET')
            user_agent = os.getenv('REDDIT_USER_AGENT', 'AnalisisEleccionesBot/1.0')
            
            if not client_id or not client_secret:
                raise ValueError(
                    "Credenciales faltantes. Crea un archivo .env con:\n"
                    "REDDIT_CLIENT_ID=tu_client_id\n"
                    "REDDIT_CLIENT_SECRET=tu_client_secret\n"
                    "REDDIT_USER_AGENT=tu_user_agent"
                )
            
            self.reddit = praw.Reddit(
                client_id=client_id,
                client_secret=client_secret,
                user_agent=user_agent
            )
            
            # Verificar conexión
            self.reddit.user.me()
            logging.info(" Conexión a Reddit establecida correctamente")
            
        except Exception as e:
            logging.error(f"[ERROR] Error conectando a Reddit: {e}")
            raise
    
    def clean_text(self, text: str) -> str:
        """Limpia texto para análisis de sentimientos"""
        if not text:
            return ""
        
        # Remover URLs
        text = re.sub(r'http\S+|www\S+|https\S+', '', text, flags=re.MULTILINE)
        # Remover menciones de usuario
        text = re.sub(r'@\w+', '', text)
        # Remover caracteres especiales excesivos pero mantener acentos
        text = re.sub(r'[^\w\s\.\,\!\?\-\:\ñáéíóúüÑÁÉÍÓÚÜ]', ' ', text)
        # Normalizar espacios
        text = ' '.join(text.split())
        
        return text.strip()
    
    def identify_candidate_mentions(self, text: str) -> List[str]:
        """
        CORREGIDO: Identifica qué candidatos se mencionan en el texto con mejor precisión
        """
        text_lower = text.lower()
        mentioned_candidates = []
        
        # Logging para debug
        logging.debug(f"Analizando texto: {text_lower[:100]}...")
        
        for candidate, keywords in self.candidates.items():
            candidate_found = False
            for keyword in keywords:
                # Búsqueda más flexible - también busca palabras parciales
                if len(keyword) > 3:  # Para keywords largas, búsqueda exacta
                    if keyword.lower() in text_lower:
                        if candidate not in mentioned_candidates:
                            mentioned_candidates.append(candidate)
                            logging.debug(f"  ✓ Encontrado {candidate} con keyword: '{keyword}'")
                            candidate_found = True
                        break
                else:  # Para keywords cortas, búsqueda de palabra completa
                    if re.search(r'\b' + re.escape(keyword.lower()) + r'\b', text_lower):
                        if candidate not in mentioned_candidates:
                            mentioned_candidates.append(candidate)
                            logging.debug(f"  ✓ Encontrado {candidate} con keyword: '{keyword}'")
                            candidate_found = True
                        break
        
        return mentioned_candidates
    
    def extract_post_data(self, post) -> Dict:
        """
        Extrae datos relevantes de un post para análisis de sentimientos
        """
        try:
            # Convertir timestamp a fecha legible
            created_date = datetime.fromtimestamp(
                post.created_utc, 
                tz=timezone.utc
            ).strftime('%Y-%m-%d %H:%M:%S')
            
            # Texto completo del post
            full_text = f"{post.title} {post.selftext}".strip()
            cleaned_text = self.clean_text(full_text)
            
            # Identificar candidatos mencionados
            candidates_mentioned = self.identify_candidate_mentions(cleaned_text)
            
            return {
                'id': post.id,
                'title': post.title,
                'text': post.selftext,
                'full_text': cleaned_text,
                'author': str(post.author) if post.author else '[deleted]',
                'score': post.score,
                'upvote_ratio': post.upvote_ratio,
                'num_comments': post.num_comments,
                'created_utc': post.created_utc,
                'created_date': created_date,
                'url': post.url,
                'permalink': f"https://reddit.com{post.permalink}",
                'subreddit': post.subreddit.display_name,
                'is_video': post.is_video,
                'is_self': post.is_self,
                'candidates_mentioned': ','.join(candidates_mentioned),
                'num_candidates_mentioned': len(candidates_mentioned),
                'text_length': len(cleaned_text),
                'raw_title': post.title,  # Para debugging
                'raw_text': post.selftext   # Para debugging
            }
        except Exception as e:
            logging.error(f"Error extrayendo datos del post {post.id}: {e}")
            return None
    
    def search_subreddit(self, subreddit_name: str, search_terms: List[str], 
                        limit: int = 100) -> List[Dict]:
        """
        Busca posts en un subreddit específico
        """
        posts_data = []
        
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            logging.info(f"🔍 Buscando en r/{subreddit_name}")
            
            # Buscar también posts recientes sin términos específicos
            # para capturar menciones que pudimos haber perdido
            recent_posts = subreddit.hot(limit=50)  # Posts más populares recientes
            
            for post in recent_posts:
                post_data = self.extract_post_data(post)
                if post_data and post_data['text_length'] > 10:
                    # Solo agregar si menciona algún candidato
                    if post_data['num_candidates_mentioned'] > 0:
                        posts_data.append(post_data)
            
            # Búsqueda por términos específicos
            for term in search_terms:
                logging.info(f"  - Término: '{term}'")
                
                # Buscar posts
                posts = subreddit.search(
                    term, 
                    sort="new", 
                    time_filter="year",  # AMPLIADO: Buscar en todo el año
                    limit=limit
                )
                
                for post in posts:
                    post_data = self.extract_post_data(post)
                    if post_data and post_data['text_length'] > 10:  # Filtrar posts muy cortos
                        posts_data.append(post_data)
                
                # Rate limiting -  API
                time.sleep(1)
        
        except Exception as e:
            logging.error(f"Error buscando en r/{subreddit_name}: {e}")
        
        return posts_data
    
    def collect_candidate_data(self, subreddits: List[str] = None, 
                             max_posts_per_subreddit: int = 150) -> pd.DataFrame:
        """
        Recolecta datos sobre los candidatos de múltiples subreddits
        """
        if subreddits is None:
            # AMPLIADO: Más subreddits relevantes
            subreddits = [
                'Bolivia', 'BOLIVIA', 'bolivia', 
                'latinoamerica', 'LatinAmerica', 
                'es', 'Spanish',
                'asklatinamerica', 'AskLatinAmerica',
                'southamerica', 'politics'
            ]
        
        all_posts = []
        
        # Crear lista completa de términos de búsqueda
        search_terms = []
        for candidate_terms in self.candidates.values():
            search_terms.extend(candidate_terms)
        search_terms.extend(self.election_terms)
        
        # Remover duplicados manteniendo orden
        search_terms = list(dict.fromkeys(search_terms))
        
        logging.info(f" Iniciando recolección de datos")
        logging.info(f" Términos de búsqueda: {len(search_terms)}")
        logging.info(f" Subreddits objetivo: {subreddits}")
        
        for subreddit_name in subreddits:
            try:
                posts = self.search_subreddit(
                    subreddit_name, 
                    search_terms, 
                    max_posts_per_subreddit
                )
                all_posts.extend(posts)
                logging.info(f"   {len(posts)} posts recolectados de r/{subreddit_name}")
                
                # Log de debug para ver qué se está encontrando
                tuto_count = sum(1 for p in posts if 'tuto_quiroga' in p.get('candidates_mentioned', ''))
                rodrigo_count = sum(1 for p in posts if 'rodrigo_paz' in p.get('candidates_mentioned', ''))
                logging.info(f"    🔹 Tuto Quiroga: {tuto_count}, Rodrigo Paz: {rodrigo_count}")
                
            except Exception as e:
                logging.error(f"  [ERROR] Error en r/{subreddit_name}: {e}")
                continue
        
        # Crear DataFrame y remover duplicados
        if all_posts:
            df = pd.DataFrame(all_posts)
            # Remover duplicados basado en ID
            df = df.drop_duplicates(subset=['id'])
            # Ordenar por fecha (más recientes primero)
            df = df.sort_values('created_utc', ascending=False)
            
            logging.info(f" Total de posts únicos recolectados: {len(df)}")
            
            # DEBUGGING: Mostrar algunos ejemplos de texto para verificar
            logging.info(" DEBUGGING - Ejemplos de posts encontrados:")
            for idx, row in df.head(3).iterrows():
                logging.info(f"  Post {idx}: {row['title'][:100]}...")
                logging.info(f"    Candidatos: {row['candidates_mentioned']}")
            
            return df
        else:
            logging.warning(" No se recolectaron datos")
            return pd.DataFrame()
    
    def save_data(self, df: pd.DataFrame, filename: str = None) -> str:
        """
        CORREGIDO: Guarda los datos en CSV con análisis corregido
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"reddit_candidatos_bolivia_{timestamp}.csv"
        
        try:
            # Verificar si el directorio existe
            os.makedirs('data', exist_ok=True)
            filepath = os.path.join('data', filename)
            
            df.to_csv(filepath, index=False, encoding='utf-8-sig')
            
            # CORREGIDO: Estadísticas con nombres correctos
            paz_mentions = len(df[df['candidates_mentioned'].str.contains('rodrigo_paz', na=False)])
            quiroga_mentions = len(df[df['candidates_mentioned'].str.contains('tuto_quiroga', na=False)])  # CORREGIDO
            both_mentions = len(df[df['candidates_mentioned'].str.contains('rodrigo_paz.*tuto_quiroga|tuto_quiroga.*rodrigo_paz', na=False)])
            
            logging.info(f" Datos guardados en: {filepath}")
            logging.info(f" Estadísticas CORREGIDAS:")
            logging.info(f"  - Posts mencionando a Rodrigo Paz: {paz_mentions}")
            logging.info(f"  - Posts mencionando a Tuto Quiroga: {quiroga_mentions}")  # CORREGIDO
            logging.info(f"  - Posts mencionando ambos candidatos: {both_mentions}")
            logging.info(f"  - Promedio de comentarios por post: {df['num_comments'].mean():.1f}")
            logging.info(f"  - Promedio de score por post: {df['score'].mean():.1f}")
            
            # NUEVO: Análisis detallado para debugging
            logging.info("\n🔍 ANÁLISIS DETALLADO:")
            
            # Mostrar algunos posts de cada candidato
            paz_posts = df[df['candidates_mentioned'].str.contains('rodrigo_paz', na=False)]
            quiroga_posts = df[df['candidates_mentioned'].str.contains('tuto_quiroga', na=False)]
            
            if len(paz_posts) > 0:
                logging.info(f" Ejemplos de posts sobre Rodrigo Paz:")
                for idx, row in paz_posts.head(3).iterrows():
                    logging.info(f"  - {row['title'][:80]}...")
            
            if len(quiroga_posts) > 0:
                logging.info(f" Ejemplos de posts sobre Tuto Quiroga:")
                for idx, row in quiroga_posts.head(3).iterrows():
                    logging.info(f"  - {row['title'][:80]}...")
            else:
                logging.warning(" No se encontraron posts sobre Tuto Quiroga - revisar keywords")
                # Buscar posibles menciones que no se capturaron
                possible_quiroga = df[df['full_text'].str.contains('quiroga|tuto', case=False, na=False)]
                if len(possible_quiroga) > 0:
                    logging.info(" Posts que mencionan 'quiroga' o 'tuto' pero no se categorizaron:")
                    for idx, row in possible_quiroga.head(3).iterrows():
                        logging.info(f"  - {row['title'][:80]}...")
                        logging.info(f"    Texto: {row['full_text'][:100]}...")
            
            return filepath
            
        except Exception as e:
            logging.error(f"Error guardando datos: {e}")
            raise

def main():
    """
    Función principal para ejecutar el scraper
    """
    scraper = RedditCandidatesScraper()
    
    try:
        # Recolectar datos
        df = scraper.collect_candidate_data(
            subreddits=['Bolivia', 'BOLIVIA', 'latinoamerica', 'es'], 
            max_posts_per_subreddit=200
        )
        
        if not df.empty:
            # Guardar datos
            filepath = scraper.save_data(df)
            
            print("\n" + "="*60)
            print(" RECOLECCIÓN COMPLETADA EXITOSAMENTE")
            print("="*60)
            print(f" Archivo guardado: {filepath}")
            print(f" Total posts recolectados: {len(df)}")
            print(f"Rango de fechas: {df['created_date'].min()} a {df['created_date'].max()}")
            print("\n Próximos pasos recomendados:")
            print("1. Revisar el archivo CSV generado")
            print("2. Limpiar datos duplicados si es necesario")  
            print("3. Proceder con análisis de sentimientos")
            print("4. Crear visualizaciones de tendencias")
            
        else:
            print(" No se encontraron datos. Verifica:")
            print("- Conexión a internet")
            print("- Credenciales de Reddit")
            print("- Términos de búsqueda")
            
    except Exception as e:
        logging.error(f"Error en ejecución principal: {e}")
        print(f"[ERROR] Error: {e}")

if __name__ == "__main__":
    main()