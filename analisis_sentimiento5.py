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
import kaleido  # Para guardar en PNG
import os
warnings.filterwarnings('ignore')

class AdvancedBolivianElectionSentimentAnalyzer:
    """
    Analizador de sentimientos CORREGIDO para las elecciones de Bolivia 2025
    Con cuadros comparativos avanzados y guardado en PNG de alta calidad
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
        
        # Configuraciones de alta calidad para PNG
        self.png_config = {
            'width': 1200,
            'height': 800,
            'scale': 2,  # Para alta resolución
        }
        
        self.comparison_config = {
            'width': 1400,
            'height': 500,
            'scale': 2
        }
        
        self.dashboard_config = {
            'width': 1600,
            'height': 800,
            'scale': 2
        }
        
        if data_file:
            self.load_data(data_file)
    
    def load_data(self, file_path: str):
        """Carga datos del CSV con manejo de errores"""
        try:
            self.df = pd.read_csv(file_path, encoding='utf-8-sig')
            print(f"✅ Datos cargados: {len(self.df)} posts")
            
            # DEBUGGING: Verificar contenido de candidates_mentioned
            print("🔍 DEBUGGING - Analizando columna candidates_mentioned:")
            sample_candidates = self.df['candidates_mentioned'].dropna().head(10)
            for idx, candidates in sample_candidates.items():
                print(f"  Post {idx}: '{candidates}'")
            
            # Verificar valores únicos en candidates_mentioned
            unique_candidates = self.df['candidates_mentioned'].dropna().unique()
            print(f"📋 Valores únicos en candidates_mentioned:")
            for uc in unique_candidates[:20]:  # Mostrar primeros 20
                print(f"  - '{uc}'")
            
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
            
            # CORREGIDO: Manejo seguro de candidates_mentioned
            candidates_str = str(row.get('candidates_mentioned', ''))
            if candidates_str and candidates_str != 'nan' and candidates_str.strip():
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
                'candidates_raw': candidates_str,  # NUEVO: Para debugging
                'num_candidates': len(candidates_list),
                'textblob_polarity': textblob_result['polarity'],
                'textblob_subjectivity': textblob_result['subjectivity'],
                'textblob_sentiment': textblob_result['sentiment'],
                'clean_text': text[:500]  # Limitar longitud
            }
            
            sentiment_data.append(entry)
        
        self.sentiment_results = pd.DataFrame(sentiment_data)
        print(f"✅ Análisis completado: {len(self.sentiment_results)} posts")
        
        # DEBUGGING: Verificar qué candidatos se encontraron
        print("🔍 DEBUGGING - Análisis de candidatos en sentiment_results:")
        
        # Contar menciones por tipo de candidato
        tuto_count = 0
        rodrigo_count = 0
        
        for idx, row in self.sentiment_results.iterrows():
            candidates = row['candidates_mentioned']
            if isinstance(candidates, list):
                for candidate in candidates:
                    if 'tuto_quiroga' in str(candidate):
                        tuto_count += 1
                    elif 'rodrigo_paz' in str(candidate):
                        rodrigo_count += 1
        
        print(f"  📊 Posts con 'tuto_quiroga': {tuto_count}")
        print(f"  📊 Posts con 'rodrigo_paz': {rodrigo_count}")
        
        # Mostrar ejemplos de posts con cada candidato
        tuto_examples = self.sentiment_results[
            self.sentiment_results['candidates_mentioned'].apply(
                lambda x: isinstance(x, list) and any('tuto_quiroga' in str(c) for c in x)
            )
        ]
        
        rodrigo_examples = self.sentiment_results[
            self.sentiment_results['candidates_mentioned'].apply(
                lambda x: isinstance(x, list) and any('rodrigo_paz' in str(c) for c in x)
            )
        ]
        
        print(f"  🎯 Ejemplos Tuto Quiroga ({len(tuto_examples)} posts):")
        for idx, row in tuto_examples.head(3).iterrows():
            print(f"    - Candidatos: {row['candidates_mentioned']}")
            print(f"      Raw: {row['candidates_raw']}")
            print(f"      Texto: {row['clean_text'][:100]}...")
        
        print(f"  🎯 Ejemplos Rodrigo Paz ({len(rodrigo_examples)} posts):")
        for idx, row in rodrigo_examples.head(3).iterrows():
            print(f"    - Candidatos: {row['candidates_mentioned']}")
            print(f"      Raw: {row['candidates_raw']}")
            print(f"      Texto: {row['clean_text'][:100]}...")
        
        return self.sentiment_results
    
    def safe_get_candidate_posts(self, candidate_key):
        """CORREGIDO: Obtiene posts de un candidato de forma segura"""
        if self.sentiment_results is None:
            return pd.DataFrame()
        
        print(f"🔍 Buscando posts para candidato: '{candidate_key}'")
        
        candidate_posts = []
        for idx, row in self.sentiment_results.iterrows():
            candidates = row['candidates_mentioned']
            if isinstance(candidates, list):
                # CORREGIDO: Búsqueda más flexible
                for candidate in candidates:
                    if candidate_key in str(candidate):
                        candidate_posts.append(row)
                        break  # Evitar duplicados del mismo post
        
        result_df = pd.DataFrame(candidate_posts) if candidate_posts else pd.DataFrame()
        print(f"  ✅ Encontrados {len(result_df)} posts para '{candidate_key}'")
        
        return result_df
    
    def generate_candidate_stats(self):
        """CORREGIDO: Genera estadísticas por candidato de forma segura"""
        # CORREGIDO: Usar las claves correctas que coinciden con el scraper
        paz_posts = self.safe_get_candidate_posts('rodrigo_paz')
        quiroga_posts = self.safe_get_candidate_posts('tuto_quiroga')  # CORREGIDO: usar 'tuto_quiroga'
        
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
            'tuto_quiroga': safe_stats(quiroga_posts, 'Jorge "Tuto" Quiroga')  # CORREGIDO: clave consistente
        }
        
        return stats, {'paz': paz_posts, 'quiroga': quiroga_posts}
    
    def create_candidate_individual_profile(self, candidate_data, candidate_name, color_scheme):
        """Crea perfil individual de candidato con 4 gráficos"""
        if len(candidate_data) == 0:
            print(f"⚠️ No hay datos suficientes para {candidate_name}")
            return None
        
        # Crear subplot 2x2
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                f'Distribución de Sentimientos - {candidate_name}',
                f'Evolución Temporal - {candidate_name}',
                f'Popularidad vs Sentimiento - {candidate_name}',
                f'Métricas Generales - {candidate_name}'
            ),
            specs=[
                [{"type": "domain"}, {"type": "scatter"}],
                [{"type": "scatter"}, {"type": "bar"}]
            ]
        )
        
        # 1. Distribución de sentimientos (Pie Chart)
        sentiment_counts = candidate_data['textblob_sentiment'].value_counts()
        colors = ['#2E8B57', '#FFD700', '#DC143C']
        
        fig.add_trace(
            go.Pie(
                labels=sentiment_counts.index,
                values=sentiment_counts.values,
                marker=dict(colors=colors[:len(sentiment_counts)]),
                textinfo='label+percent+value',
                textfont=dict(size=12)
            ),
            row=1, col=1
        )
        
        # 2. Evolución temporal
        if len(candidate_data) > 1:
            daily_data = candidate_data.groupby(candidate_data['date'].dt.date).agg({
                'textblob_polarity': 'mean',
                'post_id': 'count'
            }).reset_index()
            
            fig.add_trace(
                go.Scatter(
                    x=daily_data['date'],
                    y=daily_data['textblob_polarity'],
                    mode='lines+markers',
                    line=dict(color=color_scheme, width=3),
                    marker=dict(size=8),
                    name='Sentimiento Temporal'
                ),
                row=1, col=2
            )
        
        # 3. Popularidad vs Sentimiento
        fig.add_trace(
            go.Scatter(
                x=candidate_data['textblob_polarity'],
                y=candidate_data['score'],
                mode='markers',
                marker=dict(
                    size=10,
                    color=candidate_data['textblob_polarity'],
                    colorscale='RdYlBu',
                    opacity=0.7
                ),
                name='Score vs Sentimiento'
            ),
            row=2, col=1
        )
        
        # 4. Métricas generales (barras)
        metrics = ['Posts', 'Score Promedio', 'Comentarios Promedio', 'Subjetividad Promedio']
        values = [
            len(candidate_data),
            candidate_data['score'].mean(),
            candidate_data['num_comments'].mean(),
            candidate_data['textblob_subjectivity'].mean() * 100  # Escalar para visualización
        ]
        
        fig.add_trace(
            go.Bar(
                x=metrics,
                y=values,
                marker_color=color_scheme,
                text=[f'{v:.1f}' for v in values],
                textposition='auto'
            ),
            row=2, col=2
        )
        
        # Actualizar layout
        fig.update_layout(
            title=f"📊 Perfil Completo: {candidate_name}",
            template="plotly_white",
            height=800,
            showlegend=False,
            font=dict(size=12)
        )
        
        # Actualizar ejes
        fig.update_xaxes(title_text="Polaridad", row=1, col=2)
        fig.update_yaxes(title_text="Sentimiento", row=1, col=2)
        fig.update_xaxes(title_text="Polaridad", row=2, col=1)
        fig.update_yaxes(title_text="Score", row=2, col=1)
        
        return fig
    
    def create_side_by_side_comparison(self):
        """Crea comparación lado a lado de ambos candidatos"""
        stats, candidate_data = self.generate_candidate_stats()
        
        # CORREGIDO: Usar claves correctas
        if stats['rodrigo_paz']['total_posts'] == 0 and stats['tuto_quiroga']['total_posts'] == 0:
            print("⚠️ No hay datos suficientes para comparación")
            return None
        
        # Crear subplot 2x3
        fig = make_subplots(
            rows=2, cols=3,
            subplot_titles=(
                'Sentimiento Promedio', 'Posts Totales', '% Sentimientos Positivos',
                '% Sentimientos Negativos', 'Score Promedio', 'Subjetividad'
            )
        )
        
        candidates = ['Rodrigo Paz', 'Jorge Quiroga']
        colors = ['#1f77b4', '#ff7f0e']
        
        # CORREGIDO: Usar claves correctas en stats
        avg_sentiments = [stats['rodrigo_paz']['avg_sentiment'], stats['tuto_quiroga']['avg_sentiment']]
        total_posts = [stats['rodrigo_paz']['total_posts'], stats['tuto_quiroga']['total_posts']]
        positive_pcts = [stats['rodrigo_paz']['positive_pct'], stats['tuto_quiroga']['positive_pct']]
        negative_pcts = [stats['rodrigo_paz']['negative_pct'], stats['tuto_quiroga']['negative_pct']]
        avg_scores = [stats['rodrigo_paz']['avg_score'], stats['tuto_quiroga']['avg_score']]
        subjectivities = [stats['rodrigo_paz']['avg_subjectivity'], stats['tuto_quiroga']['avg_subjectivity']]
        
        # 1. Sentimiento promedio
        fig.add_trace(
            go.Bar(x=candidates, y=avg_sentiments, marker_color=colors,
                   text=[f'{s:.3f}' for s in avg_sentiments], textposition='auto'),
            row=1, col=1
        )
        
        # 2. Posts totales
        fig.add_trace(
            go.Bar(x=candidates, y=total_posts, marker_color=colors,
                   text=total_posts, textposition='auto'),
            row=1, col=2
        )
        
        # 3. % Positivos
        fig.add_trace(
            go.Bar(x=candidates, y=positive_pcts, marker_color=['#2E8B57', '#2E8B57'],
                   text=[f'{p:.1f}%' for p in positive_pcts], textposition='auto'),
            row=1, col=3
        )
        
        # 4. % Negativos
        fig.add_trace(
            go.Bar(x=candidates, y=negative_pcts, marker_color=['#DC143C', '#DC143C'],
                   text=[f'{n:.1f}%' for n in negative_pcts], textposition='auto'),
            row=2, col=1
        )
        
        # 5. Score promedio
        fig.add_trace(
            go.Bar(x=candidates, y=avg_scores, marker_color=colors,
                   text=[f'{s:.1f}' for s in avg_scores], textposition='auto'),
            row=2, col=2
        )
        
        # 6. Subjetividad
        fig.add_trace(
            go.Bar(x=candidates, y=subjectivities, marker_color=colors,
                   text=[f'{s:.3f}' for s in subjectivities], textposition='auto'),
            row=2, col=3
        )
        
        fig.update_layout(
            title="⚖️ Comparación Directa: Rodrigo Paz vs Jorge Quiroga",
            template="plotly_white",
            height=600,
            showlegend=False,
            font=dict(size=12)
        )
        
        return fig
    
    def create_comprehensive_comparison_dashboard(self):
        """Crea dashboard completo de comparación"""
        stats, candidate_data = self.generate_candidate_stats()
        
        # Crear figura con múltiples subplots
        fig = make_subplots(
            rows=3, cols=4,
            subplot_titles=(
                'Distribución Paz', 'Distribución Quiroga', 'Comparación Sentimiento', 'Comparación Posts',
                'Evolución Paz', 'Evolución Quiroga', 'Score vs Sentiment Paz', 'Score vs Sentiment Quiroga',
                'Métricas Paz', 'Métricas Quiroga', 'Análisis Temporal', 'Resumen General'
            ),
            specs=[
                [{"type": "domain"}, {"type": "domain"}, {"type": "bar"}, {"type": "bar"}],
                [{"type": "scatter"}, {"type": "scatter"}, {"type": "scatter"}, {"type": "scatter"}],
                [{"type": "bar"}, {"type": "bar"}, {"type": "scatter"}, {"type": "bar"}]
            ]
        )
        
        # Distribuciones de sentimiento
        paz_data = candidate_data['paz']
        quiroga_data = candidate_data['quiroga']
        
        if len(paz_data) > 0:
            paz_sentiment = paz_data['textblob_sentiment'].value_counts()
            fig.add_trace(
                go.Pie(labels=paz_sentiment.index, values=paz_sentiment.values,
                       marker=dict(colors=['#2E8B57', '#FFD700', '#DC143C']),
                       name="Paz"), row=1, col=1
            )
        
        if len(quiroga_data) > 0:
            quiroga_sentiment = quiroga_data['textblob_sentiment'].value_counts()
            fig.add_trace(
                go.Pie(labels=quiroga_sentiment.index, values=quiroga_sentiment.values,
                       marker=dict(colors=['#2E8B57', '#FFD700', '#DC143C']),
                       name="Quiroga"), row=1, col=2
            )
        
        # Comparaciones directas
        candidates = ['Rodrigo Paz', 'Jorge Quiroga']
        # CORREGIDO: Usar claves correctas
        sentiments = [stats['rodrigo_paz']['avg_sentiment'], stats['tuto_quiroga']['avg_sentiment']]
        posts_count = [stats['rodrigo_paz']['total_posts'], stats['tuto_quiroga']['total_posts']]
        
        fig.add_trace(
            go.Bar(x=candidates, y=sentiments, marker_color=['#1f77b4', '#ff7f0e'],
                   name="Sentimiento"), row=1, col=3
        )
        
        fig.add_trace(
            go.Bar(x=candidates, y=posts_count, marker_color=['#1f77b4', '#ff7f0e'],
                   name="Posts"), row=1, col=4
        )
        
        fig.update_layout(
            title="📊 Dashboard Completo - Análisis Comparativo Bolivia 2025",
            template="plotly_white",
            height=1200,
            showlegend=False
        )
        
        return fig
    
    def save_png_visualizations(self, option):
        """Guarda visualizaciones en PNG de alta calidad según la opción"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        saved_files = []
        
        # Crear directorio para las imágenes
        img_dir = f"analisis_sentimientos_{timestamp}"
        os.makedirs(img_dir, exist_ok=True)
        
        try:
            stats, candidate_data = self.generate_candidate_stats()
            
            if option == "5":  # Cuadros comparativos completos
                print("🖼️ Opción 5: Generando cuadros comparativos completos...")
                
                # Perfil individual Rodrigo Paz
                if len(candidate_data['paz']) > 0:
                    fig_paz = self.create_candidate_individual_profile(
                        candidate_data['paz'], 'Rodrigo Paz Pereira', '#1f77b4'
                    )
                    if fig_paz:
                        filename = f"{img_dir}/perfil_rodrigo_paz_{timestamp}.png"
                        fig_paz.write_image(filename, **self.png_config)
                        saved_files.append(filename)
                        print(f"✅ Perfil Rodrigo Paz: {filename}")
                
                # Perfil individual Jorge Quiroga
                if len(candidate_data['quiroga']) > 0:
                    fig_quiroga = self.create_candidate_individual_profile(
                        candidate_data['quiroga'], 'Jorge "Tuto" Quiroga', '#ff7f0e'
                    )
                    if fig_quiroga:
                        filename = f"{img_dir}/perfil_jorge_quiroga_{timestamp}.png"
                        fig_quiroga.write_image(filename, **self.png_config)
                        saved_files.append(filename)
                        print(f"✅ Perfil Jorge Quiroga: {filename}")
                
                # Comparación lado a lado
                fig_comparison = self.create_side_by_side_comparison()
                if fig_comparison:
                    filename = f"{img_dir}/comparacion_lado_a_lado_{timestamp}.png"
                    fig_comparison.write_image(filename, **self.comparison_config)
                    saved_files.append(filename)
                    print(f"✅ Comparación lado a lado: {filename}")
                
                # Dashboard general
                fig_dashboard = self.create_comprehensive_comparison_dashboard()
                if fig_dashboard:
                    filename = f"{img_dir}/dashboard_completo_{timestamp}.png"
                    fig_dashboard.write_image(filename, **self.dashboard_config)
                    saved_files.append(filename)
                    print(f"✅ Dashboard completo: {filename}")
            
            elif option == "6":  # Perfiles individuales
                print("🖼️ Opción 6: Generando perfiles individuales...")
                
                if len(candidate_data['paz']) > 0:
                    fig_paz = self.create_candidate_individual_profile(
                        candidate_data['paz'], 'Rodrigo Paz Pereira', '#1f77b4'
                    )
                    if fig_paz:
                        filename = f"{img_dir}/dashboard_rodrigo_paz_{timestamp}.png"
                        fig_paz.write_image(filename, **self.png_config)
                        saved_files.append(filename)
                        print(f"✅ Dashboard Rodrigo Paz: {filename}")
                
                if len(candidate_data['quiroga']) > 0:
                    fig_quiroga = self.create_candidate_individual_profile(
                        candidate_data['quiroga'], 'Jorge "Tuto" Quiroga', '#ff7f0e'
                    )
                    if fig_quiroga:
                        filename = f"{img_dir}/dashboard_jorge_quiroga_{timestamp}.png"
                        fig_quiroga.write_image(filename, **self.png_config)
                        saved_files.append(filename)
                        print(f"✅ Dashboard Jorge Quiroga: {filename}")
            
            elif option == "7":  # Comparación lado a lado
                print("🖼️ Opción 7: Generando comparación lado a lado...")
                
                fig_comparison = self.create_side_by_side_comparison()
                if fig_comparison:
                    filename = f"{img_dir}/comparacion_directa_{timestamp}.png"
                    fig_comparison.write_image(filename, **self.comparison_config)
                    saved_files.append(filename)
                    print(f"✅ Comparación directa: {filename}")
            
            elif option == "8":  # Análisis completo
                print("🖼️ Opción 8: Generando análisis completo...")
                
                # Todas las visualizaciones
                if len(candidate_data['paz']) > 0:
                    fig_paz = self.create_candidate_individual_profile(
                        candidate_data['paz'], 'Rodrigo Paz Pereira', '#1f77b4'
                    )
                    if fig_paz:
                        filename = f"{img_dir}/perfil_completo_rodrigo_paz_{timestamp}.png"
                        fig_paz.write_image(filename, **self.png_config)
                        saved_files.append(filename)
                
                if len(candidate_data['quiroga']) > 0:
                    fig_quiroga = self.create_candidate_individual_profile(
                        candidate_data['quiroga'], 'Jorge "Tuto" Quiroga', '#ff7f0e'
                    )
                    if fig_quiroga:
                        filename = f"{img_dir}/perfil_completo_jorge_quiroga_{timestamp}.png"
                        fig_quiroga.write_image(filename, **self.png_config)
                        saved_files.append(filename)
                
                fig_comparison = self.create_side_by_side_comparison()
                if fig_comparison:
                    filename = f"{img_dir}/comparacion_completa_{timestamp}.png"
                    fig_comparison.write_image(filename, **self.comparison_config)
                    saved_files.append(filename)
                
                fig_dashboard = self.create_comprehensive_comparison_dashboard()
                if fig_dashboard:
                    filename = f"{img_dir}/dashboard_master_{timestamp}.png"
                    fig_dashboard.write_image(filename, **self.dashboard_config)
                    saved_files.append(filename)
                
                # También crear visualizaciones generales
                self.create_general_visualizations_png(img_dir, timestamp, saved_files)
                
                print(f"✅ Análisis completo generado: {len(saved_files)} archivos")
        
        except Exception as e:
            print(f"❌ Error generando visualizaciones PNG: {e}")
            import traceback
            traceback.print_exc()
        
        return saved_files, img_dir
    
    def create_general_visualizations_png(self, img_dir, timestamp, saved_files):
        """Crea visualizaciones generales adicionales"""
        try:
            # Distribución general de sentimientos
            sentiment_counts = self.sentiment_results['textblob_sentiment'].value_counts()
            fig_general = go.Figure(data=[
                go.Pie(
                    labels=sentiment_counts.index,
                    values=sentiment_counts.values,
                    marker=dict(colors=['#2E8B57', '#FFD700', '#DC143C']),
                    textinfo='label+percent+value'
                )
            ])
            fig_general.update_layout(
                title="🗳️ Distribución General de Sentimientos - Bolivia 2025",
                template="plotly_white",
                font=dict(size=14)
            )
            filename = f"{img_dir}/distribucion_general_{timestamp}.png"
            fig_general.write_image(filename, **self.png_config)
            saved_files.append(filename)
            
            # Análisis temporal general
            if len(self.sentiment_results) > 1:
                daily_sentiment = self.sentiment_results.groupby(
                    self.sentiment_results['date'].dt.date
                )['textblob_polarity'].mean().reset_index()
                
                fig_temporal = go.Figure()
                fig_temporal.add_trace(
                    go.Scatter(
                        x=daily_sentiment['date'],
                        y=daily_sentiment['textblob_polarity'],
                        mode='lines+markers',
                        line=dict(color='#1f77b4', width=3),
                        marker=dict(size=8)
                    )
                )
                fig_temporal.update_layout(
                    title="📈 Evolución Temporal del Sentimiento General",
                    xaxis_title="Fecha",
                    yaxis_title="Sentimiento Promedio",
                    template="plotly_white"
                )
                filename = f"{img_dir}/evolucion_temporal_general_{timestamp}.png"
                fig_temporal.write_image(filename, **self.png_config)
                saved_files.append(filename)
                
        except Exception as e:
            print(f"⚠️ Error en visualizaciones generales: {e}")
    
    def generate_safe_report(self, save_to_file: bool = True):
        """CORREGIDO: Genera reporte con manejo seguro de errores"""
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
        
        # CORREGIDO: Usar clave correcta para Quiroga
        report += f"""
JORGE "TUTO" QUIROGA:
• Posts encontrados: {stats['tuto_quiroga']['total_posts']}
"""
        
        if stats['tuto_quiroga']['total_posts'] > 0:
            report += f"""• Sentimiento promedio: {stats['tuto_quiroga']['avg_sentiment']:.3f}
• % Positivo: {stats['tuto_quiroga']['positive_pct']:.1f}%
• % Negativo: {stats['tuto_quiroga']['negative_pct']:.1f}%
• % Neutral: {stats['tuto_quiroga']['neutral_pct']:.1f}%
• Score promedio: {stats['tuto_quiroga']['avg_score']:.1f}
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
        
        # CORREGIDO: Usar clave correcta
        if stats['rodrigo_paz']['total_posts'] > 0 and stats['tuto_quiroga']['total_posts'] > 0:
            if stats['rodrigo_paz']['avg_sentiment'] > stats['tuto_quiroga']['avg_sentiment']:
                report += f"1. Rodrigo Paz tiene mejor sentimiento promedio ({stats['rodrigo_paz']['avg_sentiment']:.3f} vs {stats['tuto_quiroga']['avg_sentiment']:.3f})\n"
            else:
                report += f"1. Jorge Quiroga tiene mejor sentimiento promedio ({stats['tuto_quiroga']['avg_sentiment']:.3f} vs {stats['rodrigo_paz']['avg_sentiment']:.3f})\n"
        elif stats['rodrigo_paz']['total_posts'] > 0:
            sentiment_desc = 'positivo' if stats['rodrigo_paz']['avg_sentiment'] > 0 else 'negativo'
            report += f"1. Solo se encontraron datos suficientes para Rodrigo Paz (sentimiento {sentiment_desc})\n"
        elif stats['tuto_quiroga']['total_posts'] > 0:
            sentiment_desc = 'positivo' if stats['tuto_quiroga']['avg_sentiment'] > 0 else 'negativo'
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
            report += "• Expandar términos de búsqueda para capturar menciones de ambos candidatos\n"
        if len(recent_data) == 0:
            report += "• Actualizar datos con información más reciente\n"
        
        # DEBUGGING: Agregar información adicional
        report += f"""
