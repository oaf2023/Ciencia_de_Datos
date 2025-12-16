# Script de instalación de dependencias para Comparativa

Write-Host "====================================" -ForegroundColor Cyan
Write-Host "Instalación de Dependencias" -ForegroundColor Cyan
Write-Host "Comparativa de Facturación" -ForegroundColor Cyan
Write-Host "====================================" -ForegroundColor Cyan
Write-Host ""

# Verificar Python
try {
    $pythonVersion = python --version
    Write-Host "✓ Python encontrado: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python no encontrado. Por favor instala Python 3.8+" -ForegroundColor Red
    exit 1
}

# Instalar dependencias
Write-Host ""
Write-Host "Instalando dependencias..." -ForegroundColor Yellow
pip install -r requirements.txt

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✓ Dependencias instaladas correctamente" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "✗ Error instalando dependencias" -ForegroundColor Red
    exit 1
}

# Crear directorio de resultados
if (-not (Test-Path "resultados")) {
    New-Item -ItemType Directory -Path "resultados" | Out-Null
    Write-Host "✓ Directorio 'resultados' creado" -ForegroundColor Green
}

# Verificar archivo .env
if (-not (Test-Path ".env")) {
    Write-Host ""
    Write-Host "⚠️  Archivo .env no encontrado" -ForegroundColor Yellow
    Write-Host "Por favor crea un archivo .env con las credenciales de Snowflake" -ForegroundColor Yellow
    Write-Host "Ver README.md para más información" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "====================================" -ForegroundColor Cyan
Write-Host "Instalación completada" -ForegroundColor Green
Write-Host "Ejecuta: .\run_app.ps1" -ForegroundColor Cyan
Write-Host "====================================" -ForegroundColor Cyan
