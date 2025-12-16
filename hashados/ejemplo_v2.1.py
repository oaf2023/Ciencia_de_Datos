"""
Ejemplos de Uso - Sistema de Hashing v2.1.0

Demuestra las nuevas funcionalidades:
1. Backup automático
2. Notificaciones por email
3. Dashboard Streamlit

Autor: Ciencia de Datos
Fecha: 16 de diciembre de 2025
"""

import pandas as pd
from pathlib import Path
import sys

# Agregar path del módulo
sys.path.insert(0, str(Path(__file__).parent))

from hash_control import HashControlador
from notificaciones import NotificadorEmail


def ejemplo_1_backup_automatico():
    """
    Ejemplo 1: Backup Automático
    
    Demuestra cómo el backup se crea automáticamente antes de cada guardado.
    """
    print("\n" + "="*60)
    print("EJEMPLO 1: BACKUP AUTOMÁTICO")
    print("="*60)
    
    # Activar backup automático
    controlador = HashControlador(backup_automatico=True)
    
    # Crear datos de prueba
    df = pd.DataFrame({
        'Fecha': ['2025-12-01', '2025-12-02', '2025-12-03'],
        'ID': [1, 2, 3],
        'Monto': [100.50, 200.75, 300.25]
    })
    
    print("\n1. Procesando datos con backup automático activado...")
    resultado = controlador.procesar_tabla(
        df=df,
        pais="Chile",
        tabla="EjemploBackup",
        columnas_clave=['Fecha', 'ID'],
        columnas_float=['Monto']
    )
    
    print(f"\n2. Resultado: {resultado['verificacion']['mensaje']}")
    
    # Verificar backups creados
    backup_dir = Path("C:/Ciencia de Datos/hashados/control/backups")
    if backup_dir.exists():
        backups = list(backup_dir.glob("control_backup_*.jsonl"))
        print(f"\n3. ✅ Backups creados: {len(backups)}")
        if backups:
            print(f"   Último backup: {backups[-1].name}")
    else:
        print("\n3. ⚠️ Directorio de backups no existe")
    
    print("\n" + "="*60)


def ejemplo_2_notificaciones_email():
    """
    Ejemplo 2: Test de Configuración de Email
    
    Verifica la configuración sin enviar email real.
    """
    print("\n" + "="*60)
    print("EJEMPLO 2: NOTIFICACIONES POR EMAIL")
    print("="*60)
    
    print("\n1. Inicializando notificador...")
    notificador = NotificadorEmail()
    
    print("\n2. Verificando configuración...")
    status = notificador.test_configuracion()
    
    print("\n3. Estado de configuración:")
    print(f"   - Email habilitado: {status['enabled']}")
    print(f"   - SMTP Server: {status['smtp_server']}")
    print(f"   - SMTP Port: {status['smtp_port']}")
    print(f"   - SMTP User: {status['smtp_user']}")
    print(f"   - Destinatarios: {status['num_destinatarios']}")
    print(f"   - Config completa: {'✅' if status['config_completa'] else '❌'}")
    
    if not status['config_completa']:
        print("\n⚠️ NOTA: Para activar emails, configurar en config_tablas.json:")
        print("""
        {
          "notificaciones": {
            "email_enabled": true,
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
            "smtp_user": "tu_email@gmail.com",
            "smtp_password": "tu_password_app",
            "destinatarios": ["admin@empresa.com"]
          }
        }
        """)
    
    print("\n" + "="*60)


def ejemplo_3_integracion_completa():
    """
    Ejemplo 3: Integración Completa
    
    Muestra el workflow completo con todas las funcionalidades activadas.
    """
    print("\n" + "="*60)
    print("EJEMPLO 3: INTEGRACIÓN COMPLETA")
    print("="*60)
    
    # Inicializar con todas las opciones
    print("\n1. Inicializando HashControlador con todas las opciones...")
    controlador = HashControlador(
        backup_automatico=True,      # Backup automático
        notificaciones_email=False   # Emails (False para test)
    )
    
    print(f"   - Backup automático: {'✅' if controlador.backup_automatico else '❌'}")
    print(f"   - Notificaciones email: {'✅' if controlador.notificaciones_email else '❌'}")
    
    # Crear dos versiones de datos (simular modificación)
    print("\n2. Creando datos de prueba...")
    
    # Versión 1
    df_v1 = pd.DataFrame({
        'Fecha': ['2025-12-01', '2025-12-02'],
        'ID': [1, 2],
        'Monto': [100.0, 200.0]
    })
    
    # Versión 2 (modificada)
    df_v2 = pd.DataFrame({
        'Fecha': ['2025-12-01', '2025-12-02'],
        'ID': [1, 2],
        'Monto': [100.0, 250.0]  # ← Modificado
    })
    
    # Primera ejecución (control inicial)
    print("\n3. Primera ejecución (control inicial)...")
    resultado_1 = controlador.procesar_tabla(
        df=df_v1,
        pais="Chile",
        tabla="EjemploCompleto",
        columnas_clave=['Fecha', 'ID'],
        columnas_float=['Monto']
    )
    print(f"   Resultado: {resultado_1['verificacion']['mensaje']}")
    
    # Segunda ejecución (con modificación)
    print("\n4. Segunda ejecución (datos modificados)...")
    resultado_2 = controlador.procesar_tabla(
        df=df_v2,
        pais="Chile",
        tabla="EjemploCompleto",
        columnas_clave=['Fecha', 'ID'],
        columnas_float=['Monto'],
        df_anterior=df_v1  # ← Comparar diferencias
    )
    print(f"   Resultado: {resultado_2['verificacion']['mensaje']}")
    
    if resultado_2['verificacion']['resultado'] == 'MODIFICADO':
        print("\n5. ⚠️ MODIFICACIÓN DETECTADA:")
        print(f"   - Hash nuevo: {resultado_2['hash_nuevo'][:16]}...")
        print(f"   - Versión: {resultado_2['version']}")
        
        if resultado_2.get('diferencias_path'):
            print(f"   - Reporte de diferencias: {resultado_2['diferencias_path']}")
        
        if controlador.notificaciones_email:
            print("   - ✉️ Email enviado a destinatarios")
        else:
            print("   - ✉️ Email deshabilitado (para activar: email_enabled=true en config)")
        
        print("   - 📦 Backup automático creado")
    
    print("\n" + "="*60)


