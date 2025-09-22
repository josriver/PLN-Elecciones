import pandas as pd
import numpy as np
from textblob import TextBlob
import re
from collections import Counter
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

class SafeBolivianElectionSentimentAnalyzer:
    """
    Analizador de sentimientos CORREGIDO para las elecciones de Bolivia 2025
    Con manejo robusto de errores y datos faltantes
    """
    
    def __init__(self, data_file: str = None):
        self.df = None
        self.sentiment_results = None
        
        # Diccionarios de palabras específicas del contexto boliviano
        self.positive_words_spanish = {
            'excelente', 'bueno', 'mejor', 'genial', 'perfecto', 'increible',
            'esperanza', 'cambio', 'progreso', 'futuro', 'desarrollo',
            'honesto', 'transparente', 'capaz', 'preparado', 'experiencia',
            'lider', 'confianza', 'apoyo', 'voto', 'favor', 'positivo'
        }
        
        self.negative_words_spanish = {
            'malo', 'terrible', 'peor', 'horrible', 'pesimo',
            'corrupcion', 'mentira', 'fracaso', 'problema', 'crisis',
            'desastre', 'incompetente', 'ladron', 'corrupto', 'inutil',
            'rechazo', 'contra', 'nunca', 'jamas', 'odio', 'negativo'
        }
        
        if data_file:
            self.load_data(data_file)
    
    def load_data(self, file_path: str):
        """Carga datos del CSV con manejo de errores"""
        try:
            self.df = pd.read_csv(file_path, encoding='utf-8-sig')
            print(f"✅ Datos cargados: {len(self.df)} posts")
            
            # Limpiar datos
            self.df['created_date'] = pd.to_datetime(self.df['created_date'], errors='coerce')
            self.df = self.df.dropna(subset=['full_text'])
            self.df = self.df[self.df['full_text'].str.len() > 20]
            
            print(f"📊 Datos válidos: {len(self.df)} posts")
            
        except Exception as e:
            print(f"❌ Error cargando datos: {e}")
            raise
    
    def clean_text_for_sentiment(self, text: str) -> str:
        """Limpia texto para análisis"""
        if pd.isna(text) or not text:
            return ""
        
        text = text.lower()
        text = re.sub(r'http\S+|www\S+|https\S+', '', text)
        text = re.sub(r'@\w+|#\w+', '', text)
        text = ' '.join(text.split())
        
        return text
    
    def analyze_sentiment_textblob(self, text: str) -> dict:
        """Análisis con TextBlob"""
        try:
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity
            subjectivity = blob.sentiment.subjectivity
            
            if polarity > 0.1:
                sentiment = 'positivo'
            elif polarity < -0.1:
                sentiment = 'negativo'
            else:
                sentiment = 'neutral'
            
            return {
                'polarity': polarity,
                'subjectivity': subjectivity,
                'sentiment': sentiment
            }
        except:
            return {'polarity': 0, 'subjectivity': 0, 'sentiment': 'neutral'}
    
    def process_sentiment_analysis(self):
        """Procesa análisis de sentimientos"""
        print("🔍 Iniciando análisis de sentimientos...")
        
        sentiment_data = []
        total_posts = len(self.df)
        
        for idx, row in self.df.iterrows():
            if idx % 20 == 0:
                progress = (idx + 1) / total_posts * 100
                print(f"  Procesando: {progress:.1f}% ({idx + 1}/{total_posts})")
            
            text = self.clean_text_for_sentiment(str(row['full_text']))
            textblob_result = self.analyze_sentiment_textblob(text)
            
            # Manejo seguro de candidates_mentioned
            candidates_str = str(row.get('candidates_mentioned', ''))
            if candidates_str and candidates_str != 'nan':
                candidates_list = [c.strip() for c in candidates_str.split(',') if c.strip()]
            else:
                candidates_list = []
            
            entry = {
                'post_id': row.get('id', f'post_{idx}'),
                'date': row['created_date'],
                'subreddit': row.get('subreddit', 'unknown'),
                'score': int(row.get('score', 0)),
                'num_comments': int(row.get('num_comments', 0)),
                'text_length': len(text),
                'candidates_mentioned': candidates_list,
                'num_candidates': len(candidates_list),
                'textblob_polarity': textblob_result['polarity'],
                'textblob_subjectivity': textblob_result['subjectivity'],
                'textblob_sentiment': textblob_result['sentiment'],
                'clean_text': text[:500]  # Limitar longitud
            }
            
            sentiment_data.append(entry)
        
        self.sentiment_results = pd.DataFrame(sentiment_data)
        print(f"✅ Análisis completado: {len(self.sentiment_results)} posts")
        
        return self.sentiment_results
    
    def safe_get_candidate_posts(self, candidate_key):
        """Obtiene posts de un candidato de forma segura"""
        if self.sentiment_results is None:
            return pd.DataFrame()
        
        candidate_posts = []
        for idx, row in self.sentiment_results.iterrows():
            candidates = row['candidates_mentioned']
            if isinstance(candidates, list) and any(candidate_key in str(c) for c in candidates):
                candidate_posts.append(row)
        
        return pd.DataFrame(candidate_posts) if candidate_posts else pd.DataFrame()
    
    def generate_candidate_stats(self):
        """Genera estadísticas por candidato de forma segura"""
        paz_posts = self.safe_get_candidate_posts('rodrigo_paz')
        quiroga_posts = self.safe_get_candidate_posts('jorge_quiroga')
        
        def safe_stats(df, name):
            if len(df) == 0:
                return {
                    'name': name,
                    'total_posts': 0,
                    'avg_sentiment': 0,
                    'positive_pct': 0,
                    'negative_pct': 0,
                    'neutral_pct': 0,
                    'avg_score': 0,
                    'avg_comments': 0,
                    'avg_subjectivity': 0
                }
            
            return {
                'name': name,
                'total_posts': len(df),
                'avg_sentiment': df['textblob_polarity'].mean(),
                'positive_pct': (df['textblob_sentiment'] == 'positivo').sum() / len(df) * 100,
                'negative_pct': (df['textblob_sentiment'] == 'negativo').sum() / len(df) * 100,
                'neutral_pct': (df['textblob_sentiment'] == 'neutral').sum() / len(df) * 100,
                'avg_score': df['score'].mean(),
                'avg_comments': df['num_comments'].mean(),
                'avg_subjectivity': df['textblob_subjectivity'].mean()
            }
        
        stats = {
            'rodrigo_paz': safe_stats(paz_posts, 'Rodrigo Paz Pereira'),
            'jorge_quiroga': safe_stats(quiroga_posts, 'Jorge "Tuto" Quiroga')
        }
        
        return stats, {'paz': paz_posts, 'quiroga': quiroga_posts}
    
    def generate_safe_report(self, save_to_file: bool = True):
        """Genera reporte con manejo seguro de errores"""
        if self.sentiment_results is None:
            print("❌ No hay datos para generar reporte")
            return None
        
        stats, candidate_data = self.generate_candidate_stats()
        
        # Datos generales
        total_posts = len(self.sentiment_results)
        paz_posts_count = len(candidate_data['paz'])
        quiroga_posts_count = len(candidate_data['quiroga'])
        
        # Sentimiento general
        avg_sentiment = self.sentiment_results['textblob_polarity'].mean()
        positive_posts = (self.sentiment_results['textblob_sentiment'] == 'positivo').sum()
        negative_posts = (self.sentiment_results['textblob_sentiment'] == 'negativo').sum()
        neutral_posts = (self.sentiment_results['textblob_sentiment'] == 'neutral').sum()
        
        report = f"""
🗳️ REPORTE DE ANÁLISIS DE SENTIMIENTOS
Elecciones Bolivia 2025 - Segunda Vuelta
Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
========================================================

📊 RESUMEN GENERAL:
• Total de posts analizados: {total_posts}
• Posts sobre Rodrigo Paz: {paz_posts_count}
• Posts sobre Jorge Quiroga: {quiroga_posts_count}
• Sentimiento promedio general: {avg_sentiment:.3f}

📈 DISTRIBUCIÓN DE SENTIMIENTOS:
• Positivos: {positive_posts} ({positive_posts/total_posts*100:.1f}%)
• Negativos: {negative_posts} ({negative_posts/total_posts*100:.1f}%)
• Neutrales: {neutral_posts} ({neutral_posts/total_posts*100:.1f}%)

🎯 ANÁLISIS POR CANDIDATO:

RODRIGO PAZ PEREIRA:
• Posts encontrados: {stats['rodrigo_paz']['total_posts']}
"""
        
        if stats['rodrigo_paz']['total_posts'] > 0:
            report += f"""• Sentimiento promedio: {stats['rodrigo_paz']['avg_sentiment']:.3f}
• % Positivo: {stats['rodrigo_paz']['positive_pct']:.1f}%
• % Negativo: {stats['rodrigo_paz']['negative_pct']:.1f}%
• % Neutral: {stats['rodrigo_paz']['neutral_pct']:.1f}%
• Score promedio: {stats['rodrigo_paz']['avg_score']:.1f}
"""
        else:
            report += "• ⚠️ Datos insuficientes para análisis detallado\n"
        
        report += f"""
JORGE "TUTO" QUIROGA:
• Posts encontrados: {stats['jorge_quiroga']['total_posts']}
"""
        
        if stats['jorge_quiroga']['total_posts'] > 0:
            report += f"""• Sentimiento promedio: {stats['jorge_quiroga']['avg_sentiment']:.3f}
• % Positivo: {stats['jorge_quiroga']['positive_pct']:.1f}%
• % Negativo: {stats['jorge_quiroga']['negative_pct']:.1f}%
• % Neutral: {stats['jorge_quiroga']['neutral_pct']:.1f}%
• Score promedio: {stats['jorge_quiroga']['avg_score']:.1f}
"""
        else:
            report += "• ⚠️ Datos insuficientes para análisis detallado\n"
        
        # Análisis temporal
        recent_data = self.sentiment_results[
            self.sentiment_results['date'] >= datetime.now() - timedelta(days=7)
        ]
        
        if len(recent_data) > 0:
            report += f"""
📅 ÚLTIMOS 7 DÍAS:
• Posts recientes: {len(recent_data)}
• Sentimiento promedio: {recent_data['textblob_polarity'].mean():.3f}
• Tendencia: {'📈 Positiva' if recent_data['textblob_polarity'].mean() > 0 else '📉 Negativa'}
"""
        
        # Palabras frecuentes
        try:
            all_text = ' '.join(self.sentiment_results['clean_text'].astype(str))
            words = re.findall(r'\b[a-záéíóúñü]+\b', all_text.lower())
            word_freq = Counter([w for w in words if len(w) > 3])
            
            if word_freq:
                top_words = ', '.join([f"{word}({count})" for word, count in word_freq.most_common(8)])
                report += f"""
🔤 PALABRAS MÁS FRECUENTES:
{top_words}
"""
        except:
            report += "\n🔤 No se pudieron analizar palabras frecuentes\n"
        
        # Insights
        report += f"""
💡 INSIGHTS CLAVE:
"""
        
        if stats['rodrigo_paz']['total_posts'] > 0 and stats['jorge_quiroga']['total_posts'] > 0:
            if stats['rodrigo_paz']['avg_sentiment'] > stats['jorge_quiroga']['avg_sentiment']:
                report += f"1. Rodrigo Paz tiene mejor sentimiento promedio ({stats['rodrigo_paz']['avg_sentiment']:.3f} vs {stats['jorge_quiroga']['avg_sentiment']:.3f})\n"
            else:
                report += f"1. Jorge Quiroga tiene mejor sentimiento promedio ({stats['jorge_quiroga']['avg_sentiment']:.3f} vs {stats['rodrigo_paz']['avg_sentiment']:.3f})\n"
        elif stats['rodrigo_paz']['total_posts'] > 0:
            sentiment_desc = 'positivo' if stats['rodrigo_paz']['avg_sentiment'] > 0 else 'negativo'
            report += f"1. Solo se encontraron datos suficientes para Rodrigo Paz (sentimiento {sentiment_desc})\n"
        elif stats['jorge_quiroga']['total_posts'] > 0:
            sentiment_desc = 'positivo' if stats['jorge_quiroga']['avg_sentiment'] > 0 else 'negativo'
            report += f"1. Solo se encontraron datos suficientes para Jorge Quiroga (sentimiento {sentiment_desc})\n"
        else:
            report += "1. Datos insuficientes para comparación entre candidatos\n"
        
        report += f"2. Sentimiento general de la conversación: {'positivo' if avg_sentiment > 0 else 'negativo'}\n"
        report += f"3. Nivel de participación: {total_posts} posts analizados\n"
        
        # Recomendaciones
        report += f"""
🎯 RECOMENDACIONES:
"""
        if total_posts < 50:
            report += "• Recolectar más datos para análisis más robusto\n"
        if paz_posts_count == 0 or quiroga_posts_count == 0:
            report += "• Expandir términos de búsqueda para capturar menciones de ambos candidatos\n"
        if len(recent_data) == 0:
            report += "• Actualizar datos con información más reciente\n"
        
        report += f"""
📊 ESTADÍSTICAS TÉCNICAS:
• Rango de fechas: {self.sentiment_results['date'].min()} a {self.sentiment_results['date'].max()}
• Subjetividad promedio: {self.sentiment_results['textblob_subjectivity'].mean():.3f}
• Desviación estándar sentimiento: {self.sentiment_results['textblob_polarity'].std():.3f}
"""
        
        # Guardar archivo
        if save_to_file:
            try:
                filename = f'reporte_sentimientos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt'
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(report)
                print(f"📄 Reporte guardado: {filename}")
            except Exception as e:
                print(f"⚠️ Error guardando archivo: {e}")
        
        print(report)
        return report

def main():
    """Función principal corregida"""
    print("🚀 ANÁLISIS DE SENTIMIENTOS CORREGIDO - Bolivia 2025")
    print("="*60)
    
    # Buscar archivo de datos
    data_file = input("📁 Archivo CSV (Enter para buscar automático): ").strip()
    
    if not data_file:
        import glob
        csv_files = glob.glob("data/reddit_candidatos_bolivia_*.csv")
        if not csv_files:
            csv_files = glob.glob("reddit_candidatos_bolivia_*.csv")
        
        if csv_files:
            data_file = max(csv_files)
            print(f"📂 Usando: {data_file}")
        else:
            print("❌ No se encontraron archivos CSV")
            return
    
    try:
        # Análisis
        analyzer = SafeBolivianElectionSentimentAnalyzer(data_file)
        analyzer.process_sentiment_analysis()
        analyzer.generate_safe_report()
        
        print("\n🎉 ¡Análisis completado exitosamente!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()