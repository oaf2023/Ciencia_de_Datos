#!/usr/bin/env python3
# Nombre:        documentar_campos_tabla_sql_con_plantilla_gl0001_25.py
# Fecha:         04/11/2025
# Autor:         OAF
# Utilidad:      Genera un documento Word (.docx) con la documentación completa de todos los campos
#                de una tabla en SQL Server, siguiendo estrictamente la guía "Doc GL 0001-25".
# Conexión API:  No usa API externa. Se conecta a SQL Server mediante SQLAlchemy + pyodbc.
# Descripción:   Este script recibe el nombre de una tabla y produce un informe profesional en Word
#                que cumple con las 21 categorías definidas en el estándar de gobierno de datos:
#                Nombre Técnico, Funcional, Definición, Tipo de Dato, Dominio, Origen, Transformación,
#                Destino, Dueño, Steward, Usuarios Autorizados, Sensibilidad, Reglas de Negocio,
#                Calidad, Lineage, Historial de Cambios, Número del Campo, Tabla/BD, Criticidad,
#                Réplicas, Formación de otros campos, y Formato de Salida.
# Ejemplo salida: documentacion_tabla_MC020104.docx
# Nota:          Usa el formato de conexión que proporcionaste, con quote_plus para la contraseña.

import sys
import os
import re
from datetime import datetime
from urllib.parse import quote_plus
from typing import List, Dict, Any

# Bandera de compatibilidad futura (Python 3.13+)
PYTHON_VERSION = sys.version_info
USE_ASYNC = PYTHON_VERSION.major == 3 and PYTHON_VERSION.minor >= 13

try:
    from sqlalchemy import create_engine, inspect, text
    from docx import Document
except ImportError as e:
    print("❌ Error: Falta un paquete necesario. Ejecuta:")
    print("pip install sqlalchemy pyodbc python-docx")
    sys.exit(1)


def conectar_con_formato_usuario(
    username: str,
    password: str,
    server: str,
    database: str,
    driver: str = "ODBC Driver 17 for SQL Server"
) -> Any:
    """
    Conexión SQL usando el formato exacto que funciona para ti.
    """
    encoded_password = quote_plus(password)
    # Reemplazar espacios en el driver por +
    driver_encoded = driver.replace(" ", "+")
    conn_str = (
        f"mssql+pyodbc://{username}:{encoded_password}@{server}/{database}"
        f"?driver={driver_encoded}"
    )
    print(f"🔧 Cadena de conexión (oculta): mssql+pyodbc://{username}:***@{server}/{database}?driver={driver_encoded}")
    engine = create_engine(conn_str, echo=False)
    engine.connect().close()  # Verifica conexión
    return engine


def obtener_metadatos_con_inspector(engine, nombre_tabla: str, esquema: str = "dbo") -> List[Dict[str, Any]]:
    """
    Usa el inspector de SQLAlchemy para extraer columnas y sus tipos.
    """
    inspector = inspect(engine)
    try:
        columnas = inspector.get_columns(table_name=nombre_tabla, schema=esquema)
        if not columnas:
            raise ValueError(f"No se encontraron columnas en '{esquema}.{nombre_tabla}'")
    except Exception as e:
        raise RuntimeError(f"Error al inspeccionar tabla: {e}")

    resultado = []
    for col in columnas:
        tipo = col["type"]
        tipo_str = str(tipo).upper()
        # Mejorar representación de tipo (opcional: extender según necesidad)
        resultado.append({
            "name": col["name"],
            "type": tipo_str,
            "nullable": col.get("nullable", True)
        })
    return resultado


def inferir_nombre_funcional(nombre_tecnico: str) -> str:
    return re.sub(r"_", " ", nombre_tecnico).title()


def clasificar_sensibilidad(nombre_tecnico: str) -> str:
    pii = r"(correo|email|telefono|dni|ssn|clave|password|fecha_nac|rfc|nit|direccion|nombre|apellido|cliente|contacto)"
    if re.search(pii, nombre_tecnico, re.IGNORECASE):
        return "Alta – Información personal identificable (PII) – GDPR/LGPD"
    return "Baja – No sensible"


