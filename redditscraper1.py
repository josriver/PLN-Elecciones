import praw
import pandas as pd
import os
from datetime import datetime, timezone, timedelta
import time
import logging
from typing import List, Dict, Optional, Set
import re
from dotenv import load_dotenv
import json
from collections import Counter
import requests

# Cargar variables del archivo .env
load_dotenv()

# Configuración de logging mejorada
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('reddit_bolivia_enhanced.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class RedditBoliviaEnhancedScraper:
    """
    Scraper MEJORADO para recolección MASIVA de información sobre 
    Tuto Quiroga y Rodrigo Paz en la segunda vuelta electoral de Bolivia
    """
    
    def __init__(self):
        """Inicializa el scraper con configuración expandida"""
        self.reddit = None
        
        # CANDIDATOS CON BÚSQUEDAS MUY AMPLIADAS
        self.candidates = {
            'tuto_quiroga': {
                'nombres': [
                    'tuto quiroga', 'jorge quiroga', 'jorge tuto quiroga',
                    'quiroga ramirez', 'tuto', 'jorge quiroga ramirez',
                    'ex presidente quiroga', 'expresidente quiroga'
                ],
                'partidos': [
                    'adn', 'accion democratica nacional', 'acción democrática',
                    'alianza democratica', 'coalicion tuto'
                ],
                'aliases': [
                    'el tuto', 'tuto president', 'quiroga presidente',
                    'jorge tuto', 'tuto bolivia'
                ],
                'hashtags': [
                    '#TutoQuiroga', '#JorgeQuiroga', '#ADN', '#TutoPresidente',
                    '#QuirogaBolivia', '#VotaTuto', '#TutoGana'
                ]
            },
            'rodrigo_paz': {
                'nombres': [
                    'rodrigo paz', 'paz zamora', 'rodrigo paz zamora',
                    'rodrigo', 'paz pereira', 'rodrigo paz pereira'
                ],
                'partidos': [
                    'mir', 'movimiento izquierda revolucionaria',
                    'movimiento de la izquierda revolucionaria',
                    'coalicion rodrigo', 'frente rodrigo paz'
                ],
                'aliases': [
                    'rodrigo presidente', 'paz presidente', 'rodrigo bolivia',
                    'el rodrigo', 'rodrigo paz bolivia'
                ],
                'hashtags': [
                    '#RodrigoPaz', '#PazZamora', '#MIR', '#RodrigoPresidente',
                    '#PazBolivia', '#VotaRodrigo', '#RodrigoGana'
                ]
            }
        }
        
        # TÉRMINOS ELECTORALES AMPLIADOS
        self.election_terms = [
            # Términos generales
            'segunda vuelta bolivia', 'ballotage bolivia', 'elecciones bolivia',
            'presidenciales bolivia', 'bolivia elecciones', 'voto bolivia',
            'campaña electoral bolivia', 'candidatos bolivia',
            
            # Términos específicos 2024-2025
            'elecciones 2024 bolivia', 'presidenciales 2024', 'bolivia 2024',
            'segunda vuelta 2024', 'ballotage 2024', 'runoff bolivia',
            
            # Términos de debate y comparación
            'debate presidencial bolivia', 'tuto vs rodrigo', 'quiroga vs paz',
            'candidatos presidenciales bolivia', 'quien ganara bolivia',
            
            # Términos de resultados y encuestas
            'encuestas bolivia', 'sondeos bolivia', 'resultados bolivia',
            'ganador bolivia', 'pronosticos bolivia', 'quien va ganar',
            
            # Términos relacionados con votación
            'votar bolivia', 'sufragio bolivia', 'urnas bolivia',
            'padron electoral bolivia', 'tse bolivia', 'oep bolivia'
        ]
        
        # SUBREDDITS EXPANDIDOS (incluye internacionales)
        self.target_subreddits = {
            # Subreddits bolivianos principales
            'bolivia_main': ['Bolivia', 'BOLIVIA', 'bolivia'],
            
            # Subreddits latinoamericanos
            'latin_america': [
                'latinoamerica', 'LatinAmerica', 'es', 'Spanish',
                'asklatinamerica', 'AskLatinAmerica', 'redditores'
            ],
            
            # Subreddits de noticias y política
            'news_politics': [
                'worldnews', 'news', 'politics', 'internationalnews',
                'LatinAmericaPolitics', 'southamerica', 'SouthAmerica'
            ],
            
            # Subreddits de países vecinos (por spillover)
            'neighbors': [
                'argentina', 'brasil', 'chile', 'peru', 'Paraguay',
                'Colombia', 'Ecuador', 'uruguay'
            ],
            
            # Subreddits especializados
            'specialized': [
                'democrats', 'republicans', 'PoliticalDiscussion',
                'Elections', 'Vote', 'Democracy'
            ]
        }
        
        # Configuración de recolección
        self.collection_config = {
            'max_posts_per_subreddit': 300,
            'max_posts_per_search': 150,
            'time_filters': ['month', 'week', 'all'],
            'sort_methods': ['new', 'hot', 'top', 'relevance'],
            'min_text_length': 5,
            'max_age_days': 90,
            'enable_comments': True,
            'max_comments_per_post': 50
        }
        
        self.setup_reddit_connection()
        self.session_stats = {
            'posts_collected': 0,
            'comments_collected': 0,
            'subreddits_searched': 0,
            'api_calls': 0,
            'start_time': datetime.now(),
            'errors': 0
        }
    
    def setup_reddit_connection(self) -> None:
        """Configura la conexión a Reddit con verificaciones mejoradas"""
        try:
            client_id = os.getenv('REDDIT_CLIENT_ID')
            client_secret = os.getenv('REDDIT_CLIENT_SECRET')
            user_agent = os.getenv('REDDIT_USER_AGENT', 'BoliviaElectionAnalyzer/2.0')
            
            if not client_id or not client_secret:
                raise ValueError(
                    "❌ Credenciales faltantes. Crea un archivo .env con:\n"
                    "REDDIT_CLIENT_ID=tu_client_id\n"
                    "REDDIT_CLIENT_SECRET=tu_client_secret\n"
                    "REDDIT_USER_AGENT=BoliviaElectionAnalyzer/2.0"
                )
            
            self.reddit = praw.Reddit(
                client_id=client_id,
                client_secret=client_secret,
                user_agent=user_agent,
                timeout=30
            )
            
            # Verificar conexión
            logging.info(f"✅ Conectado a Reddit como aplicación: {self.reddit.config.user_agent}")
            logging.info(f"🔍 Modo de solo lectura: {self.reddit.read_only}")
            
        except Exception as e:
            logging.error(f"❌ Error conectando a Reddit: {e}")
            raise
    
    def get_all_search_terms(self) -> List[str]:
        """Genera lista completa de términos de búsqueda optimizados"""
        all_terms = []
        
        # Agregar todos los términos de candidatos
        for candidate, data in self.candidates.items():
            for category, terms in data.items():
                all_terms.extend(terms)
        
        # Agregar términos electorales
        all_terms.extend(self.election_terms)
        
        # Agregar combinaciones específicas
        combinations = [
            'tuto quiroga presidente', 'rodrigo paz presidente',
            'quiroga vs paz', 'tuto vs rodrigo paz',
            'bolivia segunda vuelta', 'elecciones bolivia 2024',
            'candidatos bolivia segunda vuelta'
        ]
        all_terms.extend(combinations)
        
        # Remover duplicados y limpiar
        unique_terms = list(set([term.lower().strip() for term in all_terms if term]))
        
        logging.info(f"📝 Total de términos de búsqueda generados: {len(unique_terms)}")
        return unique_terms
    
    def clean_text(self, text: str) -> str:
        """Limpieza avanzada de texto"""
        if not text:
            return ""
        
        # Remover URLs
        text = re.sub(r'http\S+|www\S+|https\S+', '', text, flags=re.MULTILINE)
        # Remover menciones de usuario pero mantener estructura
        text = re.sub(r'/u/\w+', '[usuario]', text)
        text = re.sub(r'u/\w+', '[usuario]', text)
        # Remover subreddit mentions pero mantener contexto
        text = re.sub(r'/r/\w+', '[subreddit]', text)
        text = re.sub(r'r/\w+', '[subreddit]', text)
        # Limpiar caracteres especiales pero mantener puntuación importante
        text = re.sub(r'[^\w\s\.\,\!\?\-\:\;\(\)\[\]\"\'ñáéíóúü]', ' ', text, flags=re.IGNORECASE)
        # Normalizar espacios múltiples
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    def identify_candidate_mentions(self, text: str) -> Dict[str, List[str]]:
        """Identificación avanzada de menciones de candidatos"""
        text_lower = text.lower()
        mentions = {'tuto_quiroga': [], 'rodrigo_paz': []}
        
        for candidate, data in self.candidates.items():
            found_terms = []
            for category, terms in data.items():
                for term in terms:
                    if term.lower() in text_lower:
                        found_terms.append(f"{category}:{term}")
            mentions[candidate] = found_terms
        
        return mentions
    
    def calculate_relevance_score(self, post_data: Dict) -> float:
        """Calcula score de relevancia para el post"""
        score = 0.0
        
        # Score base por menciones
        tuto_mentions = len(post_data['candidate_mentions']['tuto_quiroga'])
        rodrigo_mentions = len(post_data['candidate_mentions']['rodrigo_paz'])
        
        score += tuto_mentions * 2
        score += rodrigo_mentions * 2
        
        # Bonus por mencionar ambos candidatos
        if tuto_mentions > 0 and rodrigo_mentions > 0:
            score += 5
        
        # Score por engagement
        score += min(post_data['score'] / 10, 5)  # Max 5 puntos por score
        score += min(post_data['num_comments'] / 5, 3)  # Max 3 puntos por comments
        
        # Score por recency
        days_old = (datetime.now(timezone.utc).timestamp() - post_data['created_utc']) / 86400
        if days_old < 7:
            score += 3
        elif days_old < 30:
            score += 1
        
        # Penalty por posts muy cortos
        if post_data['text_length'] < 50:
            score -= 1
        
        return round(score, 2)
    
    def extract_post_data(self, post, subreddit_context: str = "") -> Dict:
        """Extracción mejorada de datos del post"""
        try:
            self.session_stats['api_calls'] += 1
            
            created_date = datetime.fromtimestamp(
                post.created_utc, 
                tz=timezone.utc
            )
            
            # Texto completo mejorado
            title_text = self.clean_text(post.title or "")
            body_text = self.clean_text(post.selftext or "")
            full_text = f"{title_text} {body_text}".strip()
            
            # Análisis de menciones
            candidate_mentions = self.identify_candidate_mentions(full_text)
            
            # Datos básicos del post
            post_data = {
                'id': post.id,
                'title': post.title or "",
                'text': body_text,
                'full_text': full_text,
                'author': str(post.author) if post.author else '[deleted]',
                'score': getattr(post, 'score', 0),
                'upvote_ratio': getattr(post, 'upvote_ratio', 0.5),
                'num_comments': getattr(post, 'num_comments', 0),
                'created_utc': post.created_utc,
                'created_date': created_date.strftime('%Y-%m-%d %H:%M:%S'),
                'created_iso': created_date.isoformat(),
                'age_days': (datetime.now(timezone.utc) - created_date).days,
                'url': getattr(post, 'url', ''),
                'permalink': f"https://reddit.com{post.permalink}",
                'subreddit': post.subreddit.display_name,
                'subreddit_context': subreddit_context,
                'is_video': getattr(post, 'is_video', False),
                'is_self': getattr(post, 'is_self', False),
                'is_original_content': getattr(post, 'is_original_content', False),
                'over_18': getattr(post, 'over_18', False),
                'spoiler': getattr(post, 'spoiler', False),
                'stickied': getattr(post, 'stickied', False),
                
                # Análisis de candidatos
                'candidate_mentions': candidate_mentions,
                'tuto_mentions_count': len(candidate_mentions['tuto_quiroga']),
                'rodrigo_mentions_count': len(candidate_mentions['rodrigo_paz']),
                'mentions_both_candidates': len(candidate_mentions['tuto_quiroga']) > 0 and len(candidate_mentions['rodrigo_paz']) > 0,
                'candidate_focus': self.determine_candidate_focus(candidate_mentions),
                
                # Métricas de texto
                'text_length': len(full_text),
                'word_count': len(full_text.split()) if full_text else 0,
                'sentence_count': len(re.split(r'[.!?]+', full_text)) if full_text else 0,
                
                # Metadata de recolección
                'collection_timestamp': datetime.now().isoformat(),
                'collection_method': 'reddit_api'
            }
            
            # Calcular relevance score
            post_data['relevance_score'] = self.calculate_relevance_score(post_data)
            
            return post_data
            
        except Exception as e:
            logging.error(f"❌ Error extrayendo datos del post {getattr(post, 'id', 'unknown')}: {e}")
            self.session_stats['errors'] += 1
            return None
    
    def determine_candidate_focus(self, mentions: Dict) -> str:
        """Determina el enfoque principal del candidato en el post"""
        tuto_count = len(mentions['tuto_quiroga'])
        rodrigo_count = len(mentions['rodrigo_paz'])
        
        if tuto_count > rodrigo_count:
            return 'tuto_quiroga'
        elif rodrigo_count > tuto_count:
            return 'rodrigo_paz'
        elif tuto_count > 0 and rodrigo_count > 0:
            return 'both_candidates'
        else:
            return 'none'
    
    def search_subreddit_enhanced(self, subreddit_name: str, search_terms: List[str], 
                                config: Dict) -> List[Dict]:
        """Búsqueda mejorada en subreddit con múltiples estrategias"""
        posts_data = []
        seen_ids = set()
        
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            self.session_stats['subreddits_searched'] += 1
            
            logging.info(f"🔍 Buscando en r/{subreddit_name}")
            
            # Estrategia 1: Búsqueda por términos específicos
            for term in search_terms[:20]:  # Limitar para no ser muy agresivo
                try:
                    for time_filter in ['month', 'week']:
                        for sort_method in ['new', 'relevance']:
                            posts = subreddit.search(
                                term,
                                sort=sort_method,
                                time_filter=time_filter,
                                limit=config['max_posts_per_search']
                            )
                            
                            for post in posts:
                                if post.id not in seen_ids:
                                    post_data = self.extract_post_data(post, f"search:{term}")
                                    if (post_data and 
                                        post_data['text_length'] >= config['min_text_length'] and
                                        post_data['age_days'] <= config['max_age_days']):
                                        
                                        posts_data.append(post_data)
                                        seen_ids.add(post.id)
                                        self.session_stats['posts_collected'] += 1
                            
                            # Rate limiting
                            time.sleep(1)
                            
                except Exception as e:
                    logging.warning(f"⚠️ Error en búsqueda '{term}' en r/{subreddit_name}: {e}")
                    continue
            
            # Estrategia 2: Posts recientes del subreddit (hot, new, top)
            try:
                for method in ['hot', 'new', 'top']:
                    if method == 'hot':
                        posts = subreddit.hot(limit=50)
                    elif method == 'new':
                        posts = subreddit.new(limit=50)
                    else:  # top
                        posts = subreddit.top(time_filter='month', limit=30)
                    
                    for post in posts:
                        if post.id not in seen_ids:
                            # Verificar si el post es relevante antes de procesarlo
                            post_text = f"{post.title} {post.selftext}".lower()
                            is_relevant = any(
                                any(term.lower() in post_text for term in candidate_terms)
                                for candidate_terms in [
                                    self.candidates['tuto_quiroga']['nombres'] + 
                                    self.candidates['tuto_quiroga']['aliases'],
                                    self.candidates['rodrigo_paz']['nombres'] + 
                                    self.candidates['rodrigo_paz']['aliases']
                                ]
                            ) or any(election_term.lower() in post_text for election_term in self.election_terms[:10])
                            
                            if is_relevant:
                                post_data = self.extract_post_data(post, f"{method}_feed")
                                if (post_data and 
                                    post_data['text_length'] >= config['min_text_length'] and
                                    post_data['age_days'] <= config['max_age_days']):
                                    
                                    posts_data.append(post_data)
                                    seen_ids.add(post.id)
                                    self.session_stats['posts_collected'] += 1
                    
                    time.sleep(2)  # Rate limiting entre métodos
                    
            except Exception as e:
                logging.warning(f"⚠️ Error en feeds de r/{subreddit_name}: {e}")
            
            logging.info(f"  ✅ {len(posts_data)} posts relevantes de r/{subreddit_name}")
            
        except Exception as e:
            logging.error(f"❌ Error general en r/{subreddit_name}: {e}")
            self.session_stats['errors'] += 1
        
        return posts_data
    
    def collect_massive_data(self, custom_subreddits: List[str] = None) -> pd.DataFrame:
        """Recolección masiva de datos con configuración optimizada"""
        
        logging.info("🚀 INICIANDO RECOLECCIÓN MASIVA")
        logging.info("="*70)
        
        # Preparar subreddits objetivo
        if custom_subreddits:
            target_subs = custom_subreddits
        else:
            target_subs = []
            for category, subs in self.target_subreddits.items():
                target_subs.extend(subs)
        
        # Remover duplicados
        target_subs = list(set(target_subs))
        
        # Generar términos de búsqueda
        search_terms = self.get_all_search_terms()
        
        logging.info(f"🎯 Subreddits objetivo: {len(target_subs)}")
        logging.info(f"🔍 Términos de búsqueda: {len(search_terms)}")
        logging.info(f"⚙️ Configuración: {self.collection_config}")
        logging.info("="*70)
        
        all_posts = []
        
        # Recolectar de cada subreddit
        for i, subreddit_name in enumerate(target_subs, 1):
            try:
                logging.info(f"📍 [{i}/{len(target_subs)}] Procesando r/{subreddit_name}")
                
                posts = self.search_subreddit_enhanced(
                    subreddit_name, 
                    search_terms, 
                    self.collection_config
                )
                
                all_posts.extend(posts)
                
                # Estadísticas en tiempo real
                relevant_posts = len([p for p in posts if p['relevance_score'] > 2])
                logging.info(f"  📊 Total: {len(posts)} posts | Relevantes: {relevant_posts}")
                
                # Rate limiting entre subreddits
                time.sleep(3)
                
            except Exception as e:
                logging.error(f"❌ Error procesando r/{subreddit_name}: {e}")
                continue
        
        # Procesar y limpiar datos
        if all_posts:
            df = pd.DataFrame(all_posts)
            
            # Remover duplicados
            initial_count = len(df)
            df = df.drop_duplicates(subset=['id'])
            df = df.drop_duplicates(subset=['full_text'])  # Duplicados por contenido similar
            
            # Filtrar por relevancia
            df = df[df['relevance_score'] > 1.0]  # Solo posts con relevancia mínima
            
            # Ordenar por relevancia y fecha
            df = df.sort_values(['relevance_score', 'created_utc'], ascending=[False, False])
            
            # Estadísticas finales
            final_count = len(df)
            tuto_posts = len(df[df['candidate_focus'] == 'tuto_quiroga'])
            rodrigo_posts = len(df[df['candidate_focus'] == 'rodrigo_paz'])
            both_posts = len(df[df['candidate_focus'] == 'both_candidates'])
            
            logging.info("="*70)
            logging.info("🎉 RECOLECCIÓN COMPLETADA")
            logging.info("="*70)
            logging.info(f"📊 Posts iniciales: {initial_count}")
            logging.info(f"📊 Posts únicos y relevantes: {final_count}")
            logging.info(f"🎯 Enfocados en Tuto: {tuto_posts}")
            logging.info(f"🎯 Enfocados en Rodrigo: {rodrigo_posts}")
            logging.info(f"🎯 Mencionan ambos: {both_posts}")
            logging.info(f"🔄 API calls realizadas: {self.session_stats['api_calls']}")
            logging.info(f"⚠️ Errores encontrados: {self.session_stats['errors']}")
            logging.info(f"⏱️ Tiempo total: {datetime.now() - self.session_stats['start_time']}")
            
            return df
        else:
            logging.warning("⚠️ No se recolectaron datos")
            return pd.DataFrame()
    
    def save_enhanced_data(self, df: pd.DataFrame, base_filename: str = None) -> Dict[str, str]:
        """Guarda datos con análisis completo y múltiples formatos"""
        if base_filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_filename = f"bolivia_candidatos_enhanced_{timestamp}"
        
        # Crear directorio
        os.makedirs('data_enhanced', exist_ok=True)
        
        files_created = {}
        
        try:
            # 1. CSV completo
            csv_path = f"data_enhanced/{base_filename}_complete.csv"
            df.to_csv(csv_path, index=False, encoding='utf-8-sig')
            files_created['csv_complete'] = csv_path
            
            # 2. Excel con múltiples hojas
            excel_path = f"data_enhanced/{base_filename}_analysis.xlsx"
            with pd.ExcelWriter(excel_path, engine='xlsxwriter') as writer:
                # Hoja principal
                df.to_excel(writer, sheet_name='Todos_los_Posts', index=False)
                
                # Posts por candidato
                tuto_df = df[df['candidate_focus'] == 'tuto_quiroga'].head(100)
                rodrigo_df = df[df['candidate_focus'] == 'rodrigo_paz'].head(100)
                both_df = df[df['candidate_focus'] == 'both_candidates'].head(50)
                
                if not tuto_df.empty:
                    tuto_df.to_excel(writer, sheet_name='Tuto_Quiroga', index=False)
                if not rodrigo_df.empty:
                    rodrigo_df.to_excel(writer, sheet_name='Rodrigo_Paz', index=False)
                if not both_df.empty:
                    both_df.to_excel(writer, sheet_name='Ambos_Candidatos', index=False)
                
                # Top posts por relevancia
                top_posts = df.nlargest(50, 'relevance_score')[
                    ['created_date', 'subreddit', 'title', 'candidate_focus', 
                     'relevance_score', 'score', 'num_comments']
                ]
                top_posts.to_excel(writer, sheet_name='Top_Posts', index=False)
                
                # Estadísticas por subreddit
                subreddit_stats = df.groupby('subreddit').agg({
                    'id': 'count',
                    'relevance_score': 'mean',
                    'score': 'mean',
                    'num_comments': 'mean',
                    'tuto_mentions_count': 'sum',
                    'rodrigo_mentions_count': 'sum'
                }).round(2).sort_values('id', ascending=False)
                subreddit_stats.to_excel(writer, sheet_name='Stats_Subreddits')
                
            files_created['excel_analysis'] = excel_path
            
            # 3. JSON para análisis programático
            json_path = f"data_enhanced/{base_filename}_data.json"
            df_json = df.to_json(orient='records', date_format='iso', ensure_ascii=False)
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json.loads(df_json), f, ensure_ascii=False, indent=2)
            files_created['json_data'] = json_path
            
            # 4. Resumen ejecutivo
            summary_path = f"data_enhanced/{base_filename}_summary.txt"
            with open(summary_path, 'w', encoding='utf-8') as f:
                f.write("RESUMEN EJECUTIVO - ANÁLISIS CANDIDATOS BOLIVIA\n")
                f.write("=" * 50 + "\n\n")
                f.write(f"Fecha de análisis: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Total de posts analizados: {len(df)}\n\n")
                
                f.write("DISTRIBUCIÓN POR CANDIDATO:\n")
                candidate_dist = df['candidate_focus'].value_counts()
                for candidate, count in candidate_dist.items():
                    f.write(f"- {candidate}: {count} posts ({count/len(df)*100:.1f}%)\n")
                
                f.write(f"\nTOP 10 SUBREDDITS:\n")
                top_subs = df['subreddit'].value_counts().head(10)
                for sub, count in top_subs.items():
                    f.write(f"- r/{sub}: {count} posts\n")
                
                f.write(f"\nRANGO DE FECHAS:\n")
                f.write(f"- Más antiguo: {df['created_date'].min()}\n")
                f.write(f"- Más reciente: {df['created_date'].max()}\n")
                
                f.write(f"\nMÉTRICAS DE ENGAGEMENT:\n")
                f.write(f"- Promedio score: {df['score'].mean():.1f}\n")
                f.write(f"- Promedio comentarios: {df['num_comments'].mean():.1f}\n")
                f.write(f"- Promedio relevancia: {df['relevance_score'].mean():.2f}\n")
                
            files_created['summary'] = summary_path
            
            # Log de archivos creados
            logging.info("💾 ARCHIVOS GENERADOS:")
            for file_type, path in files_created.items():
                logging.info(f"  📁 {file_type}: {path}")
            
            return files_created
            
        except Exception as e:
            logging.error(f"❌ Error guardando datos: {e}")
            return {}

