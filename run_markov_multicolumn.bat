@echo off
REM Script para lanzar la app Streamlit Multicolumna en Windows (CMD)

echo.
echo ========================================
echo   Analizador Markov Multi-Columna
echo   (Versión mejorada con comparación)
echo ========================================
echo.

REM Chequear si está en el directorio correcto
if not exist "markov_analyzer_multicolumn.py" (
    echo ERROR: No se encontró markov_analyzer_multicolumn.py
    echo Por favor, asegúrate de estar en c:\Ciencia de Datos
    pause
    exit /b 1
)

REM Activar venv si existe
if exist ".venv\Scripts\activate.bat" (
    echo Activando entorno virtual...
    call .venv\Scripts\activate.bat
) else (
    echo Aviso: Entorno virtual no encontrado
    echo Asegúrate de tener las dependencias instaladas:
    echo   pip install -r requirements_markov.txt
    echo.
)

REM Lanzar la app
echo Iniciando app Streamlit...
echo URL: http://localhost:8501
echo.
echo Presiona Ctrl+C para detener.
echo.

python -m streamlit run markov_analyzer_multicolumn.py

pause
