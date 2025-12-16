"""
Ejemplo de Configuración Centralizada - Sistema de Hashing v2.1.0

Demuestra cómo usar config.py para ejecutar el sistema en diferentes entornos
sin cambios de código.

Autor: Ciencia de Datos
Fecha: 16 de diciembre de 2025
"""

import os
import sys
from pathlib import Path

# Agregar path del módulo
sys.path.insert(0, str(Path(__file__).parent))

from config import ConfiguracionHash, obtener_configuracion, limpiar_configuracion
from hash_control import HashControlador
import pandas as pd


def ejemplo_1_configuracion_por_defecto():
    """
    Ejemplo 1: Configuración por Defecto
    
    Usa valores hardcodeados (C:/Ciencia de Datos/hashados).
    """
    print("\n" + "="*70)
    print("EJEMPLO 1: CONFIGURACIÓN POR DEFECTO")
    print("="*70)
    
    print("\n1. Cargar configuración sin parámetros...")
    config = ConfiguracionHash()
    
    print("\n2. Configuración cargada:")
    for key, value in config.to_dict().items():
        print(f"   {key}: {value}")
    
    print("\n3. Inicializar HashControlador...")
    controlador = HashControlador()
    
    print(f"\n✅ Sistema inicializado en: {controlador.base_dir}")
    print("="*70)


def ejemplo_2_variables_entorno():
    """
    Ejemplo 2: Configuración con Variables de Entorno
    
    Simula configuración usando variables de entorno.
    """
    print("\n" + "="*70)
    print("EJEMPLO 2: VARIABLES DE ENTORNO")
    print("="*70)
    
    print("\n1. Configurar variables de entorno temporales...")
    # Simular variables de entorno (en producción, vienen de .env o sistema)
    os.environ['HASH_BASE_DIR'] = 'D:/Datos/hashados'
    os.environ['HASH_BACKUP_AUTO'] = 'true'
    os.environ['HASH_EMAIL_ENABLED'] = 'false'
    
    print("   HASH_BASE_DIR = D:/Datos/hashados")
    print("   HASH_BACKUP_AUTO = true")
    print("   HASH_EMAIL_ENABLED = false")
    
    print("\n2. Limpiar configuración anterior...")
    limpiar_configuracion()
    
    print("\n3. Cargar configuración (lee env vars)...")
    config = obtener_configuracion(forzar_recarga=True)
    
    print("\n4. Configuración cargada:")
    print(f"   Base dir: {config.base_dir}")
    print(f"   Control dir: {config.control_dir}")
    print(f"   Backup automático: {config.backup_automatico}")
    print(f"   Email enabled: {config.email_enabled}")
    
    # Limpiar env vars
    del os.environ['HASH_BASE_DIR']
    del os.environ['HASH_BACKUP_AUTO']
    del os.environ['HASH_EMAIL_ENABLED']
    
    print("\n✅ Configuración aplicada desde variables de entorno")
    print("="*70)


def ejemplo_3_override_por_codigo():
    """
    Ejemplo 3: Override por Código
    
    Parámetros del constructor tienen prioridad sobre env y config.
    """
    print("\n" + "="*70)
    print("EJEMPLO 3: OVERRIDE POR CÓDIGO")
    print("="*70)
    
    print("\n1. Limpiar configuración...")
    limpiar_configuracion()
    
    print("\n2. Inicializar con parámetros específicos...")
    controlador = HashControlador(
        base_dir="E:/MiProyecto/hashados",
        backup_automatico=True,
        notificaciones_email=False
    )
    
    print("\n3. Configuración aplicada:")
    print(f"   Base dir: {controlador.base_dir}")
    print(f"   Control dir: {controlador.control_dir}")
    print(f"   Backup dir: {controlador.backup_dir}")
    print(f"   Backup automático: {controlador.backup_automatico}")
    print(f"   Notificaciones email: {controlador.notificaciones_email}")
    
    print("\n✅ Parámetros de código tienen prioridad")
    print("="*70)


