@echo off
REM Lanzador de la app Streamlit de Markov
REM Asegúrate de tener instalado: pip install streamlit pandas numpy matplotlib networkx

cd /d "%~dp0"
python -m streamlit run markov_analyzer_app.py
pause
