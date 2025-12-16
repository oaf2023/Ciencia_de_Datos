# Lanzador de la app Streamlit de Markov (PowerShell)
# Asegúrate de tener instalado: pip install streamlit pandas numpy matplotlib networkx

Write-Host "🚀 Iniciando Analizador de Markov..." -ForegroundColor Green
Write-Host "📍 Ubicación: $(Get-Location)" -ForegroundColor Cyan
Write-Host ""

# Verificar que streamlit está instalado
if (-not (python -m pip show streamlit 2>&1 | Select-String "Name: streamlit" -Quiet)) {
    Write-Host "❌ Streamlit no instalado. Instalando..." -ForegroundColor Yellow
    python -m pip install streamlit pandas numpy matplotlib networkx
}

Write-Host "✅ Iniciando app..." -ForegroundColor Green
python -m streamlit run markov_analyzer_app.py