def ejemplo_4_docker_simulation():
    """
    Ejemplo 4: Simulación Docker
    
    Simula variables de entorno típicas de Docker.
    """
    print("\n" + "="*70)
    print("EJEMPLO 4: SIMULACIÓN DOCKER")
    print("="*70)
    
    print("\n1. Configurar variables de entorno Docker...")
    os.environ['HASH_BASE_DIR'] = '/app/hashados'
    os.environ['HASH_CONTROL_DIR'] = '/app/hashados/control'
    os.environ['HASH_BACKUP_DIR'] = '/mnt/backups'
    os.environ['HASH_LOGS_DIR'] = '/var/log/hashados'
    os.environ['HASH_BACKUP_AUTO'] = 'true'
    os.environ['HASH_EMAIL_ENABLED'] = 'true'
    
    print("   HASH_BASE_DIR = /app/hashados")
    print("   HASH_BACKUP_DIR = /mnt/backups")
    print("   HASH_LOGS_DIR = /var/log/hashados")
    
    print("\n2. Cargar configuración...")
    limpiar_configuracion()
    config = obtener_configuracion(forzar_recarga=True)
    
    print("\n3. Configuración Docker:")
    print(f"   Base dir: {config.base_dir}")
    print(f"   Control dir: {config.control_dir}")
    print(f"   Backup dir: {config.backup_dir}")
    print(f"   Logs dir: {config.logs_dir}")
    print(f"   Backup automático: {config.backup_automatico}")
    
    # Limpiar env vars
    for key in ['HASH_BASE_DIR', 'HASH_CONTROL_DIR', 'HASH_BACKUP_DIR', 
                'HASH_LOGS_DIR', 'HASH_BACKUP_AUTO', 'HASH_EMAIL_ENABLED']:
        if key in os.environ:
            del os.environ[key]
    
    print("\n✅ Configuración Docker simulada")
    print("="*70)


def ejemplo_5_azure_cloud_simulation():
    """
    Ejemplo 5: Simulación Azure Cloud
    
    Simula variables de entorno típicas de Azure.
    """
    print("\n" + "="*70)
    print("EJEMPLO 5: SIMULACIÓN AZURE CLOUD")
    print("="*70)
    
    print("\n1. Configurar variables de entorno Azure...")
    os.environ['HASH_BASE_DIR'] = '/mnt/storage/hashados'
    os.environ['HASH_BACKUP_DIR'] = '/mnt/backups'
    os.environ['HASH_DIFERENCIAS_DIR'] = '/mnt/diferencias'
    os.environ['HASH_LOGS_DIR'] = '/var/log/hashados'
    os.environ['HASH_BACKUP_AUTO'] = 'true'
    os.environ['HASH_EMAIL_ENABLED'] = 'true'
    os.environ['HASH_SMTP_SERVER'] = 'smtp.office365.com'
    os.environ['HASH_SMTP_PORT'] = '587'
    os.environ['HASH_SMTP_USER'] = 'alertas@empresa.com'
    os.environ['HASH_EMAIL_DESTINATARIOS'] = 'admin@empresa.com,ops@empresa.com'
    
    print("   HASH_BASE_DIR = /mnt/storage/hashados")
    print("   HASH_BACKUP_DIR = /mnt/backups (Azure File Share)")
    print("   HASH_SMTP_SERVER = smtp.office365.com")
    
    print("\n2. Cargar configuración...")
    limpiar_configuracion()
    config = obtener_configuracion(forzar_recarga=True)
    
    print("\n3. Configuración Azure:")
    print(f"   Base dir: {config.base_dir}")
    print(f"   Backup dir: {config.backup_dir}")
    print(f"   Diferencias dir: {config.diferencias_dir}")
    print(f"   Logs dir: {config.logs_dir}")
    
    print("\n4. Configuración de notificaciones:")
    config_notif = config.obtener_config_notificaciones()
    print(f"   Email enabled: {config_notif['email_enabled']}")
    print(f"   SMTP server: {config_notif['smtp_server']}")
    print(f"   SMTP port: {config_notif['smtp_port']}")
    print(f"   Destinatarios: {config_notif['destinatarios']}")
    
    # Limpiar env vars
    for key in list(os.environ.keys()):
        if key.startswith('HASH_'):
            del os.environ[key]
    
    print("\n✅ Configuración Azure Cloud simulada")
    print("="*70)


