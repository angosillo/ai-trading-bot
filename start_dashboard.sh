#!/bin/bash

# Script de inicio rápido para el Dashboard de Trading

echo "🤖 AI Trading Bot Dashboard - Startup Script"
echo "=============================================="
echo ""

# Verificar que Python está instalado
if ! command -v python3 &> /dev/null
then
    echo "❌ Python3 no está instalado. Por favor instálalo primero."
    exit 1
fi

# Verificar que pip está instalado
if ! command -v pip &> /dev/null && ! command -v pip3 &> /dev/null
then
    echo "❌ pip no está instalado. Por favor instálalo primero."
    exit 1
fi

# Verificar si las dependencias están instaladas
echo "📦 Verificando dependencias..."
if ! python3 -c "import streamlit" &> /dev/null; then
    echo "⚠️  Streamlit no está instalado. Instalando dependencias..."
    pip install -r requirements.txt
else
    echo "✅ Dependencias verificadas"
fi

echo ""
echo "Selecciona el dashboard a ejecutar:"
echo "1) Dashboard Demo (con simulación)"
echo "2) Dashboard Integrado (con modelo real)"
echo ""
read -p "Opción [1-2]: " choice

case $choice in
    1)
        echo ""
        echo "🚀 Iniciando Dashboard Demo..."
        echo "📍 URL: http://localhost:8501"
        echo ""
        streamlit run dashboard.py
        ;;
    2)
        # Verificar que existe un modelo entrenado
        if [ ! -d "models" ] || [ -z "$(ls -A models 2>/dev/null)" ]; then
            echo ""
            echo "⚠️  No se encontraron modelos entrenados en la carpeta 'models/'"
            echo "Por favor entrena un modelo primero ejecutando:"
            echo "  python combined.py"
            echo ""
            exit 1
        fi

        echo ""
        echo "🚀 Iniciando Dashboard Integrado..."
        echo "📍 URL: http://localhost:8501"
        echo ""
        streamlit run dashboard_integrated.py
        ;;
    *)
        echo "❌ Opción inválida"
        exit 1
        ;;
esac