def ejemplo_4_dashboard_info():
    """
    Ejemplo 4: Información del Dashboard
    
    Muestra cómo ejecutar el dashboard.
    """
    print("\n" + "="*60)
    print("EJEMPLO 4: DASHBOARD STREAMLIT")
    print("="*60)
    
    print("\n1. Para ejecutar el dashboard:")
    print("""
    cd "C:\\Ciencia de Datos\\hashados"
    streamlit run dashboard_alertas.py
    """)
    
    print("\n2. El dashboard se abrirá en: http://localhost:8501")
    
    print("\n3. Funcionalidades disponibles:")
    print("   - 📊 Métricas globales (controles, tablas, países, modificaciones)")
    print("   - 🚨 Alertas recientes (últimos 7 días)")
    print("   - 📈 Timeline de controles por día")
    print("   - 📊 Análisis de modificaciones por tabla")
    print("   - 🔍 Detalle por tabla específica")
    print("   - 📄 Visor de logs en tiempo real")
    
    print("\n4. Requiere instalar dependencias:")
    print("   pip install streamlit plotly")
    
    print("\n" + "="*60)


def ejemplo_5_configuracion_flexible():
    """
    Ejemplo 5: Configuración Flexible
    
    Muestra diferentes formas de configurar las opciones.
    """
    print("\n" + "="*60)
    print("EJEMPLO 5: CONFIGURACIÓN FLEXIBLE")
    print("="*60)
    
    print("\n1. Opción A: Configuración por defecto (lee config_tablas.json)")
    print("""
    controlador = HashControlador()
    # Lee backup_automatico y email_enabled de config_tablas.json
    """)
    
    print("\n2. Opción B: Override por código (ignora config)")
    print("""
    controlador = HashControlador(
        backup_automatico=True,      # Forzar activado
        notificaciones_email=False   # Forzar desactivado
    )
    """)
    
    print("\n3. Opción C: Activar solo backup")
    print("""
    # config_tablas.json:
    {
      "configuracion_global": {
        "backup_automatico": true
      },
      "notificaciones": {
        "email_enabled": false
      }
    }
    """)
    
    print("\n4. Opción D: Activar solo emails")
    print("""
    # config_tablas.json:
    {
      "configuracion_global": {
        "backup_automatico": false
      },
      "notificaciones": {
        "email_enabled": true,
        "smtp_server": "smtp.gmail.com",
        ...
      }
    }
    """)
    
    print("\n5. Opción E: Todo activado")
    print("""
    # config_tablas.json:
    {
      "configuracion_global": {
        "backup_automatico": true
      },
      "notificaciones": {
        "email_enabled": true,
        ...
      }
    }
    """)
    
    print("\n" + "="*60)


def main():
    """Ejecuta todos los ejemplos."""
    print("\n🔒 SISTEMA DE HASHING v2.1.0 - EJEMPLOS DE USO")
    print("Nuevas funcionalidades opcionales:")
    print("  ✅ Backup automático")
    print("  ✅ Notificaciones email")
    print("  ✅ Dashboard Streamlit")
    
    # Ejecutar ejemplos
    ejemplo_1_backup_automatico()
    ejemplo_2_notificaciones_email()
    ejemplo_3_integracion_completa()
    ejemplo_4_dashboard_info()
    ejemplo_5_configuracion_flexible()
    
    print("\n" + "="*60)
    print("✅ EJEMPLOS COMPLETADOS")
    print("="*60)
    print("\n📖 Para más información:")
    print("   - Documentación completa: README_V2.1.md")
    print("   - Configuración: config_tablas.json")
    print("   - Dashboard: streamlit run dashboard_alertas.py")
    print("\n")


if __name__ == "__main__":
    main()