def ejemplo_6_test_configuracion():
    """
    Ejemplo 6: Test de Configuración
    
    Verifica que la configuración esté correcta.
    """
    print("\n" + "="*70)
    print("EJEMPLO 6: TEST DE CONFIGURACIÓN")
    print("="*70)
    
    print("\n1. Cargar configuración actual...")
    limpiar_configuracion()
    config = obtener_configuracion()
    
    print("\n2. Verificar configuración:")
    config_dict = config.to_dict()
    
    for key, value in config_dict.items():
        status = "✅" if value else "⚠️"
        print(f"   {status} {key}: {value}")
    
    print("\n3. Verificar directorios existen:")
    directorios = {
        'Base': config.base_dir,
        'Control': config.control_dir,
        'Backup': config.backup_dir,
        'Diferencias': config.diferencias_dir,
        'Logs': config.logs_dir
    }
    
    for nombre, directorio in directorios.items():
        existe = directorio.exists()
        status = "✅" if existe else "❌"
        print(f"   {status} {nombre}: {directorio} ({'existe' if existe else 'NO EXISTE'})")
    
    print("\n4. Verificar archivos:")
    archivos = {
        'Control JSONL': config.control_file,
        'Alertas LOG': config.alertas_file
    }
    
    for nombre, archivo in archivos.items():
        existe = archivo.exists()
        status = "✅" if existe else "⚠️"
        print(f"   {status} {nombre}: {archivo} ({'existe' if existe else 'se creará'})")
    
    print("\n✅ Test de configuración completado")
    print("="*70)


def ejemplo_7_uso_real():
    """
    Ejemplo 7: Uso Real
    
    Demuestra uso completo con datos reales.
    """
    print("\n" + "="*70)
    print("EJEMPLO 7: USO REAL CON CONFIGURACIÓN CENTRALIZADA")
    print("="*70)
    
    print("\n1. Limpiar configuración y cargar fresh...")
    limpiar_configuracion()
    
    print("\n2. Inicializar HashControlador (usa config centralizada)...")
    controlador = HashControlador()
    
    print("\n3. Crear datos de prueba...")
    df = pd.DataFrame({
        'Fecha': ['2025-12-01', '2025-12-02', '2025-12-03'],
        'ID': [1, 2, 3],
        'Monto': [100.50, 200.75, 300.25]
    })
    print(f"   DataFrame creado: {len(df)} filas")
    
    print("\n4. Procesar datos...")
    resultado = controlador.procesar_tabla(
        df=df,
        pais="Chile",
        tabla="EjemploConfig",
        columnas_clave=['Fecha', 'ID'],
        columnas_float=['Monto']
    )
    
    print("\n5. Resultado:")
    print(f"   Estado: {resultado['verificacion']['resultado']}")
    print(f"   Mensaje: {resultado['verificacion']['mensaje']}")
    print(f"   Versión: {resultado.get('version', 'N/A')}")
    print(f"   Total registros: {resultado['total_registros']}")
    
    print("\n6. Archivos generados:")
    if controlador.control_file.exists():
        print(f"   ✅ Control: {controlador.control_file}")
    if controlador.backup_automatico:
        backups = list(controlador.backup_dir.glob("control_backup_*.jsonl"))
        print(f"   ✅ Backups: {len(backups)} archivo(s)")
    
    print("\n✅ Ejemplo real completado")
    print("="*70)


def main():
    """Ejecuta todos los ejemplos."""
    print("\n🔧 SISTEMA DE HASHING v2.1.0")
    print("EJEMPLOS DE CONFIGURACIÓN CENTRALIZADA")
    print("="*70)
    
    print("\n📚 Estos ejemplos demuestran cómo ejecutar el sistema en:")
    print("   - Local (Windows/Linux)")
    print("   - Docker")
    print("   - Azure Cloud")
    print("   - AWS / GCP (similar a Azure)")
    
    # Ejecutar ejemplos
    ejemplo_1_configuracion_por_defecto()
    ejemplo_2_variables_entorno()
    ejemplo_3_override_por_codigo()
    ejemplo_4_docker_simulation()
    ejemplo_5_azure_cloud_simulation()
    ejemplo_6_test_configuracion()
    ejemplo_7_uso_real()
    
    print("\n" + "="*70)
    print("✅ TODOS LOS EJEMPLOS COMPLETADOS")
    print("="*70)
    
    print("\n📖 Documentación:")
    print("   - Configuración centralizada: config.py")
    print("   - Variables de entorno: .env.example")
    print("   - Guía por entorno: CONFIGURACION_ENTORNOS.md")
    print("   - README v2.1: README_V2.1.md")
    
    print("\n🚀 Para ejecutar en producción:")
    print("   1. Copiar .env.example a .env")
    print("   2. Ajustar variables según entorno")
    print("   3. Ejecutar sin cambios de código")
    print("\n")


if __name__ == "__main__":
    main()