🔍 INFORMACIÓN DE DEBUGGING:
• Búsqueda realizada para 'rodrigo_paz': {paz_posts_count} resultados
• Búsqueda realizada para 'tuto_quiroga': {quiroga_posts_count} resultados
• Si Jorge Quiroga = 0, verificar que el scraper use 'tuto_quiroga' como clave
"""
        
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

def main():
    """Función principal MEJORADA con nuevas opciones avanzadas"""
    print("🚀 ANALIZADOR AVANZADO DE SENTIMIENTOS - Bolivia 2025")
    print("="*70)
    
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
        analyzer = AdvancedBolivianElectionSentimentAnalyzer(data_file)
        analyzer.process_sentiment_analysis()
        
        print("\n📝 Generando reporte...")
        analyzer.generate_safe_report()
        
        print("\n🎨 OPCIONES DE VISUALIZACIÓN AVANZADAS:")
        print("="*50)
        print("1. Visualizaciones básicas (HTML)")
        print("2. Dashboard simple (HTML)")
        print("3. Solo comparación de candidatos (HTML)")
        print("4. Solo nube de palabras")
        print("5. 🆕 Cuadros comparativos completos (PNG Alta Calidad)")
        print("   ✅ Perfil individual de cada candidato (4 gráficos por candidato)")
        print("   ✅ Análisis detallado de sentimientos")
        print("   ✅ Comparación lado a lado")
        print("   ✅ Guardado en PNG de alta calidad (1200x800, 1400x500, 1600x800)")
        print("6. 🆕 Perfiles individuales (PNG)")
        print("   ✅ Dashboard 2x2 para cada candidato")
        print("   ✅ Distribución de sentimientos, evolución temporal, métricas")
        print("7. 🆕 Comparación lado a lado (PNG)")
        print("   ✅ Vista comparativa directa de ambos candidatos")
        print("   ✅ 6 gráficos en una sola imagen")
        print("8. 🆕 Análisis completo (PNG)")
        print("   ✅ Todas las visualizaciones generales + cuadros comparativos")
        print("   ✅ Conjunto completo de análisis")
        print("9. Solo el reporte (sin gráficos)")
        
        choice = input("\n🎯 Elige una opción (1-9): ").strip()
        
        if choice == "1":
            # Visualizaciones básicas HTML
            print("📊 Generando visualizaciones básicas...")
            analyzer.create_individual_charts()
            
        elif choice == "2":
            # Dashboard simple
            fig = analyzer.create_simple_dashboard()
            if fig:
                fig.show()
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                fig.write_html(f'dashboard_simple_{timestamp}.html')
                print(f"📊 Dashboard guardado en HTML")
        
        elif choice == "3":
            # Solo comparación de candidatos
            fig = analyzer.create_side_by_side_comparison()
            if fig:
                fig.show()
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                fig.write_html(f'comparacion_{timestamp}.html')
                print(f"🏆 Comparación guardada en HTML")
        
        elif choice == "4":
            # Solo nube de palabras
            print("⚠️ Función de nube de palabras no implementada en esta versión")
        
        elif choice in ["5", "6", "7", "8"]:
            # Nuevas opciones PNG de alta calidad
            print(f"🖼️ Generando visualizaciones PNG de alta calidad...")
            saved_files, img_dir = analyzer.save_png_visualizations(choice)
            
            if saved_files:
                print(f"\n🎉 ¡Visualizaciones PNG generadas exitosamente!")
                print(f"📁 Directorio: {img_dir}")
                print(f"📊 Archivos generados ({len(saved_files)}):")
                for file in saved_files:
                    print(f"   ✅ {file}")
                
                # Mostrar algunas visualizaciones
                if choice == "5" or choice == "8":
                    stats, candidate_data = analyzer.generate_candidate_stats()
                    
                    if len(candidate_data['paz']) > 0:
                        fig_paz = analyzer.create_candidate_individual_profile(
                            candidate_data['paz'], 'Rodrigo Paz Pereira', '#1f77b4'
                        )
                        if fig_paz:
                            fig_paz.show()
                    
                    if len(candidate_data['quiroga']) > 0:
                        fig_quiroga = analyzer.create_candidate_individual_profile(
                            candidate_data['quiroga'], 'Jorge "Tuto" Quiroga', '#ff7f0e'
                        )
                        if fig_quiroga:
                            fig_quiroga.show()
                    
                    fig_comparison = analyzer.create_side_by_side_comparison()
                    if fig_comparison:
                        fig_comparison.show()
                
                elif choice == "6":
                    stats, candidate_data = analyzer.generate_candidate_stats()
                    
                    if len(candidate_data['paz']) > 0:
                        fig_paz = analyzer.create_candidate_individual_profile(
                            candidate_data['paz'], 'Rodrigo Paz Pereira', '#1f77b4'
                        )
                        if fig_paz:
                            fig_paz.show()
                    
                    if len(candidate_data['quiroga']) > 0:
                        fig_quiroga = analyzer.create_candidate_individual_profile(
                            candidate_data['quiroga'], 'Jorge "Tuto" Quiroga', '#ff7f0e'
                        )
                        if fig_quiroga:
                            fig_quiroga.show()
                
                elif choice == "7":
                    fig_comparison = analyzer.create_side_by_side_comparison()
                    if fig_comparison:
                        fig_comparison.show()
            else:
                print("⚠️ No se pudieron generar las visualizaciones PNG")
        
        elif choice == "9":
            print("📝 Solo reporte generado")
        
        else:
            print("❓ Opción no válida, generando visualizaciones básicas...")
            analyzer.create_individual_charts()
        
        print(f"\n🎉 ¡Análisis completado exitosamente!")
        print(f"⏰ Tiempo: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Resumen final
        stats, candidate_data = analyzer.generate_candidate_stats()
        print(f"\n📊 RESUMEN FINAL:")
        print(f"   • Total posts: {len(analyzer.sentiment_results)}")
        print(f"   • Posts Rodrigo Paz: {len(candidate_data['paz'])}")
        print(f"   • Posts Jorge Quiroga: {len(candidate_data['quiroga'])}")
        
        if choice in ["5", "6", "7", "8"]:
            print(f"   • Imágenes PNG generadas: {len(saved_files) if 'saved_files' in locals() else 0}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()