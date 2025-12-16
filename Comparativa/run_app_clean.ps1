# Script para limpiar caché y ejecutar Streamlit

Write-Host "🧹 Limpiando caché de Python..." -ForegroundColor Cyan
Get-ChildItem -Path . -Include __pycache__,*.pyc -Recurse -Force | Remove-Item -Force -Recurse -ErrorAction SilentlyContinue

Write-Host "✅ Caché limpiado" -ForegroundColor Green
Write-Host ""
Write-Host "🚀 Iniciando Streamlit..." -ForegroundColor Cyan
Write-Host ""

streamlit run app.py
