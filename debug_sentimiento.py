#!/usr/bin/env python3
"""
Script de debug para verificar los datos antes del análisis completo
"""

import pandas as pd
import glob
import os

def debug_data_file():
    """
    Verifica los datos del archivo CSV para debug
    """
    print("🔍 DEBUG: Verificando archivos de datos...")
    
    # Buscar archivos CSV
    csv_files = glob.glob("data/reddit_candidatos_bolivia_*.csv")
    if not csv_files:
        csv_files = glob.glob("reddit_candidatos_bolivia_*.csv")
    
    if not csv_files:
        print("❌ No se encontraron archivos CSV")
        return None
    
    # Usar el más reciente
    latest_file = max(csv_files, key=os.path.getctime)
    print(f"📂 Archivo más reciente: {latest_file}")
    
    try:
        # Cargar datos
        df = pd.read_csv(latest_file, encoding='utf-8-sig')
        print(f"✅ Datos cargados: {len(df)} filas")
        
        # Verificar columnas
        print(f"📋 Columnas disponibles: {list(df.columns)}")
        
        # Verificar datos de candidatos
        print(f"\n🎯 Análisis de menciones de candidatos:")
        
        if 'candidates_mentioned' in df.columns:
            # Ver primeras menciones
            mentioned_sample = df['candidates_mentioned'].dropna().head(10)
            print(f"📝 Primeras 10 menciones:")
            for i, mention in enumerate(mentioned_sample, 1):
                print(f"  {i}. {mention}")
            
            # Contar menciones
            paz_count = df['candidates_mentioned'].str.contains('rodrigo_paz', na=False).sum()
            quiroga_count = df['candidates_mentioned'].str.contains('jorge_quiroga', na=False).sum()
            empty_count = df['candidates_mentioned'].isna().sum() + (df['candidates_mentioned'] == '').sum()
            
            print(f"\n📊 Estadísticas de menciones:")
            print(f"  - Rodrigo Paz: {paz_count}")
            print(f"  - Jorge Quiroga: {quiroga_count}")
            print(f"  - Sin menciones: {empty_count}")
            print(f"  - Total posts: {len(df)}")
        
        # Verificar texto
        if 'full_text' in df.columns:
            text_lengths = df['full_text'].str.len()
            print(f"\n📝 Análisis de texto:")
            print(f"  - Longitud promedio: {text_lengths.mean():.1f} caracteres")
            print(f"  - Longitud mínima: {text_lengths.min()}")
            print(f"  - Longitud máxima: {text_lengths.max()}")
            
            # Mostrar algunos textos de ejemplo
            valid_texts = df[df['full_text'].str.len() > 50]['full_text'].head(3)
            print(f"\n📖 Ejemplos de texto:")
            for i, text in enumerate(valid_texts, 1):
                print(f"  {i}. {text[:100]}...")
        
        # Verificar fechas
        if 'created_date' in df.columns:
            df['created_date'] = pd.to_datetime(df['created_date'])
            print(f"\n📅 Análisis temporal:")
            print(f"  - Fecha más antigua: {df['created_date'].min()}")
            print(f"  - Fecha más reciente: {df['created_date'].max()}")
            print(f"  - Días cubiertos: {(df['created_date'].max() - df['created_date'].min()).days}")
        
        return df
        
    except Exception as e:
        print(f"❌ Error cargando archivo: {e}")
        return None

def simple_sentiment_test(df):
    """
    Prueba simple de análisis de sentimientos
    """
    if df is None or len(df) == 0:
        print("❌ No hay datos para probar")
        return
    
    print(f"\n🧪 PRUEBA SIMPLE DE SENTIMIENTO")
    print("="*40)
    
    try:
        from textblob import TextBlob
        
        # Tomar algunos posts para prueba
        sample_posts = df.head(5)
        
        for idx, row in sample_posts.iterrows():
            text = str(row.get('full_text', ''))[:200]  # Primeros 200 caracteres
            
            if len(text) > 10:
                blob = TextBlob(text)
                polarity = blob.sentiment.polarity
                
                sentiment = 'positivo' if polarity > 0.1 else 'negativo' if polarity < -0.1 else 'neutral'
                
                print(f"\n📝 Post {idx + 1}:")
                print(f"  Texto: {text}...")
                print(f"  Polaridad: {polarity:.3f} ({sentiment})")
                print(f"  Candidatos: {row.get('candidates_mentioned', 'N/A')}")
    
    except ImportError:
        print("⚠️ TextBlob no está instalado. Instala con: pip install textblob")
    except Exception as e:
        print(f"❌ Error en prueba de sentimiento: {e}")

def main():
    """
    Función principal de debug
    """
    print("🐛 SCRIPT DE DEBUG - Análisis de Sentimientos")
    print("="*50)
    
    # Verificar archivo
    df = debug_data_file()
    
    if df is not None:
        # Prueba simple
        simple_sentiment_test(df)
        
        print(f"\n✅ Debug completado. El archivo parece válido para análisis.")
        print(f"💡 Puedes proceder con el análisis completo usando:")
        print(f"   python sentiment_analysis.py")
    else:
        print(f"\n❌ Problemas con los datos. Verifica:")
        print(f"1. Que el scraper haya ejecutado correctamente")
        print(f"2. Que exista el archivo CSV en la carpeta data/")
        print(f"3. Que el archivo tenga contenido válido")

if __name__ == "__main__":
    main()