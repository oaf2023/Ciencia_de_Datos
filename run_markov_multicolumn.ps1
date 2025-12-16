#!/usr/bin/env pwsh
# Script para lanzar la app Streamlit Multicolumna en Windows (PowerShell)

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   Analizador Markov Multi-Columna" -ForegroundColor Cyan
Write-Host "   (Versión mejorada con comparación)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Chequear si está en el directorio correcto
if (-not (Test-Path "markov_analyzer_multicolumn.py")) {
    Write-Host "ERROR: No se encontró markov_analyzer_multicolumn.py" -ForegroundColor Red
    Write-Host "Por favor, asegúrate de estar en c:\Ciencia de Datos" -ForegroundColor Red
    Read-Host "Presiona Enter para salir"
    exit 1
}

# Activar venv si existe
if (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "Activando entorno virtual..." -ForegroundColor Yellow
    & ".venv\Scripts\Activate.ps1"
} else {
    Write-Host "Aviso: Entorno virtual no encontrado" -ForegroundColor Yellow
    Write-Host "Asegúrate de tener las dependencias instaladas:" -ForegroundColor Yellow
    Write-Host "  pip install -r requirements_markov.txt" -ForegroundColor Yellow
    Write-Host ""
}

# Lanzar la app
Write-Host "Iniciando app Streamlit..." -ForegroundColor Green
Write-Host "URL: http://localhost:8501" -ForegroundColor Green
Write-Host ""
Write-Host "Presiona Ctrl+C para detener." -ForegroundColor Yellow
Write-Host ""

python -m streamlit run markov_analyzer_multicolumn.py

Read-Host "Presiona Enter para salir"
