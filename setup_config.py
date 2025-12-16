"""
Script de Instalación y Configuración - Sistema de Hashing v2.1.0

Facilita el setup inicial del sistema en cualquier entorno.

Ejecutar:
    python setup_config.py

Autor: Ciencia de Datos
Fecha: 16 de diciembre de 2025
"""

import os
import sys
from pathlib import Path
import shutil
import json


def crear_estructura_directorios(base_dir: Path):
    """Crea estructura de directorios necesaria."""
    directorios = [
        base_dir,
        base_dir / "control",
        base_dir / "control" / "backups",
        base_dir / "control" / "diferencias",
    ]
    
    print("\n📁 Creando estructura de directorios...")
    for directorio in directorios:
        directorio.mkdir(parents=True, exist_ok=True)
        print(f"   ✅ {directorio}")


def crear_env_file(ruta_env: Path):
    """Crea archivo .env desde .env.example."""
    ejemplo = ruta_env.parent / ".env.example"
    
    if not ejemplo.exists():
        print(f"\n⚠️ No se encontró .env.example")
        return
    
    if ruta_env.exists():
        respuesta = input(f"\n⚠️ {ruta_env} ya existe. ¿Sobrescribir? (s/n): ")
        if respuesta.lower() != 's':
            print("   ⏭️ Saltando creación de .env")
            return
    
    print(f"\n📝 Creando {ruta_env}...")
    shutil.copy2(ejemplo, ruta_env)
    print(f"   ✅ Archivo creado")
    print(f"\n⚠️ IMPORTANTE: Editar {ruta_env} y configurar:")
    print("   - Rutas (HASH_BASE_DIR, etc.)")
    print("   - Opciones (HASH_BACKUP_AUTO, HASH_EMAIL_ENABLED)")
    print("   - SMTP (si usas emails)")


def verificar_config_json(base_dir: Path):
    """Verifica y muestra estado de config_tablas.json."""
    config_file = base_dir / "config_tablas.json"
    
    print(f"\n⚙️ Verificando {config_file}...")
    
    if not config_file.exists():
        print("   ⚠️ config_tablas.json NO EXISTE")
        print(f"   📋 Crear manualmente o usar template del README")
        return
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        print("   ✅ config_tablas.json válido")
        
        # Verificar secciones
        if 'configuracion_global' in config:
            print("   ✅ Sección 'configuracion_global' encontrada")
        else:
            print("   ⚠️ Falta sección 'configuracion_global'")
        
        if 'notificaciones' in config:
            print("   ✅ Sección 'notificaciones' encontrada")
        else:
            print("   ⚠️ Falta sección 'notificaciones'")
        
        if 'tablas' in config:
            num_tablas = len(config['tablas'])
            print(f"   ✅ {num_tablas} tabla(s) configurada(s)")
        else:
            print("   ⚠️ Falta sección 'tablas'")
    
    except json.JSONDecodeError as e:
        print(f"   ❌ JSON inválido: {e}")
    except Exception as e:
        print(f"   ❌ Error: {e}")


def instalar_dependencias():
    """Instala dependencias opcionales."""
    print("\n📦 Verificando dependencias...")
    
    dependencias = {
        'python-dotenv': 'Cargar variables de entorno desde .env',
        'streamlit': 'Dashboard interactivo',
        'plotly': 'Gráficos en dashboard'
    }
    
    print("\nDependencias opcionales:")
    for pkg, desc in dependencias.items():
        try:
            __import__(pkg.replace('-', '_'))
            print(f"   ✅ {pkg} - {desc}")
        except ImportError:
            print(f"   ⚠️ {pkg} - {desc} (NO INSTALADO)")
    
    respuesta = input("\n¿Instalar dependencias faltantes? (s/n): ")
    if respuesta.lower() == 's':
        print("\n📥 Instalando...")
        os.system(f"{sys.executable} -m pip install python-dotenv streamlit plotly")
    else:
        print("\n⏭️ Puedes instalarlas después con:")
        print("   pip install python-dotenv streamlit plotly")


def test_configuracion():
    """Prueba que la configuración funcione."""
    print("\n🧪 Probando configuración...")
    
    try:
        from config import obtener_configuracion
        
        config = obtener_configuracion()
        print("   ✅ config.py importado correctamente")
        
        print("\n📊 Configuración cargada:")
        config_dict = config.to_dict()
        for key, value in list(config_dict.items())[:5]:
            print(f"   {key}: {value}")
        print("   ...")
        
        return True
    except Exception as e:
        print(f"   ❌ Error al cargar configuración: {e}")
        return False


def mostrar_siguiente_pasos():
    """Muestra siguientes pasos."""
    print("\n" + "="*70)
    print("✅ SETUP COMPLETADO")
    print("="*70)
    
    print("\n📋 Próximos pasos:")
    print("\n1. Configurar entorno:")
    print("   - Editar .env con tus rutas y opciones")
    print("   - O configurar variables de entorno del sistema")
    
    print("\n2. Configurar notificaciones (opcional):")
    print("   - En .env: HASH_SMTP_USER, HASH_SMTP_PASSWORD, etc.")
    print("   - O en config_tablas.json sección 'notificaciones'")
    
    print("\n3. Probar configuración:")
    print("   python ejemplo_configuracion.py")
    
    print("\n4. Ejecutar sistema:")
    print("""
   from hashados.hash_control import HashControlador
   import pandas as pd
   
   # Inicializar (carga config automáticamente)
   controlador = HashControlador()
   
   # Procesar datos
   df = pd.read_csv("datos.csv")
   resultado = controlador.procesar_tabla(
       df=df,
       pais="Chile",
       tabla="MiTabla",
       columnas_clave=['ID']
   )
    """)
    
    print("\n5. Dashboard (opcional):")
    print("   streamlit run dashboard_alertas.py")
    
    print("\n📖 Documentación:")
    print("   - README_V2.1.md - Funcionalidades completas")
    print("   - CONFIGURACION_ENTORNOS.md - Configuración por entorno")
    print("   - .env.example - Template de variables")
    print("\n")


def main():
    """Ejecuta setup completo."""
    print("\n🔧 SISTEMA DE HASHING v2.1.0")
    print("SCRIPT DE INSTALACIÓN Y CONFIGURACIÓN")
    print("="*70)
    
    # Detectar directorio base
    script_dir = Path(__file__).parent
    print(f"\n📂 Directorio actual: {script_dir}")
    
    # Preguntar por base_dir
    print("\n¿Dónde quieres instalar el sistema?")
    print(f"1. Aquí ({script_dir})")
    print("2. Otra ubicación")
    
    opcion = input("\nOpción (1/2): ").strip()
    
    if opcion == '2':
        nueva_ruta = input("Ruta completa: ").strip()
        base_dir = Path(nueva_ruta)
    else:
        base_dir = script_dir
    
    print(f"\n✅ Base dir: {base_dir}")
    
    # Crear directorios
    crear_estructura_directorios(base_dir)
    
    # Crear .env
    ruta_env = base_dir / ".env"
    crear_env_file(ruta_env)
    
    # Verificar config JSON
    verificar_config_json(base_dir)
    
    # Instalar dependencias
    instalar_dependencias()
    
    # Test configuración
    test_ok = test_configuracion()
    
    # Siguientes pasos
    mostrar_siguiente_pasos()
    
    if not test_ok:
        print("\n⚠️ ADVERTENCIA: El test de configuración falló.")
        print("Revisar errores antes de continuar.")


if __name__ == "__main__":
    main()