def clasificar_criticidad(nombre_tecnico: str) -> str:
    criticos = ["id", "monto", "estado", "fecha", "total", "activo", "saldo", "riesgo", "valor"]
    if any(c in nombre_tecnico.lower() for c in criticos):
        return "Alta"
    return "Media"


def generar_documento_word(nombre_tabla: str, esquema: str, columnas: List[Dict], archivo_salida: str):
    doc = Document()
    doc.add_heading(f"Documentación de Campos – Tabla: {esquema}.{nombre_tabla}", 0)
    doc.add_paragraph(f"Documento generado el: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    doc.add_paragraph("Estándar: Doc GL 0001-25 Creado modestamente por OAF – Gobierno de Datos (DAMA-DMBOK2, ISO, GDPR, TOGAF, COBIT)")
    doc.add_page_break()

    for i, col in enumerate(columnas, start=1):
        nombre_tecnico = col["name"]
        tipo_dato = col["type"]
        nombre_funcional = inferir_nombre_funcional(nombre_tecnico)
        sensibilidad = clasificar_sensibilidad(nombre_tecnico)
        criticidad = clasificar_criticidad(nombre_tecnico)

        doc.add_heading(f"CAMPO #{i:03d}: {nombre_tecnico}", level=1)

        tabla = doc.add_table(rows=1, cols=2)
        tabla.style = "Table Grid"
        hdr = tabla.rows[0].cells
        hdr[0].text = "Categoría"
        hdr[1].text = "Valor"

        metadatos = {
            "Nombre Técnico": nombre_tecnico,
            "Nombre Funcional": nombre_funcional,
            "Definición": "A definir por el dueño del dato. Requiere revisión funcional.",
            "Tipo de Dato": tipo_dato,
            "Dominio de Valores": "Sin validar (revisar con steward)",
            "Origen": f"Tabla {esquema}.{nombre_tabla} en SQL Server",
            "Transformación": "No aplica (campo fuente)",
            "Destino(s)": "Documentar en catálogo de datos",
            "Dueño (Data Owner)": "Definir – Comité de Gobierno de Datos",
            "Data Steward": "Analista de Datos",
            "Usuarios Autorizados": "Roles definidos por política de acceso",
            "Sensibilidad": sensibilidad,
            "Reglas de negocio asociadas": "Por definir",
            "Calidad del campo": "Completitud: ?%, Exactitud: ?%",
            "Lineage": f"{esquema}.{nombre_tabla} → Consumo directo",
            "Historial de cambios": "Sin registro (implementar control de versiones)",
            "Número del Campo": f"F{i:03d}",
            "Nombre de la Tabla o Base de Datos": f"{esquema}.{nombre_tabla}",
            "Criticidad": criticidad,
            "Réplicas del Campo en Otros Sistemas": "No documentado",
            "Formación de otros campos": "No documentado",
            "Formato de salida en informes y visualizaciones": "Según tipo de dato (requiere estandarización)"
        }

        for categoria, valor in metadatos.items():
            celdas = tabla.add_row().cells
            celdas[0].text = categoria
            celdas[1].text = str(valor)

        doc.add_page_break()

    doc.save(archivo_salida)


# === Ejecución principal ===
if __name__ == "__main__":
    # 🔑 Tus credenciales exactas (sin codificar antes)
    username = "rdgp"
    password = "P3muGP@386x"  # ¡sin codificar aquí!
    server = r"IBMSQLN1\DynamicsChile"
    database = "GPCPR"
    tabla = "movGC_vtDocumentoVtaCab"
    esquema = "dbo"
    driver = "ODBC Driver 17 for SQL Server"

    try:
        print("🔌 Conectando con tu formato de conexión...")
        engine = conectar_con_formato_usuario(username, password, server, database, driver)

        print(f"🔍 Obteniendo metadatos de la tabla '{tabla}'...")
        columnas = obtener_metadatos_con_inspector(engine, tabla, esquema)

        archivo_salida = f"documentacion_tabla_{tabla.upper()}.docx"
        print(f"📝 Generando documento Word...")
        generar_documento_word(tabla, esquema, columnas, archivo_salida)

        print(f"✅ ¡Listo! Documento generado: {archivo_salida}")

    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)