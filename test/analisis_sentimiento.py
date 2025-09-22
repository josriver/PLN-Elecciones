def identify_candidate_mentions(self, text: str) -> List[str]:
        """
        Identifica qué candidatos se mencionan en el texto
        """
        if not text:
            return []
            
        text_lower = text.lower()
        mentioned_candidates = []
        
        # Buscar menciones de Rodrigo Paz
        paz_keywords = ['rodrigo paz', 'paz pereira', 'rodrigo paz pereira', 'pdc', 'democrata cristiano']
        for keyword in paz_keywords:
            if keyword in text_lower:
                if 'rodrigo_paz' not in mentioned_candidates:
                    mentioned_candidates.append('rodrigo_paz')
                break
        
        # Buscar menciones de Jorge Quiroga
        quiroga_keywords = ['tuto quiroga', 'jorge quiroga', 'tuto', 'quiroga', 'libertad y democracia']
        for keyword in quirogaimport pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from textblob import TextBlob
import re
from collections import Counter
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

# Configurar estilo
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")

class BolivianElectionSentimentAnalyzer:
    """
    Analizador de sentimientos especializado para las elecciones de Bolivia 2025
    Enfocado en Rodrigo Paz Pereira vs Jorge "Tuto" Quiroga
    """
    
    def __init__(self, data_file: str = None):
        """
        Inicializa el analizador con datos de Reddit
        """
        self.df = None
        self.sentiment_results = None
        
        # Diccionarios de palabras específicas del contexto boliviano
        self.positive_words_spanish = {
            'excelente', 'bueno', 'mejor', 'genial', 'perfecto', 'increible',
            'esperanza', 'cambio', 'progreso', 'futuro', 'desarrollo',
            'honesto', 'transparente', 'capaz', 'preparado', 'experiencia',
            'lider', 'confianza', 'apoyo', 'voto', 'favor'
        }
        
        self.negative_words_spanish = {
            'malo', 'terrible', 'peor', 'horrible', 'pesimo',
            'corrupcion', 'mentira', 'fracaso', 'problema', 'crisis',
            'desastre', 'incompetente', 'ladron', 'corrupto', 'inutil',
            'rechazo', 'contra', 'nunca', 'jamas', 'odio'
        }
        
        # Cargar datos si se proporciona archivo
        if data_file:
            self.load_data(data_file)
    
    def load_data(self, file_path: str):
        """
        Carga datos del CSV generado por el scraper
        """
        try:
            self.df = pd.read_csv(file_path, encoding='utf-8-sig')
            print(f"✅ Datos cargados: {len(self.df)} posts")
            print(f"📅 Rango: {self.df['created_date'].min()} a {self.df['created_date'].max()}")
            
            # Preparar datos
            self.df['created_date'] = pd.to_datetime(self.df['created_date'])
            self.df = self.df.dropna(subset=['full_text'])
            self.df = self.df[self.df['text_length'] > 20]  # Filtrar textos muy cortos
            
            print(f"📊 Datos procesados: {len(self.df)} posts válidos")
            
        except Exception as e:
            print(f"❌ Error cargando datos: {e}")
            raise
    
    def clean_text_for_sentiment(self, text: str) -> str:
        """
        Limpia texto específicamente para análisis de sentimientos
        """
        if pd.isna(text) or not text:
            return ""
        
        # Convertir a minúsculas
        text = text.lower()
        
        # Remover URLs y menciones
        text = re.sub(r'http\S+|www\S+|https\S+', '', text, flags=re.MULTILINE)
        text = re.sub(r'@\w+|#\w+', '', text)
        
        # Manejar negaciones en español
        text = re.sub(r'\bno es bueno\b', 'malo', text)
        text = re.sub(r'\bno me gusta\b', 'disgusto', text)
        text = re.sub(r'\bno creo\b', 'dudo', text)
        
        # Normalizar espacios
        text = ' '.join(text.split())
        
        return text
    
    def analyze_sentiment_textblob(self, text: str) -> dict:
        """
        Análisis de sentimiento usando TextBlob (funciona decentemente con español)
        """
        try:
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity  # -1 (negativo) a 1 (positivo)
            subjectivity = blob.sentiment.subjectivity  # 0 (objetivo) a 1 (subjetivo)
            
            # Clasificar sentimiento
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
    
    def analyze_sentiment_lexicon(self, text: str) -> dict:
        """
        Análisis usando diccionario de palabras en español
        """
        words = text.lower().split()
        positive_count = sum(1 for word in words if word in self.positive_words_spanish)
        negative_count = sum(1 for word in words if word in self.negative_words_spanish)
        
        total_sentiment_words = positive_count + negative_count
        
        if total_sentiment_words == 0:
            return {'lexicon_score': 0, 'lexicon_sentiment': 'neutral'}
        
        score = (positive_count - negative_count) / total_sentiment_words
        
        if score > 0.2:
            sentiment = 'positivo'
        elif score < -0.2:
            sentiment = 'negativo'
        else:
            sentiment = 'neutral'
        
        return {'lexicon_score': score, 'lexicon_sentiment': sentiment}
    
    def process_sentiment_analysis(self):
        """
        Procesa análisis de sentimientos para todos los posts
        """
        print("🔍 Iniciando análisis de sentimientos...")
        
        sentiment_data = []
        
        for idx, row in self.df.iterrows():
            if idx % 50 == 0:
                print(f"  Procesando post {idx + 1}/{len(self.df)}")
            
            text = self.clean_text_for_sentiment(row['full_text'])
            
            # Análisis con TextBlob
            textblob_result = self.analyze_sentiment_textblob(text)
            
            # Análisis con lexicon personalizado
            lexicon_result = self.analyze_sentiment_lexicon(text)
            
            # Determinar candidatos mencionados
            candidates_mentioned = row['candidates_mentioned'].split(',') if pd.notna(row['candidates_mentioned']) else []
            
            # Crear entrada de datos
            entry = {
                'post_id': row['id'],
                'date': row['created_date'],
                'subreddit': row['subreddit'],
                'score': row['score'],
                'num_comments': row['num_comments'],
                'text_length': row['text_length'],
                'candidates_mentioned': candidates_mentioned,
                'num_candidates': len(candidates_mentioned),
                'textblob_polarity': textblob_result['polarity'],
                'textblob_subjectivity': textblob_result['subjectivity'],
                'textblob_sentiment': textblob_result['sentiment'],
                'lexicon_score': lexicon_result['lexicon_score'],
                'lexicon_sentiment': lexicon_result['lexicon_sentiment'],
                'clean_text': text
            }
            
            sentiment_data.append(entry)
        
        self.sentiment_results = pd.DataFrame(sentiment_data)
        print(f"✅ Análisis completado: {len(self.sentiment_results)} posts analizados")
        
        return self.sentiment_results
    
    def generate_candidate_specific_analysis(self):
        """
        Genera análisis específico por candidato
        """
        if self.sentiment_results is None:
            print("❌ Ejecuta primero process_sentiment_analysis()")
            return None
        
        # Separar posts por candidato
        paz_posts = self.sentiment_results[
            self.sentiment_results['candidates_mentioned'].apply(
                lambda x: 'rodrigo_paz' in x if isinstance(x, list) else False
            )
        ]
        
        quiroga_posts = self.sentiment_results[
            self.sentiment_results['candidates_mentioned'].apply(
                lambda x: 'jorge_quiroga' in x if isinstance(x, list) else False
            )
        ]
        
        both_posts = self.sentiment_results[
            self.sentiment_results['candidates_mentioned'].apply(
                lambda x: len(x) >= 2 if isinstance(x, list) else False
            )
        ]
        
        # Calcular estadísticas
        def get_sentiment_stats(df, candidate_name):
            if len(df) == 0:
                return None
            
            return {
                'candidato': candidate_name,
                'total_posts': len(df),
                'sentimiento_promedio_textblob': df['textblob_polarity'].mean(),
                'sentimiento_promedio_lexicon': df['lexicon_score'].mean(),
                'porcentaje_positivo': (df['textblob_sentiment'] == 'positivo').sum() / len(df) * 100,
                'porcentaje_negativo': (df['textblob_sentiment'] == 'negativo').sum() / len(df) * 100,
                'porcentaje_neutral': (df['textblob_sentiment'] == 'neutral').sum() / len(df) * 100,
                'score_promedio_reddit': df['score'].mean(),
                'comentarios_promedio': df['num_comments'].mean(),
                'subjetividad_promedio': df['textblob_subjectivity'].mean()
            }
        
        stats = {
            'rodrigo_paz': get_sentiment_stats(paz_posts, 'Rodrigo Paz Pereira'),
            'jorge_quiroga': get_sentiment_stats(quiroga_posts, 'Jorge "Tuto" Quiroga'),
            'ambos_candidatos': get_sentiment_stats(both_posts, 'Ambos Candidatos')
        }
        
        return stats, {'paz': paz_posts, 'quiroga': quiroga_posts, 'both': both_posts}
    
    def create_sentiment_visualization(self):
        """
        Crea visualizaciones interactivas del análisis de sentimientos
        """
        if self.sentiment_results is None:
            print("❌ Ejecuta primero process_sentiment_analysis()")
            return None
        
        # Obtener análisis por candidato
        stats, candidate_data = self.generate_candidate_specific_analysis()
        
        # Crear figura con subplots
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=[
                'Distribución de Sentimientos por Candidato',
                'Evolución Temporal del Sentimiento',
                'Correlación Score Reddit vs Sentimiento',
                'Análisis de Subjetividad vs Polaridad'
            ],
            specs=[[{"type": "bar"}, {"type": "scatter"}],
                   [{"type": "scatter"}, {"type": "scatter"}]]
        )
        
        # 1. Distribución de sentimientos
        candidates = ['Rodrigo Paz', 'Jorge Quiroga']
        sentiment_counts = {
            'Positivo': [
                (candidate_data['paz']['textblob_sentiment'] == 'positivo').sum(),
                (candidate_data['quiroga']['textblob_sentiment'] == 'positivo').sum()
            ],
            'Neutral': [
                (candidate_data['paz']['textblob_sentiment'] == 'neutral').sum(),
                (candidate_data['quiroga']['textblob_sentiment'] == 'neutral').sum()
            ],
            'Negativo': [
                (candidate_data['paz']['textblob_sentiment'] == 'negativo').sum(),
                (candidate_data['quiroga']['textblob_sentiment'] == 'negativo').sum()
            ]
        }
        
        colors = ['#2E8B57', '#FFD700', '#DC143C']  # Verde, Amarillo, Rojo
        
        for i, (sentiment, values) in enumerate(sentiment_counts.items()):
            fig.add_trace(
                go.Bar(name=sentiment, x=candidates, y=values, 
                      marker_color=colors[i], showlegend=True),
                row=1, col=1
            )
        
        # 2. Evolución temporal
        daily_sentiment = self.sentiment_results.groupby(
            self.sentiment_results['date'].dt.date
        )['textblob_polarity'].mean().reset_index()
        
        fig.add_trace(
            go.Scatter(x=daily_sentiment['date'], 
                      y=daily_sentiment['textblob_polarity'],
                      mode='lines+markers',
                      name='Sentimiento Promedio',
                      line=dict(color='#1f77b4', width=3),
                      showlegend=False),
            row=1, col=2
        )
        
        # 3. Correlación Reddit score vs sentimiento
        fig.add_trace(
            go.Scatter(x=self.sentiment_results['score'],
                      y=self.sentiment_results['textblob_polarity'],
                      mode='markers',
                      name='Posts',
                      marker=dict(
                          size=8,
                          color=self.sentiment_results['textblob_polarity'],
                          colorscale='RdYlGn',
                          showscale=False
                      ),
                      showlegend=False),
            row=2, col=1
        )
        
        # 4. Subjetividad vs Polaridad
        colors_by_candidate = []
        for candidates in self.sentiment_results['candidates_mentioned']:
            if isinstance(candidates, list):
                if 'rodrigo_paz' in candidates and 'jorge_quiroga' in candidates:
                    colors_by_candidate.append('purple')
                elif 'rodrigo_paz' in candidates:
                    colors_by_candidate.append('blue')
                elif 'jorge_quiroga' in candidates:
                    colors_by_candidate.append('red')
                else:
                    colors_by_candidate.append('gray')
            else:
                colors_by_candidate.append('gray')
        
        fig.add_trace(
            go.Scatter(x=self.sentiment_results['textblob_subjectivity'],
                      y=self.sentiment_results['textblob_polarity'],
                      mode='markers',
                      name='Por Candidato',
                      marker=dict(size=8, color=colors_by_candidate),
                      showlegend=False),
            row=2, col=2
        )
        
        # Actualizar layout
        fig.update_layout(
            title={
                'text': '📊 Análisis de Sentimientos - Elecciones Bolivia 2025<br><sub>Segunda Vuelta: Rodrigo Paz Pereira vs Jorge "Tuto" Quiroga</sub>',
                'x': 0.5,
                'font': {'size': 20}
            },
            height=800,
            showlegend=True,
            template='plotly_white'
        )
        
        # Etiquetas de ejes
        fig.update_xaxes(title_text="Candidatos", row=1, col=1)
        fig.update_yaxes(title_text="Número de Posts", row=1, col=1)
        
        fig.update_xaxes(title_text="Fecha", row=1, col=2)
        fig.update_yaxes(title_text="Sentimiento Promedio", row=1, col=2)
        
        fig.update_xaxes(title_text="Score Reddit", row=2, col=1)
        fig.update_yaxes(title_text="Polaridad del Sentimiento", row=2, col=1)
        
        fig.update_xaxes(title_text="Subjetividad", row=2, col=2)
        fig.update_yaxes(title_text="Polaridad", row=2, col=2)
        
        return fig
    
    def generate_report(self, save_to_file: bool = True):
        """
        Genera reporte completo del análisis
        """
        if self.sentiment_results is None:
            print("❌ Ejecuta primero process_sentiment_analysis()")
            return None
        
        stats, candidate_data = self.generate_candidate_specific_analysis()
        
        report = f"""
🗳️ REPORTE DE ANÁLISIS DE SENTIMIENTOS
Elecciones Bolivia 2025 - Segunda Vuelta
Fecha de análisis: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
================================================

📊 RESUMEN GENERAL:
- Total de posts analizados: {len(self.sentiment_results)}
- Posts sobre Rodrigo Paz: {len(candidate_data['paz'])}
- Posts sobre Jorge Quiroga: {len(candidate_data['quiroga'])}
- Posts mencionando ambos: {len(candidate_data['both'])}

🎯 ANÁLISIS POR CANDIDATO:
"""
        
        for key, data in stats.items():
            if data:
                report += f"""
{data['candidato'].upper()}:
  • Total posts: {data['total_posts']}
  • Sentimiento promedio: {data['sentimiento_promedio_textblob']:.3f}
  • % Positivo: {data['porcentaje_positivo']:.1f}%
  • % Negativo: {data['porcentaje_negativo']:.1f}%
  • % Neutral: {data['porcentaje_neutral']:.1f}%
  • Score Reddit promedio: {data['score_promedio_reddit']:.1f}
  • Subjetividad promedio: {data['subjetividad_promedio']:.3f}
"""
        
        # Análisis de tendencias
        recent_data = self.sentiment_results[
            self.sentiment_results['date'] >= datetime.now() - timedelta(days=7)
        ]
        
        if len(recent_data) > 0:
            report += f"""
📈 TENDENCIA ÚLTIMOS 7 DÍAS:
- Posts recientes: {len(recent_data)}
- Sentimiento promedio: {recent_data['textblob_polarity'].mean():.3f}
- Tendencia: {'📈 Positiva' if recent_data['textblob_polarity'].mean() > 0 else '📉 Negativa'}
"""
        
        # Palabras más mencionadas
        all_text = ' '.join(self.sentiment_results['clean_text'].astype(str))
        words = re.findall(r'\b[a-záéíóúñü]+\b', all_text.lower())
        word_freq = Counter([w for w in words if len(w) > 3])
        
        report += f"""
🔤 PALABRAS MÁS FRECUENTES:
{', '.join([f"{word}({count})" for word, count in word_freq.most_common(10)])}

💡 INSIGHTS PRINCIPALES:
1. El sentimiento general hacia los candidatos es {'positivo' if stats['rodrigo_paz']['sentimiento_promedio_textblob'] > 0 else 'negativo'} para Rodrigo Paz
2. Jorge Quiroga tiene un sentimiento {'positivo' if stats['jorge_quiroga']['sentimiento_promedio_textblob'] > 0 else 'negativo'} promedio
3. Los posts con mayor engagement tienen {'mayor' if self.sentiment_results['score'].corr(self.sentiment_results['textblob_polarity']) > 0 else 'menor'} sentimiento positivo
"""
        
        if save_to_file:
            with open(f'reporte_sentimientos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt', 'w', encoding='utf-8') as f:
                f.write(report)
        
        print(report)
        return report

