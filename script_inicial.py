#!/usr/bin/env python3
"""
Script de configuración inicial para análisis de sentimientos
Elecciones Bolivia 2025
"""

import subprocess
import sys
import os

def install_requirements():
    """Instala las dependencias necesarias"""
    print("📦 Instalando dependencias...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", 
                              "praw", "pandas", "textblob", "plotly", 
                              "matplotlib", "seaborn", "python-dotenv"])
        print("✅ Dependencias instaladas correctamente")
        return True
    except subprocess.CalledProcessError:
        print("❌ Error instalando dependencias")
        return False

def setup_textblob():
    """Configura TextBlob para análisis de sentimientos"""
    print("🔧 Configurando TextBlob...")
    try:
        subprocess.check_call([sys.executable, "-m", "textblob.download_corpora"])
        print("✅ TextBlob configurado correctamente")
        return True
    except subprocess.CalledProcessError:
        print("❌ Error configurando TextBlob")
        return False

def create_directories():
    """Crea directorios necesarios"""
    directories = ['data', 'reports', 'visualizations']
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"📁 Creado directorio: {directory}")
        else:
            print(f"📁 Directorio ya existe: {directory}")

def check_env_file():
    """Verifica si existe el archivo .env"""
    if not os.path.exists('.env'):
        print("⚠️  No se encontró archivo .env")
        print("📋 Crea un archivo .env con tus credenciales de Reddit:")
        print("   REDDIT_CLIENT_ID=tu_client_id")
        print("   REDDIT_CLIENT_SECRET=tu_client_secret") 
        print("   REDDIT_USER_AGENT=tu_user_agent")
        return False
    else:
        print("✅ Archivo .env encontrado")
        return True

def main():
    """Función principal de configuración"""
    print("🚀 CONFIGURACIÓN INICIAL - Análisis de Sentimientos Bolivia 2025")
    print("="*60)
    
    # Crear directorios
    create_directories()
    
    # Instalar dependencias
    if not install_requirements():
        return
    
    # Configurar TextBlob
    if not setup_textblob():
        print("⚠️  TextBlob no se configuró correctamente, pero puedes continuar")
    
    # Verificar .env
    check_env_file()
    
    print("\n" + "="*60)
    print("🎉 CONFIGURACIÓN COMPLETADA")
    print("="*60)
    print("📋 Próximos pasos:")
    print("1. Asegúrate de tener el archivo .env con credenciales")
    print("2. Ejecuta: python reddit_scraper.py")
    print("3. Luego ejecuta: python sentiment_analysis.py")
    print("\n💡 Todo está listo para el análisis!")

if __name__ == "__main__":
    main()