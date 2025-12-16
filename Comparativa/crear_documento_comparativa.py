"""
Script para generar documento de documentación técnica de la aplicación Comparativa.
Incluye descripción, funcionamiento, uso y diagramas.
"""

import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from datetime import datetime

def add_page_break(doc):
    """Agrega un salto de página"""
    doc.add_page_break()

def add_heading_custom(doc, text, level, color=None):
    """Agrega un título personalizado con color"""
    heading = doc.add_heading(text, level=level)
    if color:
        for run in heading.runs:
            run.font.color.rgb = RGBColor(*color)
    return heading

def add_bullet_list(doc, items):
    """Agrega una lista con viñetas"""
    for item in items:
        p = doc.add_paragraph(item, style='List Bullet')
        p.paragraph_format.left_indent = Inches(0.5)

def add_numbered_list(doc, items):
    """Agrega una lista numerada"""
    for item in items:
        p = doc.add_paragraph(item, style='List Number')
        p.paragraph_format.left_indent = Inches(0.5)

def add_table_with_style(doc, headers, rows):
    """Agrega una tabla con estilo"""
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Light Grid Accent 1'
    
    # Headers
    hdr_cells = table.rows[0].cells
    for i, header in enumerate(headers):
        hdr_cells[i].text = header
        # Negrita en headers
        for paragraph in hdr_cells[i].paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
    
    # Rows
    for row_data in rows:
        row_cells = table.add_row().cells
        for i, cell_data in enumerate(row_data):
            row_cells[i].text = str(cell_data)
    
    return table

def add_ascii_diagram(doc, diagram_text):
    """Agrega un diagrama ASCII con formato monoespaciado"""
    p = doc.add_paragraph()
    run = p.add_run(diagram_text)
    run.font.name = 'Courier New'
    run.font.size = Pt(9)
    p.paragraph_format.left_indent = Inches(0.3)
    # Fondo gris claro
    shading_elm = OxmlElement('w:shd')
    shading_elm.set(qn('w:fill'), 'F0F0F0')
    p._element.get_or_add_pPr().append(shading_elm)
    return p

# Crear documento
doc = Document()

