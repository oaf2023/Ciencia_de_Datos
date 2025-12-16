#!/usr/bin/env python3
"""
Script de validación previa: chequea dependencias y sintaxis de markov_analyzer_app.py
Ejecutar: python validar_app.py
"""

import sys
import subprocess
import os

print("=" * 70)
print("🔍 VALIDADOR DE APP MARKOV - CHEQUEO PREVIA")
print("=" * 70)

# 1. Verificar Python version
print("\n✓ Verificando Python version...")
python_ver = sys.version_info
if python_ver.major >= 3 and python_ver.minor >= 8:
    print(f"  ✅ Python {python_ver.major}.{python_ver.minor}.{python_ver.micro} OK")
else:
    print(f"  ❌ Python 3.8+ requerido. Tienes {python_ver.major}.{python_ver.minor}")
    sys.exit(1)

# 2. Verificar dependencias instaladas
print("\n✓ Verificando dependencias...")
required_packages = [
    'streamlit',
    'pandas',
    'numpy',
    'matplotlib',
    'networkx',
    'scipy',
]

missing = []
for pkg in required_packages:
    try:
        __import__(pkg)
        print(f"  ✅ {pkg:15} instalado")
    except ImportError:
        print(f"  ❌ {pkg:15} FALTA")
        missing.append(pkg)

if missing:
    print(f"\n⚠️  Paquetes faltantes: {', '.join(missing)}")
    print("\nInstalar con:")
    print(f"  pip install {' '.join(missing)}")
    sys.exit(1)

# 3. Verificar archivo principal
print("\n✓ Verificando archivo markov_analyzer_app.py...")
if os.path.exists("markov_analyzer_app.py"):
    print("  ✅ Archivo existe")
    
    # Chequeo básico de sintaxis
    try:
        with open("markov_analyzer_app.py", "r", encoding="utf-8") as f:
            code = f.read()
            compile(code, "markov_analyzer_app.py", "exec")
        print("  ✅ Sintaxis válida")
    except SyntaxError as e:
        print(f"  ❌ Error de sintaxis: {e}")
        sys.exit(1)
else:
    print("  ❌ Archivo NO ENCONTRADO")
    sys.exit(1)

# 4. Verificar archivo de requisitos
print("\n✓ Verificando requirements_markov.txt...")
if os.path.exists("requirements_markov.txt"):
    print("  ✅ Archivo existe")
else:
    print("  ⚠️  Archivo NO existe (creando uno básico...)")
    with open("requirements_markov.txt", "w") as f:
        f.write("\n".join([
            "streamlit==1.28.1",
            "pandas==2.0.3",
            "numpy==1.24.3",
            "matplotlib==3.7.2",
            "networkx==3.1",
            "scipy==1.11.2",
        ]))
    print("  ✅ Archivo creado")

# 5. Chequeo de ejemplo CSV
print("\n✓ Verificando archivo ejemplo_transacciones.csv...")
if os.path.exists("ejemplo_transacciones.csv"):
    print("  ✅ Archivo existe")
else:
    print("  ⚠️  Archivo NO existe (no es crítico, pero útil para testing)")

# 6. Resumen final
print("\n" + "=" * 70)
print("✅ VALIDACIÓN COMPLETADA - APP LISTA PARA EJECUTAR")
print("=" * 70)
print("\nPara lanzar la app, ejecuta:")
print("  python -m streamlit run markov_analyzer_app.py")
print("\nO usa el launcher:")
print("  .\\run_markov_app.ps1  (PowerShell)")
print("  .\\run_markov_app.bat  (CMD)")
print("=" * 70)
