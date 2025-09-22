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
    
    def create_sentiment_distribution_chart(self):
        """Crea gráfico de distribución de sentimientos"""
        if self.sentiment_results is None or len(self.sentiment_results) == 0:
            print("⚠️ No hay datos para visualizar")
            return None
        
        sentiment_counts = self.sentiment_results['textblob_sentiment'].value_counts()
        colors = {'positivo': '#2E8B57', 'neutral': '#FFD700', 'negativo': '#DC143C'}
        
        fig = go.Figure(data=[
            go.Bar(
                x=sentiment_counts.index,
                y=sentiment_counts.values,
                marker_color=[colors.get(sent, '#808080') for sent in sentiment_counts.index],
                text=sentiment_counts.values,
                textposition='auto'
            )
        ])
        
        fig.update_layout(
            title="🗳️ Distribución de Sentimientos - Elecciones Bolivia 2025",
            xaxis_title="Sentimiento",
            yaxis_title="Cantidad de Posts",
            showlegend=False,
            template="plotly_white"
        )
        
        return fig
    
    def create_candidate_comparison_chart(self):
        """Crea gráfico de comparación entre candidatos"""
        stats, candidate_data = self.generate_candidate_stats()
        
        if stats['rodrigo_paz']['total_posts'] == 0 and stats['jorge_quiroga']['total_posts'] == 0:
            print("⚠️ No hay datos suficientes de candidatos para comparar")
            return None
        
        candidates = []
        sentiments = []
        positivos = []
        negativos = []
        neutrales = []
        
        for key, data in stats.items():
            if data['total_posts'] > 0:
                candidates.append(data['name'])
                sentiments.append(data['avg_sentiment'])
                positivos.append(data['positive_pct'])
                negativos.append(data['negative_pct'])
                neutrales.append(data['neutral_pct'])
        
        if not candidates:
            print("⚠️ No hay datos válidos de candidatos")
            return None
        
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Sentimiento Promedio', 'Distribución Positiva', 
                          'Distribución Negativa', 'Distribución Neutral'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # Sentimiento promedio
        fig.add_trace(
            go.Bar(x=candidates, y=sentiments, name='Sentimiento Promedio',
                   marker_color=['#4CAF50' if s > 0 else '#f44336' for s in sentiments]),
            row=1, col=1
        )
        
        # Positivos
        fig.add_trace(
            go.Bar(x=candidates, y=positivos, name='% Positivo', marker_color='#2E8B57'),
            row=1, col=2
        )
        
        # Negativos
        fig.add_trace(
            go.Bar(x=candidates, y=negativos, name='% Negativo', marker_color='#DC143C'),
            row=2, col=1
        )
        
        # Neutrales
        fig.add_trace(
            go.Bar(x=candidates, y=neutrales, name='% Neutral', marker_color='#FFD700'),
            row=2, col=2
        )
        
        fig.update_layout(
            title_text="🏆 Comparación de Candidatos - Sentimientos",
            showlegend=False,
            template="plotly_white",
            height=600
        )
        
        return fig
    
    def create_time_series_chart(self):
        """Crea gráfico de evolución temporal"""
        if self.sentiment_results is None or len(self.sentiment_results) == 0:
            print("⚠️ No hay datos para análisis temporal")
            return None
        
        # Agrupar por fecha
        daily_sentiment = self.sentiment_results.groupby(
            self.sentiment_results['date'].dt.date
        )['textblob_polarity'].agg(['mean', 'count']).reset_index()
        
        if len(daily_sentiment) < 2:
            print("⚠️ Datos insuficientes para análisis temporal")
            return None
        
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Evolución del Sentimiento', 'Volumen de Posts'),
            shared_xaxes=True
        )
        
        fig.add_trace(
            go.Scatter(
                x=daily_sentiment['date'],
                y=daily_sentiment['mean'],
                mode='lines+markers',
                name='Sentimiento Promedio',
                line=dict(color='#1f77b4', width=2)
            ),
            row=1, col=1
        )
        
        fig.add_trace(
            go.Bar(
                x=daily_sentiment['date'],
                y=daily_sentiment['count'],
                name='Número de Posts',
                marker_color='#ff7f0e'
            ),
            row=2, col=1
        )
        
        fig.update_layout(
            title_text="📈 Evolución Temporal del Sentimiento",
            template="plotly_white",
            height=500
        )
        
        return fig
    
    def create_wordcloud_visualization(self):
        """Crea visualización de palabras frecuentes"""
        if self.sentiment_results is None:
            print("⚠️ No hay datos para nube de palabras")
            return
        
        try:
            # Contar palabras
            all_text = ' '.join(self.sentiment_results['clean_text'].astype(str))
            words = re.findall(r'\b[a-záéíóúñü]+\b', all_text.lower())
            
            # Filtrar palabras comunes
            stop_words = {'que', 'de', 'la', 'el', 'en', 'y', 'a', 'un', 'es', 'se', 
                         'no', 'te', 'lo', 'le', 'da', 'su', 'por', 'son', 'con', 
                         'para', 'las', 'del', 'los', 'una', 'al', 'todo', 'esta',
                         'sus', 'le', 'como', 'mas', 'pero', 'sus', 'tiene', 'muy'}
            
            filtered_words = [w for w in words if len(w) > 3 and w not in stop_words]
            word_freq = Counter(filtered_words)
            
            if len(word_freq) == 0:
                print("⚠️ No se encontraron palabras válidas")
                return
            
            # Crear gráfico de barras horizontal
            top_words = dict(word_freq.most_common(20))
            
            fig = go.Figure(
                go.Bar(
                    x=list(top_words.values()),
                    y=list(top_words.keys()),
                    orientation='h',
                    marker_color='lightblue'
                )
            )
            
            fig.update_layout(
                title="🔤 Palabras Más Frecuentes",
                xaxis_title="Frecuencia",
                yaxis_title="Palabras",
                template="plotly_white",
                height=600
            )
            
            fig.show()
            
            # Guardar
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f'palabras_frecuentes_{timestamp}.html'
            fig.write_html(filename)
            print(f"💾 Nube de palabras guardada en: {filename}")
            
        except Exception as e:
            print(f"❌ Error creando nube de palabras: {e}")
    
    def create_simple_dashboard(self):
        """Crea dashboard simple sin problemas de compatibilidad"""
        if self.sentiment_results is None:
            print("⚠️ No hay datos para visualizaciones")
            return None
        
        # Crear figura simple con 4 subplots de tipo scatter/bar
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                'Distribución de Sentimientos (Barras)',
                'Sentimiento vs Score',
                'Posts por Subreddit',
                'Subjetividad vs Polaridad'
            )
        )
        
        # 1. Distribución de sentimientos como barras
        sentiment_counts = self.sentiment_results['textblob_sentiment'].value_counts()
        colors = {'positivo': '#2E8B57', 'neutral': '#FFD700', 'negativo': '#DC143C'}
        
        fig.add_trace(
            go.Bar(
                x=sentiment_counts.index,
                y=sentiment_counts.values,
                name="Sentimientos",
                marker_color=[colors.get(sent, '#808080') for sent in sentiment_counts.index],
                text=sentiment_counts.values,
                textposition='auto'
            ),
            row=1, col=1
        )
        
        # 2. Sentimiento vs Score
        fig.add_trace(
            go.Scatter(
                x=self.sentiment_results['textblob_polarity'],
                y=self.sentiment_results['score'],
                mode='markers',
                name='Sentiment vs Score',
                marker=dict(
                    size=6,
                    color=self.sentiment_results['textblob_polarity'],
                    colorscale='RdYlBu'
                )
            ),
            row=1, col=2
        )
        
        # 3. Posts por subreddit
        subreddit_counts = self.sentiment_results['subreddit'].value_counts().head(8)
        fig.add_trace(
            go.Bar(
                x=subreddit_counts.values,
                y=subreddit_counts.index,
                orientation='h',
                name='Posts por Subreddit',
                marker_color='lightblue'
            ),
            row=2, col=1
        )
        
        # 4. Subjetividad vs Polaridad
        fig.add_trace(
            go.Scatter(
                x=self.sentiment_results['textblob_subjectivity'],
                y=self.sentiment_results['textblob_polarity'],
                mode='markers',
                name='Subjectivity vs Polarity',
                marker=dict(size=4, opacity=0.6, color='orange')
            ),
            row=2, col=2
        )
        
        fig.update_layout(
            title_text="📊 Dashboard de Análisis de Sentimientos - Bolivia 2025",
            template="plotly_white",
            height=800,
            showlegend=False
        )
        
        return fig
    
    def create_comprehensive_visualizations(self):
        """Crea dashboard completo CORREGIDO"""
        if self.sentiment_results is None:
            print("⚠️ No hay datos para visualizaciones")
            return None
        
        # Crear subplots con tipos correctos
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                'Distribución de Sentimientos',
                'Sentimiento vs Score',
                'Posts por Subreddit',
                'Subjetividad vs Polaridad'
            ),
            specs=[
                [{"type": "domain"}, {"type": "scatter"}],  # Primera fila: pie chart y scatter
                [{"type": "bar"}, {"type": "scatter"}]     # Segunda fila: bar y scatter
            ]
        )
        
        # 1. Distribución de sentimientos (PIE CHART)
        sentiment_counts = self.sentiment_results['textblob_sentiment'].value_counts()
        colors = ['#2E8B57', '#FFD700', '#DC143C']  # Verde, amarillo, rojo
        
        fig.add_trace(
            go.Pie(
                labels=sentiment_counts.index,
                values=sentiment_counts.values,
                name="Sentimientos",
                marker=dict(colors=colors[:len(sentiment_counts)])
            ),
            row=1, col=1
        )
        
        # 2. Sentimiento vs Score
        fig.add_trace(
            go.Scatter(
                x=self.sentiment_results['textblob_polarity'],
                y=self.sentiment_results['score'],
                mode='markers',
                name='Sentiment vs Score',
                marker=dict(
                    size=6,
                    color=self.sentiment_results['textblob_polarity'],
                    colorscale='RdYlBu',
                    showscale=True
                )
            ),
            row=1, col=2
        )
        
        # 3. Posts por subreddit
        subreddit_counts = self.sentiment_results['subreddit'].value_counts().head(10)
        fig.add_trace(
            go.Bar(
                x=subreddit_counts.values,
                y=subreddit_counts.index,
                orientation='h',
                name='Posts por Subreddit',
                marker_color='lightblue'
            ),
            row=2, col=1
        )
        
        # 4. Subjetividad vs Polaridad
        fig.add_trace(
            go.Scatter(
                x=self.sentiment_results['textblob_subjectivity'],
                y=self.sentiment_results['textblob_polarity'],
                mode='markers',
                name='Subjectivity vs Polarity',
                marker=dict(size=4, opacity=0.6, color='orange')
            ),
            row=2, col=2
        )
        
        # Actualizar layout
        fig.update_layout(
            title_text="📊 Dashboard de Análisis de Sentimientos - Bolivia 2025",
            template="plotly_white",
            height=800,
            showlegend=False
        )
        
        # Actualizar ejes
        fig.update_xaxes(title_text="Polaridad", row=1, col=2)
        fig.update_yaxes(title_text="Score", row=1, col=2)
        
        fig.update_xaxes(title_text="Número de Posts", row=2, col=1)
        fig.update_yaxes(title_text="Subreddit", row=2, col=1)
        
        fig.update_xaxes(title_text="Subjetividad", row=2, col=2)
        fig.update_yaxes(title_text="Polaridad", row=2, col=2)
        
        return fig
    
    def create_individual_charts(self):
        """Crea gráficos individuales y los muestra por separado"""
        print("🎨 Creando gráficos individuales...")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 1. Gráfico de pie para distribución
        print("📊 1/4 - Distribución de sentimientos...")
        sentiment_counts = self.sentiment_results['textblob_sentiment'].value_counts()
        colors = ['#2E8B57', '#FFD700', '#DC143C']
        
        fig1 = go.Figure(data=[
            go.Pie(
                labels=sentiment_counts.index,
                values=sentiment_counts.values,
                marker=dict(colors=colors[:len(sentiment_counts)]),
                textinfo='label+percent+value'
            )
        ])
        fig1.update_layout(
            title="🗳️ Distribución de Sentimientos - Bolivia 2025",
            template="plotly_white"
        )
        fig1.show()
        fig1.write_html(f'pie_sentimientos_{timestamp}.html')
        
        # 2. Scatter plot sentimiento vs score
        print("📊 2/4 - Relación sentimiento-score...")
        fig2 = go.Figure()
        fig2.add_trace(
            go.Scatter(
                x=self.sentiment_results['textblob_polarity'],
                y=self.sentiment_results['score'],
                mode='markers',
                marker=dict(
                    size=8,
                    color=self.sentiment_results['textblob_polarity'],
                    colorscale='RdYlBu',
                    colorbar=dict(title="Polaridad"),
                    opacity=0.7
                ),
                text=self.sentiment_results['textblob_sentiment'],
                hovertemplate="<b>Polaridad:</b> %{x}<br><b>Score:</b> %{y}<br><b>Sentimiento:</b> %{text}<extra></extra>"
            )
        )
        fig2.update_layout(
            title="📈 Relación entre Sentimiento y Popularidad",
            xaxis_title="Polaridad del Sentimiento",
            yaxis_title="Score del Post",
            template="plotly_white"
        )
        fig2.show()
        fig2.write_html(f'scatter_sentiment_score_{timestamp}.html')
        
        # 3. Bar chart subreddits
        print("📊 3/4 - Posts por subreddit...")
        subreddit_counts = self.sentiment_results['subreddit'].value_counts().head(10)
        fig3 = go.Figure()
        fig3.add_trace(
            go.Bar(
                x=subreddit_counts.values,
                y=subreddit_counts.index,
                orientation='h',
                marker_color='lightblue',
                text=subreddit_counts.values,
                textposition='auto'
            )
        )
        fig3.update_layout(
            title="📱 Distribución por Subreddit",
            xaxis_title="Número de Posts",
            yaxis_title="Subreddit",
            template="plotly_white"
        )
        fig3.show()
        fig3.write_html(f'subreddits_{timestamp}.html')
        
        # 4. Heatmap o scatter de subjetividad vs polaridad
        print("📊 4/4 - Análisis de subjetividad...")
        fig4 = go.Figure()
        
        # Agrupar datos para mejor visualización
        grouped_data = self.sentiment_results.groupby(['textblob_sentiment']).agg({
            'textblob_polarity': 'mean',
            'textblob_subjectivity': 'mean',
            'post_id': 'count'
        }).reset_index()
        
        colors_map = {'positivo': '#2E8B57', 'neutral': '#FFD700', 'negativo': '#DC143C'}
        
        fig4.add_trace(
            go.Scatter(
                x=self.sentiment_results['textblob_subjectivity'],
                y=self.sentiment_results['textblob_polarity'],
                mode='markers',
                marker=dict(
                    size=6,
                    color=[colors_map.get(sent, '#808080') for sent in self.sentiment_results['textblob_sentiment']],
                    opacity=0.6
                ),
                text=self.sentiment_results['textblob_sentiment'],
                hovertemplate="<b>Subjetividad:</b> %{x}<br><b>Polaridad:</b> %{y}<br><b>Sentimiento:</b> %{text}<extra></extra>"
            )
        )
        
        fig4.update_layout(
            title="🎯 Análisis de Subjetividad vs Polaridad",
            xaxis_title="Subjetividad (0=Objetivo, 1=Subjetivo)",
            yaxis_title="Polaridad (-1=Negativo, 1=Positivo)",
            template="plotly_white"
        )
        fig4.show()
        fig4.write_html(f'subjetividad_polaridad_{timestamp}.html')
        
        print(f"✅ Todos los gráficos guardados con timestamp: {timestamp}")
        return timestamp
    
    def save_all_visualizations_fixed(self):
        """Versión corregida para guardar todas las visualizaciones"""
        print("🎨 Generando todas las visualizaciones...")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        try:
            # 1. Dashboard simple (sin pie charts problemáticos)
            print("📊 Creando dashboard principal...")
            fig_main = self.create_simple_dashboard()
            if fig_main:
                filename = f'dashboard_simple_{timestamp}.html'
                fig_main.write_html(filename)
                fig_main.show()
                print(f"✅ Dashboard guardado: {filename}")
            
            # 2. Gráficos individuales
            print("📊 Creando gráficos individuales...")
            self.create_individual_charts()
            
            # 3. Distribución de sentimientos
            print("📈 Creando gráfico de distribución...")
            fig_dist = self.create_sentiment_distribution_chart()
            if fig_dist:
                filename = f'distribucion_sentimientos_{timestamp}.html'
                fig_dist.write_html(filename)
                print(f"✅ Distribución guardada: {filename}")
            
            # 4. Comparación de candidatos
            print("🏆 Creando comparación de candidatos...")
            fig_comp = self.create_candidate_comparison_chart()
            if fig_comp:
                filename = f'comparacion_candidatos_{timestamp}.html'
                fig_comp.write_html(filename)
                print(f"✅ Comparación guardada: {filename}")
            
            # 5. Evolución temporal
            print("📅 Creando análisis temporal...")
            fig_time = self.create_time_series_chart()
            if fig_time:
                filename = f'evolucion_temporal_{timestamp}.html'
                fig_time.write_html(filename)
                print(f"✅ Evolución temporal guardada: {filename}")
            
            # 6. Palabras frecuentes
            print("🔤 Creando nube de palabras...")
            self.create_wordcloud_visualization()
            
            print(f"\n🎉 ¡Todas las visualizaciones generadas exitosamente!")
            print(f"📁 Archivos guardados con timestamp: {timestamp}")
            
        except Exception as e:
            print(f"❌ Error generando visualizaciones: {e}")
            import traceback
            traceback.print_exc()
    
    def save_all_visualizations(self):
        """Método original mantenido para compatibilidad"""
        return self.save_all_visualizations_fixed()
    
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
    """Función principal corregida con visualizaciones"""
    print("🚀 ANÁLISIS DE SENTIMIENTOS CON GRÁFICOS - Bolivia 2025")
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
        print("\n🔍 Procesando análisis de sentimientos...")
        analyzer = SafeBolivianElectionSentimentAnalyzer(data_file)
        analyzer.process_sentiment_analysis()
        
        print("\n📝 Generando reporte...")
        analyzer.generate_safe_report()
        
        print("\n🎨 ¿Deseas generar visualizaciones?")
        print("1. Sí, todas las visualizaciones")
        print("2. Solo gráficos principales")
        print("3. Solo comparación de candidatos") 
        print("4. Solo nube de palabras")
        print("5. No, solo el reporte")
        
        choice = input("\nElige una opción (1-5): ").strip()
        
        if choice == "1":
            analyzer.save_all_visualizations_fixed()
        elif choice == "2":
            fig = analyzer.create_comprehensive_visualizations()
            if fig:
                fig.show()
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                fig.write_html(f'analisis_sentimientos_{timestamp}.html')
                print(f"📊 Gráficos guardados en: analisis_sentimientos_{timestamp}.html")
        elif choice == "3":
            fig = analyzer.create_candidate_comparison_chart()
            if fig:
                fig.show()
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                fig.write_html(f'comparacion_{timestamp}.html')
                print(f"🏆 Comparación guardada en: comparacion_{timestamp}.html")
        elif choice == "4":
            analyzer.create_wordcloud_visualization()
        elif choice == "5":
            print("📝 Solo reporte generado")
        else:
            print("❓ Opción no válida, generando visualizaciones principales...")
            fig = analyzer.create_comprehensive_visualizations()
            if fig:
                fig.show()
        
        print("\n🎉 ¡Análisis completado exitosamente!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()