# ============================================================================
# PORTADA
# ============================================================================
title = doc.add_heading('Sistema de Comparación y Verificación de Datos', 0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

subtitle = doc.add_paragraph('Comparativa de Facturación Multi-Fuente')
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
subtitle.runs[0].font.size = Pt(16)
subtitle.runs[0].font.color.rgb = RGBColor(0, 102, 204)

doc.add_paragraph()
doc.add_paragraph()

info = doc.add_paragraph()
info.alignment = WD_ALIGN_PARAGRAPH.CENTER
info.add_run(f'Fecha: {datetime.now().strftime("%d de %B de %Y")}\n').font.size = Pt(12)
info.add_run('Versión: 2.0.0\n').font.size = Pt(12)
info.add_run('Sistema de Gestión de Datos ERP').font.size = Pt(12)

add_page_break(doc)

# ============================================================================
# TABLA DE CONTENIDOS
# ============================================================================
add_heading_custom(doc, 'Tabla de Contenidos', 1, (0, 102, 204))

toc_items = [
    '1. Resumen Ejecutivo',
    '2. Descripción General',
    '3. Arquitectura del Sistema',
    '4. Modos de Operación',
    '5. Flujo de Datos',
    '6. Funcionalidades Principales',
    '7. Componentes Técnicos',
    '8. Guía de Uso',
    '9. Interpretación de Resultados',
    '10. Logging y Auditoría',
    '11. Requisitos y Dependencias',
    '12. Mantenimiento y Troubleshooting'
]
add_numbered_list(doc, toc_items)

add_page_break(doc)

# ============================================================================
# 1. RESUMEN EJECUTIVO
# ============================================================================
add_heading_custom(doc, '1. Resumen Ejecutivo', 1, (0, 102, 204))

doc.add_paragraph(
    'El Sistema de Comparación y Verificación de Datos es una aplicación desarrollada en '
    'Python con interfaz Streamlit que permite la validación y comparación de datos de '
    'facturación entre tres fuentes principales: SQL Server (ERP local), Snowflake ERP y '
    'Snowflake Sellin (forecasts).'
)

doc.add_heading('Objetivos', level=2)
objectives = [
    'Garantizar integridad de datos entre sistemas operacionales y data warehouse',
    'Identificar discrepancias en cantidades vendidas entre fuentes',
    'Proporcionar visibilidad completa del proceso de extracción y comparación',
    'Facilitar auditorías con logging detallado',
    'Soportar análisis de calidad de datos en tiempo real'
]
add_bullet_list(doc, objectives)

doc.add_heading('Alcance Geográfico', level=2)
doc.add_paragraph('El sistema opera en cuatro países:')
countries = ['Chile', 'Perú', 'Colombia', 'Ecuador']
add_bullet_list(doc, countries)

doc.add_heading('Métricas Clave', level=2)
table_data = [
    ['Métrica', 'Descripción'],
    ['Fuentes de Datos', '3 (SQL Server, Snowflake ERP, Snowflake Sellin)'],
    ['Países Soportados', '4 (CHILE, PERU, COLOMBIA, ECUADOR)'],
    ['Modos de Operación', '2 (Comparación Facturación, Verificación ERP)'],
    ['Formatos de Salida', 'CSV, Excel, Logs TXT'],
    ['Logging', 'Completo con timestamps y métricas']
]
add_table_with_style(doc, table_data[0], table_data[1:])

add_page_break(doc)

# ============================================================================
# 2. DESCRIPCIÓN GENERAL
# ============================================================================
add_heading_custom(doc, '2. Descripción General', 1, (0, 102, 204))

doc.add_paragraph(
    'La aplicación integra dos módulos principales que permiten validar la consistencia '
    'de datos entre sistemas de origen (SQL Server) y sistemas de destino (Snowflake), '
    'además de comparar con datos de forecasting (Sellin).'
)

doc.add_heading('Propósito', level=2)
doc.add_paragraph(
    'Resolver la necesidad crítica de validar que los procesos de ETL (Extract, Transform, Load) '
    'están funcionando correctamente y que no existe pérdida o duplicación de datos durante '
    'la migración entre sistemas.'
)

doc.add_heading('Casos de Uso Principales', level=2)
use_cases = [
    'Validación post-ETL: Verificar que todos los registros se migraron correctamente',
    'Reconciliación mensual: Comparar totales de ventas entre fuentes',
    'Auditoría de calidad: Identificar productos sin EAN o con mapeos incorrectos',
    'Análisis de diferencias: Investigar discrepancias entre forecast y ventas reales',
    'Troubleshooting: Diagnosticar problemas en pipelines de datos con logs detallados'
]
add_numbered_list(doc, use_cases)

doc.add_heading('Usuarios Objetivo', level=2)
users = [
    'Ingenieros de Datos: Validación de pipelines ETL',
    'Analistas de BI: Verificación de fuentes para reportes',
    'Auditores: Trazabilidad y compliance de datos',
    'Administradores de Sistemas: Monitoreo de integridad'
]
add_bullet_list(doc, users)

add_page_break(doc)

# ============================================================================
# 3. ARQUITECTURA DEL SISTEMA
# ============================================================================
add_heading_custom(doc, '3. Arquitectura del Sistema', 1, (0, 102, 204))

doc.add_heading('Diagrama de Arquitectura', level=2)

architecture_diagram = """
┌─────────────────────────────────────────────────────────────────────────┐
│                         CAPA DE PRESENTACIÓN                            │
│                                                                         │
│  ┌───────────────────────────────────────────────────────────────┐    │
│  │                    Streamlit Web UI                           │    │
│  │  - Selección de país y fechas                                 │    │
│  │  - Radio buttons (Comparación / Verificación)                 │    │
│  │  - Visualización de métricas y tablas                         │    │
│  │  - Descarga de resultados (CSV/Excel)                         │    │
│  └───────────────────────────────────────────────────────────────┘    │
│                                 │                                       │
└─────────────────────────────────┼───────────────────────────────────────┘
                                  │
                    ┌─────────────┴─────────────┐
                    │                           │
                    ▼                           ▼
┌────────────────────────────────┐  ┌──────────────────────────────────┐
│   CAPA DE LÓGICA DE NEGOCIO    │  │     CAPA DE VERIFICACIÓN        │
│                                │  │                                  │
│  ┌──────────────────────────┐  │  │  ┌────────────────────────────┐ │
│  │  data_extractor.py       │  │  │  │ verificar_erp_snowflake.py │ │
│  │  v2.0.0                  │  │  │  │ v2.1.0                     │ │
│  │                          │  │  │  │                            │ │
│  │  - comparar_fuentes()    │  │  │  │ - verificar_pais()         │ │
│  │  - extraer_sql_server()  │  │  │  │ - verificar_todos_paises() │ │
│  │  - extraer_erp()         │  │  │  │ - logging detallado        │ │
│  │  - extraer_sellin()      │  │  │  │                            │ │
│  │  - logging completo      │  │  │  │                            │ │
│  └──────────────────────────┘  │  │  └────────────────────────────┘ │
│                                │  │                                  │
└────────────────┬───────────────┘  └──────────────┬───────────────────┘
                 │                                  │
                 │          ┌───────────────────────┘
                 │          │
                 ▼          ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      CAPA DE ACCESO A DATOS                             │
│                                                                         │
│  ┌──────────────────┐  ┌──────────────────┐  ┌────────────────────┐   │
│  │   SQL Server     │  │   Snowflake ERP  │  │  Snowflake Sellin  │   │
│  │   Connector      │  │   Connector      │  │   Connector        │   │
│  │                  │  │                  │  │                    │   │
│  │ - SQLAlchemy     │  │ - snowflake-     │  │ - snowflake-       │   │
│  │ - pyodbc         │  │   connector-     │  │   connector-       │   │
│  │                  │  │   python         │  │   python           │   │
│  └──────────────────┘  └──────────────────┘  └────────────────────┘   │
│         │                      │                      │                │
└─────────┼──────────────────────┼──────────────────────┼────────────────┘
          │                      │                      │
          ▼                      ▼                      ▼
┌──────────────────┐  ┌──────────────────┐  ┌────────────────────┐
│   SQL Server     │  │  Snowflake DWH   │  │  Snowflake DWH     │
│   (Dynamics)     │  │  Schema: ERP     │  │  Schema: FORECAST  │
│                  │  │                  │  │                    │
│ - GPCPR (Chile)  │  │ - CHILE_ERP      │  │ - Base_Sellin_     │
│ - GPPER (Peru)   │  │ - PERU_ERP       │  │   Fcst_Chile       │
│ - GPCOP (Colom.) │  │ - COLOMBIA_ERP   │  │ - Base_Sellin_     │
│ - GPECP (Ecua.)  │  │ - ECUADOR_ERP    │  │   Fcst_Peru        │
│                  │  │                  │  │ - Base_Sellin_     │
│                  │  │                  │  │   Fcst_Colombia    │
│                  │  │                  │  │ - Base_Sellin_     │
│                  │  │                  │  │   Fcst_Ecuador     │
└──────────────────┘  └──────────────────┘  └────────────────────┘

                        CAPA DE PERSISTENCIA
┌─────────────────────────────────────────────────────────────────────────┐
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────┐    │
│  │   logs/         │  │  resultados/    │  │   config.py         │    │
│  │                 │  │                 │  │                     │    │
│  │ - comparacion_  │  │ - resumen_      │  │ - SQL_SERVERS       │    │
│  │   *.log         │  │   *.csv         │  │ - SNOWFLAKE_CONFIG  │    │
│  │ - verificacion_ │  │ - detalles_     │  │ - .env (secrets)    │    │
│  │   *.log         │  │   *.xlsx        │  │                     │    │
│  └─────────────────┘  └─────────────────┘  └─────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
"""

add_ascii_diagram(doc, architecture_diagram)

doc.add_heading('Componentes Principales', level=2)
components = [
    'app.py: Frontend Streamlit con navegación por modos',
    'data_extractor.py: Módulo de extracción y comparación multi-fuente',
    'verificar_erp_snowflake.py: Módulo de verificación SQL-Snowflake',
    'config.py: Configuración centralizada de conexiones',
    'logs/: Almacenamiento de trazas de ejecución',
    'resultados/: Archivos CSV/Excel generados'
]
add_bullet_list(doc, components)

add_page_break(doc)

# ============================================================================
# 4. MODOS DE OPERACIÓN
# ============================================================================
add_heading_custom(doc, '4. Modos de Operación', 1, (0, 102, 204))

doc.add_heading('Modo 1: Comparación Facturación', level=2)
doc.add_paragraph(
    'Compara las cantidades vendidas de productos entre tres fuentes de datos para '
    'identificar discrepancias y validar la consistencia de la información.'
)

doc.add_heading('Fuentes Comparadas:', level=3)
sources = [
    'SQL Server (ERP Dynamics): Datos operacionales en tiempo real',
    'Snowflake ERP: Datos migrados vía ETL desde SQL Server',
    'Snowflake Sellin: Datos de forecast/planificación'
]
add_bullet_list(doc, sources)

doc.add_heading('Salidas Generadas:', level=3)
outputs_comp = [
    'DataFrame consolidado con columnas: PAIS, EAN, DESCRIPCION, NUM_MES, ANIO, CANTIDAD_SQL, CANTIDAD_ERP, CANTIDAD_SELLIN',
    'Columnas de diferencias: DIF_SQL_ERP, DIF_SQL_SELLIN, DIF_ERP_SELLIN',
    'Métricas por país: totales, productos únicos, porcentajes de diferencia',
    'Resumen consolidado CSV de todos los países',
    'Log detallado (opcional) con timestamps y métricas'
]
add_numbered_list(doc, outputs_comp)

doc.add_paragraph()
doc.add_heading('Modo 2: Verificación ERP', level=2)
doc.add_paragraph(
    'Verifica la integridad de la migración de datos entre SQL Server y Snowflake, '
    'validando que todos los registros estén presentes y que no existan duplicados.'
)

doc.add_heading('Validaciones Realizadas:', level=3)
validations = [
    'Conteo de registros en SQL Server vs Snowflake ERP',
    'Conteo de registros en SQL Server vs Snowflake Sellin',
    'Comparación de estructuras de tablas (columnas, tipos)',
    'Identificación de diferencias por país',
    'Verificación de rangos de fechas (mínima/máxima)',
    'Validación de productos únicos y clientes únicos'
]
add_bullet_list(doc, validations)

doc.add_heading('Salidas Generadas:', level=3)
outputs_verif = [
    'Tabla comparativa: País, SQL Server, Snow ERP, Snow Sellin, Diferencias, Estado de Match',
    'Métricas generales: Total registros, Países con diferencias, Match SQL-ERP, Match SQL-Sellin',
    'Detalles por país con 3 métricas principales',
    'Log detallado con estructura de tablas y análisis de columnas',
    'Archivo log guardado en logs/ (si se activa checkbox)'
]
add_numbered_list(doc, outputs_verif)

add_page_break(doc)

# ============================================================================
# 5. FLUJO DE DATOS
# ============================================================================
add_heading_custom(doc, '5. Flujo de Datos', 1, (0, 102, 204))

doc.add_heading('Flujo del Modo Comparación', level=2)

flow_comp = """
┌──────────────────────────────────────────────────────────────────────────┐
│                    FLUJO COMPARACIÓN FACTURACIÓN                         │
└──────────────────────────────────────────────────────────────────────────┘

  [Usuario selecciona país, fechas y activa "Guardar log"]
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  1. Configurar Logging                                 │
  │     - Si guardar_log=True: crear archivo log          │
  │     - Si no: solo logging a consola                   │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  2. Extracción Snowflake ERP (comparar_fuentes)        │
  │     - Conectar a Snowflake                             │
  │     - Query: SELECT EAN, DESC, MES, ANIO, CANTIDAD     │
  │     - Filtro: FEC_FECHA_DOCUMENTO BETWEEN fechas       │
  │     - Log: registros, cantidad total, productos únicos │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  3. Normalización ERP                                  │
  │     - Detectar productos sin EAN                       │
  │     - Generar pseudo-EANs basados en hash(DESCRIPCION) │
  │     - Log: cantidad de pseudo-EANs generados           │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  4. Extracción SQL Server (con ERP como referencia)    │
  │     - Conectar a SQL Server (GPCPR/GPPER/GPCOP/GPECP)  │
  │     - Obtener catálogo de productos desde Snowflake    │
  │     - Query facturación con JOIN por DESCRIPCION       │
  │     - Mapeo de EAN (prioridad: catálogo > ERP > hash)  │
  │     - Log: registros, mapeos exitosos, % de cobertura  │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  5. Extracción Snowflake Sellin                        │
  │     - Conectar a Snowflake                             │
  │     - Query: SELECT EAN, DESC, MES, ANIO, CANTIDAD     │
  │     - Filtro: ANIO/NUM_MES (NO usa columna FECHA)      │
  │     - Log: registros, cantidad total, productos únicos │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  6. Normalización Sellin                               │
  │     - Detectar productos sin EAN                       │
  │     - Generar pseudo-EANs basados en hash(DESCRIPCION) │
  │     - Log: cantidad de pseudo-EANs generados           │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  7. Consolidación (OUTER JOIN)                         │
  │     - Pivot por (PAIS, EAN, NUM_MES, ANIO)             │
  │     - Merge SQL + ERP + Sellin                         │
  │     - Rellenar NULLs con 0                             │
  │     - Asignar DESCRIPCION (prioridad: SQL > ERP > Sel) │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  8. Cálculo de Diferencias                             │
  │     - DIF_SQL_ERP = CANTIDAD_SQL - CANTIDAD_ERP        │
  │     - DIF_SQL_SELLIN = CANTIDAD_SQL - CANTIDAD_SELLIN  │
  │     - DIF_ERP_SELLIN = CANTIDAD_ERP - CANTIDAD_SELLIN  │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  9. Resumen Consolidado (LOG)                          │
  │     - Registros totales en comparación                 │
  │     - Productos únicos (EAN)                           │
  │     - Totales por fuente (SQL, ERP, Sellin)            │
  │     - Diferencias totales                              │
  │     - Coincidencias (registros con dif=0 y %)          │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  10. Visualización Streamlit                           │
  │     - Tabs por país                                    │
  │     - 4 métricas: Total SQL, ERP, Sellin, Productos    │
  │     - DataFrame con filtros y búsqueda                 │
  │     - Descarga CSV/Excel                               │
  │     - Resumen consolidado todos los países             │
  │     - Expander con log completo (si se guardó)         │
  └────────────────────────────────────────────────────────┘
"""

add_ascii_diagram(doc, flow_comp)

add_page_break(doc)

doc.add_heading('Flujo del Modo Verificación', level=2)

flow_verif = """
┌──────────────────────────────────────────────────────────────────────────┐
│                     FLUJO VERIFICACIÓN ERP                               │
└──────────────────────────────────────────────────────────────────────────┘

  [Usuario selecciona país(es), fechas y activa "Guardar log"]
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  1. Configurar Logging                                 │
  │     - Crear archivo: verificacion_streamlit_YYYYMMDD   │
  │     - FileHandler + ConsoleHandler                     │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  2. Conectar SQL Server (por país)                     │
  │     - Log: Server, Database, estado conexión           │
  │     - Query ERP completo con filtro de fechas          │
  │     - Log: total registros, columnas, fecha min/max    │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  3. Información Básica SQL Server                      │
  │     - Rango de fechas (inicio, fin, min datos, max)    │
  │     - Total CANTIDAD                                   │
  │     - Productos únicos                                 │
  │     - Clientes únicos                                  │
  │     - Log: lista de 41 columnas con tipos y nulls      │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  4. Verificar Snowflake ERP                            │
  │     - Conectar a Snowflake                             │
  │     - Query COUNT(*) con filtro FEC_FECHA_DOCUMENTO    │
  │     - Calcular: diferencia_sql_erp = count_sql - erp   │
  │     - DESCRIBE TABLE para obtener estructura           │
  │     - Log: 32 columnas ERP con tipos                   │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  5. Verificar Snowflake Sellin                         │
  │     - Convertir fechas a año/mes                       │
  │     - Query COUNT(*) con filtro ANIO/NUM_MES           │
  │     - Calcular: diferencia_sql_sellin                  │
  │     - DESCRIBE TABLE para obtener estructura           │
  │     - Log: columnas Sellin (ANIO, NUM_MES, EAN, etc)   │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  6. Resumen por País                                   │
  │     - SQL Server: X registros                          │
  │     - Snowflake ERP: Y registros                       │
  │     - Snowflake Sellin: Z registros                    │
  │     - Diferencias calculadas (6 métricas)              │
  │     - Estados de match: ✓ SI / ✗ NO                   │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  7. Repetir pasos 2-6 para cada país seleccionado      │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  8. Resumen Consolidado (todos los países)             │
  │     - Tabla formato texto (120 caracteres ancho):      │
  │       PAÍS | SQL Server | Snow ERP | Snow Sellin |     │
  │       Dif SQL-ERP | Match ERP | Match Sellin           │
  │     - Fila TOTAL al final                              │
  └────────────────────────────────────────────────────────┘
                           │
                           ▼
  ┌────────────────────────────────────────────────────────┐
  │  9. Visualización Streamlit                            │
  │     - Tabla comparativa (8 columnas)                   │
  │     - 6 métricas generales en columnas                 │
  │     - Expanders por país con detalles                  │
  │     - Descarga de log TXT                              │
  │     - Visualización del log en expander                │
  └────────────────────────────────────────────────────────┘
"""

add_ascii_diagram(doc, flow_verif)

add_page_break(doc)

# ============================================================================
# 6. FUNCIONALIDADES PRINCIPALES
# ============================================================================
add_heading_custom(doc, '6. Funcionalidades Principales', 1, (0, 102, 204))

doc.add_heading('6.1 Mapeo Inteligente de Productos (EAN)', level=2)
doc.add_paragraph(
    'Sistema de mapeo multi-nivel que intenta asignar códigos EAN a productos usando '
    'diferentes estrategias con prioridades definidas:'
)

mapping_table = [
    ['Prioridad', 'Estrategia', 'Fuente', 'Éxito Típico'],
    ['1', 'Mapeo por DESCRIPCION', 'Catálogo Snowflake país', '~85-95%'],
    ['2', 'Mapeo por DESCRIPCION', 'Snowflake ERP período', '~5-10%'],
    ['3', 'Pseudo-EAN (hash)', 'Generado dinámicamente', '100% restante']
]
add_table_with_style(doc, mapping_table[0], mapping_table[1:])

doc.add_paragraph()
doc.add_paragraph(
    'Los pseudo-EANs se generan como: 9000000000000 + (hash(DESCRIPCION) % 1000000000000). '
    'Esto garantiza que productos sin EAN puedan compararse entre fuentes usando su descripción '
    'como identificador único.'
)

doc.add_heading('6.2 Consolidación de Datos (OUTER JOIN)', level=2)
doc.add_paragraph(
    'El proceso de consolidación utiliza OUTER JOIN para incluir TODOS los productos que '
    'aparecen en al menos UNA de las tres fuentes:'
)

join_logic = [
    'Paso 1: Pivotar cada fuente agrupando por (PAIS, EAN, NUM_MES, ANIO)',
    'Paso 2: Merge SQL + ERP usando OUTER JOIN',
    'Paso 3: Merge resultado anterior + Sellin usando OUTER JOIN',
    'Paso 4: Rellenar valores NULL con 0 en columnas de cantidad',
    'Paso 5: Asignar DESCRIPCION con prioridad SQL > ERP > Sellin'
]
add_numbered_list(doc, join_logic)

doc.add_heading('6.3 Logging Detallado', level=2)
doc.add_paragraph('El sistema implementa logging en dos niveles:')

logging_features = [
    'Nivel INFO: Pasos del proceso, conteos, timestamps',
    'Nivel WARNING: Productos sin EAN, mapeos parciales',
    'Nivel ERROR: Errores de conexión, queries fallidas, tracebacks',
    'Formato: YYYY-MM-DD HH:MM:SS - LEVEL - MESSAGE',
    'Salida dual: Archivo (opcional) + Consola (siempre)',
    'Archivos guardados en logs/ con timestamp en nombre'
]
add_bullet_list(doc, logging_features)

doc.add_heading('6.4 Visualización Interactiva', level=2)
doc.add_paragraph('Streamlit proporciona una interfaz rica en componentes:')

ui_components = [
    'Radio buttons: Selección de modo (Comparación / Verificación)',
    'Date inputs: Rango de fechas con validación',
    'Multiselect: Selección múltiple de países',
    'Checkbox: Activar/desactivar guardado de log',
    'Tabs: Organización por país en modo Comparación',
    'Metrics: Visualización de KPIs con deltas y colores',
    'DataFrames: Tablas interactivas con filtros y búsqueda',
    'Expanders: Secciones colapsables para logs y detalles',
    'Progress bars: Indicadores de progreso en verificaciones',
    'Download buttons: Descarga de CSV y logs TXT'
]
add_bullet_list(doc, ui_components)

add_page_break(doc)

# ============================================================================
# 7. COMPONENTES TÉCNICOS
# ============================================================================
add_heading_custom(doc, '7. Componentes Técnicos', 1, (0, 102, 204))

doc.add_heading('7.1 data_extractor.py (v2.0.0)', level=2)

functions_data_extractor = [
    ['Función', 'Descripción', 'Retorno'],
    ['configurar_logging()', 'Configura handlers de logging', 'Logger object'],
    ['log_msg()', 'Registra mensaje con nivel', 'None'],
    ['get_snowflake_connection()', 'Crea conexión a Snowflake', 'Connection object'],
    ['extraer_datos_sql_server()', 'Extrae datos de SQL Server ERP', 'DataFrame (7 cols)'],
    ['extraer_datos_snowflake_erp()', 'Extrae datos de Snowflake ERP', 'DataFrame (7 cols)'],
    ['extraer_datos_snowflake_sellin()', 'Extrae datos de Snowflake Sellin', 'DataFrame (7 cols)'],
    ['comparar_fuentes()', 'Consolida y compara las 3 fuentes', 'DataFrame (12 cols)']
]
add_table_with_style(doc, functions_data_extractor[0], functions_data_extractor[1:])

doc.add_heading('Estructura del DataFrame retornado por comparar_fuentes():', level=3)
df_structure = [
    'PAIS: Nombre del país (CHILE, PERU, etc.)',
    'EAN: Código de producto (puede ser pseudo-EAN si inicia con 9000000000000)',
    'DESCRIPCION: Nombre del producto',
    'NUM_MES: Mes (1-12)',
    'ANIO: Año (ej: 2025)',
    'CANTIDAD_SQL: Cantidad vendida en SQL Server',
    'CANTIDAD_ERP: Cantidad vendida en Snowflake ERP',
    'CANTIDAD_SELLIN: Cantidad en forecast Snowflake Sellin',
    'DIF_SQL_ERP: Diferencia SQL - ERP',
    'DIF_SQL_SELLIN: Diferencia SQL - Sellin',
    'DIF_ERP_SELLIN: Diferencia ERP - Sellin'
]
add_bullet_list(doc, df_structure)

doc.add_heading('7.2 verificar_erp_snowflake.py (v2.1.0)', level=2)

functions_verificar = [
    ['Función', 'Descripción', 'Retorno'],
    ['configurar_logging()', 'Configura handlers de logging', 'Logger object'],
    ['verificar_pais()', 'Verifica un país específico', 'Dict con 10 métricas'],
    ['verificar_todos_paises()', 'Verifica todos los países', 'List[Dict]']
]
add_table_with_style(doc, functions_verificar[0], functions_verificar[1:])

doc.add_heading('Métricas retornadas por verificar_pais():', level=3)
metrics_verif = [
    'pais: Nombre del país',
    'sql_registros: Total registros en SQL Server',
    'snow_erp_registros: Total registros en Snowflake ERP',
    'snow_sellin_registros: Total registros en Snowflake Sellin',
    'diferencia_sql_erp: SQL - ERP',
    'diferencia_sql_sellin: SQL - Sellin',
    'diferencia_erp_sellin: ERP - Sellin',
    'match_sql_erp: "SI" si diferencia_sql_erp == 0',
    'match_sql_sellin: "SI" si diferencia_sql_sellin == 0',
    'match_erp_sellin: "SI" si diferencia_erp_sellin == 0'
]
add_bullet_list(doc, metrics_verif)

doc.add_heading('7.3 config.py', level=2)
doc.add_paragraph('Centraliza configuración de conexiones:')

config_vars = [
    'SQL_SERVERS: Dict con conexiones por país (server, database, driver)',
    'SNOWFLAKE_CONFIG: Dict con schemas y tablas por país',
    'get_sql_connection_string(): Genera connection string para SQLAlchemy'
]
add_bullet_list(doc, config_vars)

add_page_break(doc)

# ============================================================================
# 8. GUÍA DE USO
# ============================================================================
add_heading_custom(doc, '8. Guía de Uso', 1, (0, 102, 204))

doc.add_heading('8.1 Ejecución de la Aplicación', level=2)

doc.add_paragraph('1. Limpiar caché y ejecutar Streamlit:')
code = doc.add_paragraph()
run = code.add_run('cd "c:\\Ciencia de Datos\\Comparativa"\n.\\run_app_clean.ps1')
run.font.name = 'Courier New'
run.font.size = Pt(10)
# Fondo gris
shading_elm = OxmlElement('w:shd')
shading_elm.set(qn('w:fill'), 'F0F0F0')
code._element.get_or_add_pPr().append(shading_elm)

doc.add_paragraph()
doc.add_paragraph('2. La aplicación se abrirá en el navegador: http://localhost:8501')

doc.add_heading('8.2 Modo Comparación Facturación', level=2)

steps_comp = [
    'Seleccionar "📊 Comparación Facturación" en el radio button',
    'Elegir fecha inicio y fecha fin en el sidebar',
    'Seleccionar uno o más países (multiselect)',
    'Activar "Guardar log en archivo" si se desea trazabilidad',
    'Hacer clic en "🚀 Ejecutar Comparación"',
    'Esperar a que se procesen los datos (barra de progreso)',
    'Revisar las tabs por país con métricas y tablas',
    'Descargar resultados usando los botones CSV/Excel',
    'Revisar el resumen consolidado al final',
    'Si se guardó log, expandir y revisar el contenido'
]
add_numbered_list(doc, steps_comp)

doc.add_heading('8.3 Modo Verificación ERP', level=2)

steps_verif = [
    'Seleccionar "🔍 Verificación ERP" en el radio button',
    'Elegir fecha inicio y fecha fin en el sidebar',
    'Seleccionar uno o más países (multiselect)',
    'Activar "Guardar log en archivo" (recomendado para auditoría)',
    'Hacer clic en "🔍 Ejecutar Verificación"',
    'Observar la barra de progreso por país',
    'Revisar la tabla comparativa con 8 columnas',
    'Analizar las 6 métricas generales',
    'Expandir los detalles por país para más información',
    'Descargar el log TXT usando el botón de descarga',
    'Revisar el log completo en el expander'
]
add_numbered_list(doc, steps_verif)

doc.add_heading('8.4 Interpretación de Resultados', level=2)

doc.add_paragraph('Indicadores de estado en Verificación ERP:')
indicators = [
    '✓ SI (verde): Los registros coinciden perfectamente (diferencia = 0)',
    '✗ NO (rojo): Existe diferencia entre las fuentes',
    'Diferencia positiva (+): SQL Server tiene MÁS registros que Snowflake',
    'Diferencia negativa (-): SQL Server tiene MENOS registros que Snowflake'
]
add_bullet_list(doc, indicators)

doc.add_paragraph()
doc.add_paragraph('Indicadores en Comparación Facturación:')
indicators_comp = [
    'Diferencia = 0: Coincidencia perfecta entre fuentes',
    'Diferencia > 0: Primera fuente tiene MÁS cantidad que segunda',
    'Diferencia < 0: Primera fuente tiene MENOS cantidad que segunda',
    'Porcentaje de coincidencias: % de registros con diferencia exacta = 0'
]
add_bullet_list(doc, indicators_comp)

add_page_break(doc)

# ============================================================================
# 9. INTERPRETACIÓN DE RESULTADOS
# ============================================================================
add_heading_custom(doc, '9. Interpretación de Resultados', 1, (0, 102, 204))

doc.add_heading('9.1 Escenarios Comunes', level=2)

scenarios = [
    ['Escenario', 'Causa Probable', 'Acción Recomendada'],
    ['SQL > Snowflake ERP', 'ETL incompleto o filtros en destino', 'Revisar pipeline ETL, validar filtros'],
    ['SQL < Snowflake ERP', 'Duplicados en Snowflake o datos históricos', 'Verificar MERGE/INSERT, revisar fechas'],
    ['ERP ≠ Sellin (grande)', 'Forecast desactualizado o fuentes diferentes', 'Actualizar forecast, revisar origen Sellin'],
    ['100% coincidencia', 'Pipeline funcionando correctamente', 'Ninguna - Éxito'],
    ['Productos sin EAN', 'Catálogo incompleto en Snowflake', 'Actualizar catálogo de productos']
]
add_table_with_style(doc, scenarios[0], scenarios[1:])

doc.add_heading('9.2 Umbrales de Alerta', level=2)

thresholds = [
    'Diferencia SQL-ERP > 1%: Investigar pipeline ETL',
    'Diferencia SQL-Sellin > 15%: Normal (forecast vs real)',
    'Match SQL-ERP < 95%: Problema crítico en migración',
    'Productos sin EAN > 10%: Actualizar catálogo urgente'
]
add_bullet_list(doc, thresholds)

doc.add_heading('9.3 Análisis del Log', level=2)

doc.add_paragraph('Elementos clave a buscar en los logs:')

log_analysis = [
    'Timestamps: Identificar cuellos de botella (pasos que toman mucho tiempo)',
    'Conteos de registros: Validar que sean consistentes entre pasos',
    'Warnings de mapeo: Productos sin EAN o con mapeo parcial',
    'Errors con traceback: Identificar problemas de conexión o queries',
    'Porcentajes de mapeo: Deben estar en rangos esperados (>85%)',
    'Coincidencias finales: Validar que sean aceptables según umbrales'
]
add_bullet_list(doc, log_analysis)

add_page_break(doc)

# ============================================================================
# 10. LOGGING Y AUDITORÍA
# ============================================================================
add_heading_custom(doc, '10. Logging y Auditoría', 1, (0, 102, 204))

doc.add_heading('10.1 Estructura de Archivos de Log', level=2)

doc.add_paragraph('Comparación Facturación:')
p_comp = doc.add_paragraph()
run_comp = p_comp.add_run('Formato: logs/comparacion_facturacion_YYYYMMDD_HHMMSS.log')
run_comp.font.name = 'Courier New'
run_comp.font.size = Pt(9)
shading_comp = OxmlElement('w:shd')
shading_comp.set(qn('w:fill'), 'F0F0F0')
p_comp._element.get_or_add_pPr().append(shading_comp)

doc.add_paragraph()
doc.add_paragraph('Verificación ERP:')
p_verif = doc.add_paragraph()
run_verif = p_verif.add_run('Formato: logs/verificacion_streamlit_YYYYMMDD_HHMMSS.log')
run_verif.font.name = 'Courier New'
run_verif.font.size = Pt(9)
shading_verif = OxmlElement('w:shd')
shading_verif.set(qn('w:fill'), 'F0F0F0')
p_verif._element.get_or_add_pPr().append(shading_verif)

doc.add_heading('10.2 Contenido de los Logs', level=2)

log_sections = [
    'Header: Separador visual con título del proceso',
    'Configuración: Fechas, países seleccionados, archivo de log',
    'Por cada país:',
    '  - Banner con nombre del país',
    '  - Conexiones (SQL Server, Snowflake)',
    '  - Queries ejecutadas (conteos, estructuras)',
    '  - Mapeos de productos',
    '  - Resumen con métricas',
    'Resumen consolidado: Tabla con todos los países',
    'Totales generales: Suma de todos los países'
]
add_bullet_list(doc, log_sections)

doc.add_heading('10.3 Retención y Gestión', level=2)

retention = [
    'Logs de auditoría: Mantener mínimo 12 meses',
    'Logs de desarrollo/testing: Mantener 30 días',
    'Limpieza automática: No implementada (manual)',
    'Backup: Copiar logs importantes a almacenamiento externo',
    'Nomenclatura: Timestamp en nombre facilita ordenamiento'
]
add_bullet_list(doc, retention)

add_page_break(doc)

# ============================================================================
# 11. REQUISITOS Y DEPENDENCIAS
# ============================================================================
add_heading_custom(doc, '11. Requisitos y Dependencias', 1, (0, 102, 204))

doc.add_heading('11.1 Requisitos de Sistema', level=2)

system_reqs = [
    'Sistema Operativo: Windows (PowerShell scripts)',
    'Python: 3.11 o superior',
    'RAM: Mínimo 4GB, Recomendado 8GB',
    'Disco: 1GB libre para logs y resultados',
    'Red: Acceso a SQL Server y Snowflake'
]
add_bullet_list(doc, system_reqs)

doc.add_heading('11.2 Dependencias Python', level=2)

doc.add_paragraph('Archivo requirements.txt:')

requirements = """streamlit>=1.28.0
pandas>=2.0.0
sqlalchemy>=2.0.0
pyodbc>=4.0.39
snowflake-connector-python>=3.0.0
python-dotenv>=1.0.0
openpyxl>=3.1.0
python-docx>=1.1.0
"""

code_req = doc.add_paragraph()
run_req = code_req.add_run(requirements)
run_req.font.name = 'Courier New'
run_req.font.size = Pt(9)
shading_req = OxmlElement('w:shd')
shading_req.set(qn('w:fill'), 'F0F0F0')
code_req._element.get_or_add_pPr().append(shading_req)

doc.add_heading('11.3 Configuración de Entorno', level=2)

doc.add_paragraph('Archivo .env (NO incluir en git):')

env_example = """SNOWFLAKE_ACCOUNT=tu_cuenta.region
SNOWFLAKE_USER=tu_usuario
SNOWFLAKE_PASSWORD=tu_password
SNOWFLAKE_WAREHOUSE=tu_warehouse
SNOWFLAKE_DATABASE_CHI=DEV_LND
SNOWFLAKE_ROLE=tu_role
"""

code_env = doc.add_paragraph()
run_env = code_env.add_run(env_example)
run_env.font.name = 'Courier New'
run_env.font.size = Pt(9)
shading_env = OxmlElement('w:shd')
shading_env.set(qn('w:fill'), 'F0F0F0')
code_env._element.get_or_add_pPr().append(shading_env)

doc.add_heading('11.4 Drivers Necesarios', level=2)

drivers = [
    'ODBC Driver 17 for SQL Server: Para conexión a SQL Server',
    'Snowflake Connector: Incluido en snowflake-connector-python',
    'Excel Writer: openpyxl para exportación a Excel'
]
add_bullet_list(doc, drivers)

add_page_break(doc)

# ============================================================================
# 12. MANTENIMIENTO Y TROUBLESHOOTING
# ============================================================================
add_heading_custom(doc, '12. Mantenimiento y Troubleshooting', 1, (0, 102, 204))

doc.add_heading('12.1 Problemas Comunes', level=2)

troubleshooting = [
    ['Problema', 'Causa', 'Solución'],
    ['Error de conexión SQL Server', 'Credenciales o red', 'Verificar VPN, credenciales, firewall'],
    ['Error de conexión Snowflake', 'Token expirado o credenciales', 'Renovar .env con credenciales actuales'],
    ['Sellin retorna 0 registros', 'Query usa FECHA en vez de ANIO/MES', 'Verificar versión v2.1.0 de verificar_erp'],
    ['Streamlit caché antiguo', 'Módulos no recargados', 'Ejecutar .\\run_app_clean.ps1'],
    ['MemoryError en datasets grandes', 'RAM insuficiente', 'Reducir rango de fechas o filtrar países'],
    ['Productos sin EAN 100%', 'Catálogo vacío en Snowflake', 'Poblar tabla de catálogo de productos']
]
add_table_with_style(doc, troubleshooting[0], troubleshooting[1:])

doc.add_heading('12.2 Limpieza de Caché', level=2)

doc.add_paragraph('Script run_app_clean.ps1 realiza:')

clean_steps = [
    'Remove-Item de todos los __pycache__',
    'Eliminación de archivos .pyc compilados',
    'Reinicio limpio de Streamlit',
    'Garantiza carga de versiones actualizadas'
]
add_bullet_list(doc, clean_steps)

doc.add_heading('12.3 Actualización de Versiones', level=2)

doc.add_paragraph('Verificar versiones en sidebar de Streamlit:')
p_ver = doc.add_paragraph()
run_ver = p_ver.add_run('🔧 Verificador v2.1.0 | Comparador v2.0.0')
run_ver.font.name = 'Courier New'
run_ver.font.size = Pt(10)
shading_ver = OxmlElement('w:shd')
shading_ver.set(qn('w:fill'), 'F0F0F0')
p_ver._element.get_or_add_pPr().append(shading_ver)

doc.add_paragraph()
doc.add_paragraph('Si las versiones no coinciden:')

version_update = [
    'Ejecutar run_app_clean.ps1',
    'Verificar __version__ en data_extractor.py y verificar_erp_snowflake.py',
    'Reiniciar Streamlit completamente',
    'Si persiste: reiniciar VS Code o terminal'
]
add_numbered_list(doc, version_update)

doc.add_heading('12.4 Logs de Debug', level=2)

doc.add_paragraph('Para troubleshooting profundo:')

debug_tips = [
    'Activar SIEMPRE "Guardar log en archivo"',
    'Revisar timestamps para identificar pasos lentos',
    'Buscar "ERROR" o "WARNING" en el log',
    'Validar queries ejecutadas (aparecen en logs verbose)',
    'Comparar conteos entre pasos consecutivos',
    'Verificar estructuras de tablas (DESCRIBE TABLE en logs)'
]
add_bullet_list(doc, debug_tips)

doc.add_heading('12.5 Contacto y Soporte', level=2)

doc.add_paragraph('Para reportar issues o solicitar mejoras:')
support = [
    'Preparar log completo de la ejecución problemática',
    'Anotar versiones (Verificador y Comparador)',
    'Describir pasos para reproducir el problema',
    'Incluir capturas de pantalla si aplica',
    'Especificar país y rango de fechas usado'
]
add_bullet_list(doc, support)

add_page_break(doc)

# ============================================================================
# APÉNDICES
# ============================================================================
add_heading_custom(doc, 'Apéndice A: Estructura de Tablas', 1, (0, 102, 204))

doc.add_heading('SQL Server (Dynamics ERP)', level=2)
doc.add_paragraph('41 columnas principales:')
sql_cols = [
    'REBATE, ESTADO_DOCUMENTO, ESTADO_ANULADO, TIPO, CONCEPTO',
    'CODIGO, DIRECCION, SERIE, CORRELATIVO, MARCA',
    'CODIGO_PRODUCTO, NOMBRE_PRODUCTO, CATEGORIA',
    'NUMERO_CLIENTE, NOMBRE_CLIENTE, CLASE_CLIENTE',
    'FECHA_DOCUMENTO, FECHA_ENTREGA',
    'CUENTA_COSTO_VENTAS, CUENTA_VENTAS, CUENTA_DESCUENTO',
    'CANTIDAD, PRECIO_TOTAL_ORIG, PRECIO_TOTAL_FUNC, COSTO_TOTAL',
    '... (ver logs para lista completa)'
]
add_bullet_list(doc, sql_cols)

doc.add_heading('Snowflake ERP', level=2)
doc.add_paragraph('32 columnas principales (nombres ligeramente diferentes):')
snow_erp_cols = [
    'REBATE, REBATE_FACT, ESTADO_DOCUMENTO, ESTADO_ANULADO',
    'ID_CODIGO (vs CODIGO), DIRECION (vs DIRECCION), CORELATIVO (vs CORRELATIVO)',
    'DESC_NOMBRE_PRODUCTO, FEC_FECHA_DOCUMENTO',
    'ID_CANTIDAD (vs CANTIDAD)',
    'EAN (agregado por ETL)'
]
add_bullet_list(doc, snow_erp_cols)

doc.add_heading('Snowflake Sellin (Base_Sellin_Fcst_*)', level=2)
doc.add_paragraph('Estructura simplificada:')
snow_sellin_cols = [
    'ANIO (int): Año del forecast',
    'NUM_MES (int): Mes del forecast (1-12)',
    'EAN: Código de producto',
    'DESCRIPCION: Nombre del producto',
    'CANTIDAD: Cantidad proyectada'
]
add_bullet_list(doc, snow_sellin_cols)

doc.add_paragraph()
doc.add_paragraph('⚠️ IMPORTANTE: NO tiene columna FECHA. Filtrar por ANIO y NUM_MES.', style='Intense Quote')

add_page_break(doc)

add_heading_custom(doc, 'Apéndice B: Diagrama de Mapeo de EAN', 1, (0, 102, 204))

mapping_diagram = """
┌──────────────────────────────────────────────────────────────────────────┐
│                    PROCESO DE MAPEO DE EAN                               │
└──────────────────────────────────────────────────────────────────────────┘

  [Producto sin EAN en SQL Server]
              │
              ▼
  ┌────────────────────────────────────────┐
  │ ¿Existe en catálogo Snowflake país?    │
  │ (JOIN por DESCRIPCION)                 │
  └────────────────────────────────────────┘
        │                    │
        │ SI                 │ NO
        ▼                    ▼
  ┌─────────────┐    ┌──────────────────────────────┐
  │ Usar EAN    │    │ ¿Existe en Snowflake ERP     │
  │ del catálogo│    │  del mismo período?          │
  └─────────────┘    │ (JOIN por DESCRIPCION)       │
                     └──────────────────────────────┘
                           │                │
                           │ SI             │ NO
                           ▼                ▼
                     ┌─────────────┐  ┌─────────────────────────┐
                     │ Usar EAN    │  │ Generar pseudo-EAN:     │
                     │ del ERP     │  │ 9000000000000 +         │
                     └─────────────┘  │ hash(DESCRIPCION) %     │
                                      │ 1000000000000           │
                                      └─────────────────────────┘
                                                │
                                                ▼
                                      ┌─────────────────────────┐
                                      │ EAN único garantizado   │
                                      │ Permite comparación     │
                                      │ entre fuentes           │
                                      └─────────────────────────┘

RESULTADO: Todos los productos tienen EAN (real o pseudo) para comparación
"""

add_ascii_diagram(doc, mapping_diagram)

add_page_break(doc)

# ============================================================================
# FOOTER
# ============================================================================
footer_section = doc.add_paragraph()
footer_section.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer_section.add_run('─' * 80 + '\n').font.color.rgb = RGBColor(128, 128, 128)
footer_section.add_run('Sistema de Comparación y Verificación de Datos\n').font.bold = True
footer_section.add_run(f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}\n').font.size = Pt(9)
footer_section.add_run('Versión: 2.0.0').font.size = Pt(9)

# Guardar documento
output_file = 'Comparativa.docx'
doc.save(output_file)
print(f"✅ Documento generado exitosamente: {output_file}")
print(f"📄 Ubicación: {os.path.abspath(output_file)}")