def main():
    """
    Función principal para ejecutar análisis completo
    """
    print("🚀 Iniciando Análisis de Sentimientos - Elecciones Bolivia 2025")
    print("="*60)
    
    # Solicitar archivo de datos
    data_file = input("📁 Ingresa la ruta del archivo CSV (o presiona Enter para usar el más reciente): ").strip()
    
    if not data_file:
        import glob
        csv_files = glob.glob("data/reddit_candidatos_bolivia_*.csv")
        if csv_files:
            data_file = max(csv_files)  # Archivo más reciente
            print(f"📂 Usando archivo: {data_file}")
        else:
            print("❌ No se encontraron archivos CSV. Ejecuta primero el scraper.")
            return
    
    try:
        # Inicializar analizador
        analyzer = BolivianElectionSentimentAnalyzer(data_file)
        
        # Procesar análisis
        analyzer.process_sentiment_analysis()
        
        # Generar visualizaciones
        print("\n📊 Generando visualizaciones...")
        fig = analyzer.create_sentiment_visualization()
        fig.show()
        
        # Generar reporte
        print("\n📝 Generando reporte...")
        analyzer.generate_report()
        
        print("\n🎉 ¡Análisis completado exitosamente!")
        print("💾 Visualización mostrada en navegador")
        print("📄 Reporte guardado en archivo de texto")
        
    except Exception as e:
        print(f"❌ Error durante el análisis: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()