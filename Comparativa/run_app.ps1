# Script para ejecutar la aplicación Streamlit de comparativa

Write-Host "Iniciando aplicación de Comparativa de Facturación..." -ForegroundColor Green
Write-Host ""

# Verificar si existe el directorio de resultados
if (-not (Test-Path "resultados")) {
    New-Item -ItemType Directory -Path "resultados" | Out-Null
    Write-Host "✓ Directorio 'resultados' creado" -ForegroundColor Cyan
}

# Ejecutar Streamlit
streamlit run app.py

Write-Host ""
Write-Host "Aplicación cerrada." -ForegroundColor Yellow