def create_sample_env_file():
    """Crea archivo .env de ejemplo si no existe"""
    env_path = '.env'
    if not os.path.exists(env_path):
        with open(env_path, 'w') as f:
            f.write("""# Configuración Reddit API
# Obtén estas credenciales en: https://www.reddit.com/prefs/apps
REDDIT_CLIENT_ID=tu_client_id_aqui
REDDIT_CLIENT_SECRET=tu_client_secret_aqui
REDDIT_USER_AGENT=BoliviaElectionAnalyzer/2.0

# Configuración opcional
MAX_POSTS_PER_SUBREDDIT=300
ENABLE_DEEP_SEARCH=true
""")
        print("📝 Archivo .env creado. ¡Completa tus credenciales de Reddit!")
        return False
    return True

def main():
    """
    Función principal mejorada para recolección masiva
    """
    print("="*80)
    print("🇧🇴 REDDIT SCRAPER ENHANCED - CANDIDATOS BOLIVIA 2024")
    print("="*80)
    print("🎯 Tuto Quiroga vs Rodrigo Paz - Segunda Vuelta")
    print("🔍 Recolección masiva y análisis avanzado")
    print("📊 Múltiples subreddits y términos de búsqueda expandidos")
    print("="*80)
    
    # Verificar archivo .env
    if not create_sample_env_file():
        print("❌ Configura el archivo .env con tus credenciales antes de continuar")
        return
    
    try:
        # Crear scraper
        scraper = RedditBoliviaEnhancedScraper()
        
        # Opción 1: Búsqueda completa (recomendada)
        print("\n🚀 INICIANDO RECOLECCIÓN COMPLETA")
        print("⏱️ Tiempo estimado: 15-30 minutos")
        print("📊 Objetivo: 500-2000 posts relevantes")
        
        df = scraper.collect_massive_data()
        
        if not df.empty:
            # Guardar datos
            files = scraper.save_enhanced_data(df)
            
            # Estadísticas finales
            print("\n" + "="*80)
            print("🎉 ¡RECOLECCIÓN MASIVA COMPLETADA EXITOSAMENTE!")
            print("="*80)
            
            # Resumen de datos
            print(f"📊 RESUMEN DE DATOS RECOLECTADOS:")
            print(f"  📈 Total posts únicos: {len(df):,}")
            print(f"  📅 Rango fechas: {df['created_date'].min()} → {df['created_date'].max()}")
            print(f"  🏆 Score promedio: {df['score'].mean():.1f}")
            print(f"  💬 Comentarios promedio: {df['num_comments'].mean():.1f}")
            print(f"  ⭐ Relevancia promedio: {df['relevance_score'].mean():.2f}")
            
            # Distribución por candidatos
            print(f"\n🎯 DISTRIBUCIÓN POR CANDIDATOS:")
            candidate_counts = df['candidate_focus'].value_counts()
            for candidate, count in candidate_counts.items():
                percentage = (count / len(df)) * 100
                candidate_name = {
                    'tuto_quiroga': 'Tuto Quiroga',
                    'rodrigo_paz': 'Rodrigo Paz', 
                    'both_candidates': 'Ambos candidatos',
                    'none': 'Sin enfoque claro'
                }.get(candidate, candidate)
                print(f"  🎯 {candidate_name}: {count:,} posts ({percentage:.1f}%)")
            
            # Top subreddits
            print(f"\n📍 TOP 10 SUBREDDITS MÁS ACTIVOS:")
            top_subreddits = df['subreddit'].value_counts().head(10)
            for i, (subreddit, count) in enumerate(top_subreddits.items(), 1):
                print(f"  {i:2d}. r/{subreddit}: {count:,} posts")
            
            # Posts más relevantes
            print(f"\n🔥 TOP 5 POSTS MÁS RELEVANTES:")
            top_posts = df.nlargest(5, 'relevance_score')
            for i, (_, post) in enumerate(top_posts.iterrows(), 1):
                print(f"  {i}. [{post['candidate_focus']}] r/{post['subreddit']}")
                print(f"     📝 {post['title'][:70]}...")
                print(f"     ⭐ Relevancia: {post['relevance_score']:.1f} | 👍 Score: {post['score']} | 💬 {post['num_comments']} comentarios")
            
            # Archivos generados
            print(f"\n📁 ARCHIVOS GENERADOS:")
            for file_type, path in files.items():
                file_descriptions = {
                    'csv_complete': 'CSV completo con todos los datos',
                    'excel_analysis': 'Excel con análisis por hojas',
                    'json_data': 'JSON para procesamiento programático',
                    'summary': 'Resumen ejecutivo en texto'
                }
                desc = file_descriptions.get(file_type, file_type)
                print(f"  📄 {desc}: {path}")
            
            # Estadísticas de sesión
            duration = datetime.now() - scraper.session_stats['start_time']
            print(f"\n⚙️ ESTADÍSTICAS DE SESIÓN:")
            print(f"  ⏱️ Duración total: {duration}")
            print(f"  🔄 API calls: {scraper.session_stats['api_calls']:,}")
            print(f"  🎯 Subreddits procesados: {scraper.session_stats['subreddits_searched']}")
            print(f"  ⚠️ Errores manejados: {scraper.session_stats['errors']}")
            print(f"  📊 Eficiencia: {len(df)/scraper.session_stats['api_calls']*100:.1f}% posts útiles por API call")
            
            # Recomendaciones
            print(f"\n💡 PRÓXIMOS PASOS RECOMENDADOS:")
            print("  1. 📊 Abrir el archivo Excel para análisis visual")
            print("  2. 🔍 Revisar posts con mayor relevancia")
            print("  3. 📈 Realizar análisis de sentimientos")
            print("  4. 📅 Monitorear tendencias temporales")
            print("  5. 🗺️ Analizar diferencias geográficas por subreddit")
            
        else:
            print("\n⚠️ NO SE RECOLECTARON DATOS SUFICIENTES")
            print("\n🔧 POSIBLES CAUSAS:")
            print("  1. ❌ Credenciales de Reddit incorrectas")
            print("  2. 🌐 Problemas de conectividad")
            print("  3. 🔒 Rate limiting muy agresivo")
            print("  4. 📊 No hay discusión reciente sobre los candidatos")
            
            print("\n💡 SOLUCIONES SUGERIDAS:")
            print("  1. 🔐 Verificar credenciales en .env")
            print("  2. ⏰ Intentar en diferente horario")
            print("  3. 🎯 Ampliar rango de fechas")
            print("  4. 📝 Revisar términos de búsqueda")
    
    except KeyboardInterrupt:
        print("\n\n⏹️ PROCESO INTERRUMPIDO POR USUARIO")
        print("💾 Datos parciales pueden haberse guardado")
        
    except Exception as e:
        logging.error(f"❌ Error crítico: {e}")
        print(f"\n❌ ERROR CRÍTICO: {e}")
        print("\n🔧 DEBUGGING:")
        print("  1. Verifica el archivo .env")
        print("  2. Confirma conexión a internet") 
        print("  3. Revisa el log: reddit_bolivia_enhanced.log")

# Función adicional para análisis rápido
def quick_analysis_mode():
    """Modo de análisis rápido para pruebas"""
    print("🚀 MODO ANÁLISIS RÁPIDO")
    print("⚡ Solo subreddits bolivianos principales")
    
    scraper = RedditBoliviaEnhancedScraper()
    
    # Solo subreddits bolivianos para análisis rápido
    bolivian_subs = ['Bolivia', 'BOLIVIA', 'bolivia', 'latinoamerica']
    
    df = scraper.collect_massive_data(custom_subreddits=bolivian_subs)
    
    if not df.empty:
        files = scraper.save_enhanced_data(df, "bolivia_quick_analysis")
        print(f"✅ Análisis rápido completado: {len(df)} posts")
        return df
    else:
        print("⚠️ No se encontraron datos en modo rápido")
        return None

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        quick_analysis_mode()
    else:
        main()