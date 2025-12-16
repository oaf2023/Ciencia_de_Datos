# Script para ejecutar la aplicación Reflex
# Uso: .\run_reflex.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Sistema de Comparación - Versión Reflex" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Verificar que estamos en la carpeta correcta
if (-not (Test-Path "reflex_app.py")) {
    Write-Host "❌ Error: No se encontró reflex_app.py" -ForegroundColor Red
    Write-Host "   Asegúrate de ejecutar este script desde C:\Ciencia de Datos\Comparativa_Reflex\" -ForegroundColor Yellow
    exit 1
}

# Activar entorno virtual
Write-Host "🔧 Activando entorno virtual..." -ForegroundColor Yellow
if (Test-Path ".venv\Scripts\Activate.ps1") {
    & .\.venv\Scripts\Activate.ps1
} else {
    Write-Host "❌ Error: No se encontró el entorno virtual" -ForegroundColor Red
    Write-Host "   Ejecuta primero: python -m venv .venv" -ForegroundColor Yellow
    exit 1
}

# Verificar que .env existe
if (-not (Test-Path ".env")) {
    Write-Host "⚠️  Advertencia: No se encontró archivo .env" -ForegroundColor Yellow
    Write-Host "   Copia .env.example a .env y configura tus credenciales" -ForegroundColor Yellow
    
    $respuesta = Read-Host "¿Continuar de todos modos? (s/N)"
    if ($respuesta -ne "s" -and $respuesta -ne "S") {
        exit 1
    }
}

# Crear carpeta de logs si no existe
if (-not (Test-Path "logs")) {
    Write-Host "📁 Creando carpeta de logs..." -ForegroundColor Yellow
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

# Ejecutar Reflex
Write-Host ""
Write-Host "🚀 Iniciando aplicación Reflex..." -ForegroundColor Green
Write-Host ""
Write-Host "   Frontend: http://localhost:3000" -ForegroundColor Cyan
Write-Host "   Backend:  http://localhost:8000" -ForegroundColor Cyan
Write-Host ""
Write-Host "Presiona Ctrl+C para detener" -ForegroundColor Gray
Write-Host ""

reflex run
