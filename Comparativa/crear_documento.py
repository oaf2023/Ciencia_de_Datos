"""
Script para crear documento Word con documentación de Verificación ERP con Sellin
"""

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# Crear documento
doc = Document()

# Título principal
titulo = doc.add_heading('Sistema de Comparación y Verificación ERP', 0)
titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER

subtitulo = doc.add_heading('GenommaLab - Actualización Verificación con Sellin', 2)
subtitulo.alignment = WD_ALIGN_PARAGRAPH.CENTER

# Información del documento
doc.add_paragraph('Fecha: 8 de diciembre de 2025')
doc.add_paragraph('Versión: 2.1')
doc.add_paragraph('Estado: Implementado')
doc.add_paragraph()

# Resumen ejecutivo
doc.add_heading('Resumen Ejecutivo', 1)
doc.add_paragraph(
    'Se ha agregado la comparación con las tablas Base_Sellin_Fcst_xxx en el modo de '
    'Verificación ERP, permitiendo una comparación triple entre SQL Server, Snowflake ERP '
    'y Snowflake Sellin. Esta actualización mejora la capacidad de detección de inconsistencias '
    'entre las diferentes fuentes de datos.'
)

# Objetivo
doc.add_heading('Objetivo', 1)
doc.add_paragraph(
    'Incluir la verificación de datos Sellin (datos de sucursales) en el proceso de validación '
    'de integridad ERP, permitiendo detectar diferencias entre:'
)
p1 = doc.add_paragraph('SQL Server → Snowflake ERP')
p1.style = 'List Bullet'
p2 = doc.add_paragraph('SQL Server → Snowflake Sellin')
p2.style = 'List Bullet'
p3 = doc.add_paragraph('Snowflake ERP → Snowflake Sellin')
p3.style = 'List Bullet'

# Funcionalidades implementadas
doc.add_heading('Funcionalidades Implementadas', 1)

funcionalidades = [
    'Comparación triple de registros (SQL Server, Snowflake ERP, Snowflake Sellin)',
    'Cálculo de diferencias cruzadas entre todas las fuentes',
    'Logging detallado con timestamps y estructura clara',
    'Descarga de logs desde interfaz Streamlit',
    'Visualización de diferencias por país en tabs separados',
    'Métricas generales consolidadas (6 métricas principales)',
    'Estados de match independientes (SQL-ERP y SQL-Sellin)',
    'Tabla de resultados con 8 columnas informativas'
]

for func in funcionalidades:
    p = doc.add_paragraph(func)
    p.style = 'List Bullet'

# Tablas Sellin por país
doc.add_heading('Tablas Sellin por País', 1)
doc.add_paragraph('Las siguientes tablas de Snowflake son utilizadas para la verificación:')

table = doc.add_table(rows=5, cols=3)
table.style = 'Light Grid Accent 1'

# Encabezados
hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'País'
hdr_cells[1].text = 'Tabla Snowflake'
hdr_cells[2].text = 'Schema'

# Datos
paises_data = [
    ('CHILE', 'Base_Sellin_Fcst_Chile', '_SQL_CHI'),
    ('PERU', 'Base_Sellin_Fcst_Peru', '_SQL_CHI'),
    ('COLOMBIA', 'Base_Sellin_Fcst_Colombia', '_SQL_CHI'),
    ('ECUADOR', 'Base_Sellin_Fcst_Ecuador', '_SQL_CHI')
]

for i, (pais, tabla, schema) in enumerate(paises_data, 1):
    row_cells = table.rows[i].cells
    row_cells[0].text = pais
    row_cells[1].text = tabla
    row_cells[2].text = schema

# Métricas de verificación
doc.add_heading('Métricas de Verificación', 1)

metricas = [
    ('Total SQL Server', 'Registros extraídos del servidor SQL con query completo (6 CTEs, 37 columnas)'),
    ('Total Snowflake ERP', 'Registros en tablas FACTURACION_xxx procesadas en Snowflake'),
    ('Total Snowflake Sellin', 'Registros en tablas Base_Sellin_Fcst_xxx (datos sucursales)'),
    ('Diferencia SQL-ERP', 'Discrepancia entre SQL Server y Snowflake ERP (valores negativos indican más registros en Snowflake)'),
    ('Diferencia SQL-Sellin', 'Discrepancia entre SQL Server y Snowflake Sellin'),
    ('Diferencia ERP-Sellin', 'Discrepancia directa entre Snowflake ERP y Sellin'),
    ('Países Match 100%', 'Cantidad de países con match perfecto en ambas comparaciones (SQL-ERP y SQL-Sellin)')
]

for metrica, descripcion in metricas:
    p = doc.add_paragraph()
    p.add_run(f'{metrica}: ').bold = True
    p.add_run(descripcion)

# Uso desde Streamlit
doc.add_heading('Uso desde Streamlit', 1)
doc.add_paragraph('Pasos para ejecutar la verificación desde la aplicación web:')

pasos = [
    'Abrir aplicación: http://localhost:8504',
    'Seleccionar modo: "🔍 Verificación ERP" en el panel izquierdo',
    'Configurar fechas de inicio y fin',
    'Seleccionar países a verificar (CHILE, PERU, COLOMBIA, ECUADOR)',
    'Activar opciones: "Modo verbose (detallado)" y "Guardar log en archivo"',
    'Click en "🔍 Ejecutar Verificación"',
    'Revisar resultados en tabla consolidada (8 columnas)',
    'Analizar métricas generales (6 indicadores principales)',
    'Explorar detalles por país en tabs separados',
    'Descargar log desde el expander "Ver Log Completo"'
]

for i, paso in enumerate(pasos, 1):
    doc.add_paragraph(f'{i}. {paso}', style='List Number')

# Estructura de resultados
doc.add_heading('Estructura de Resultados', 1)

doc.add_heading('Tabla Consolidada (8 columnas)', 2)
columnas_tabla = [
    'País',
    'SQL Server (registros)',
    'Snowflake ERP (registros)',
    'Snowflake Sellin (registros)',
    'Dif SQL-ERP',
    'Dif SQL-Sellin',
    'Match SQL-ERP (✓ SI / ✗ NO)',
    'Match SQL-Sellin (✓ SI / ✗ NO)',
    'Estado (✅ OK / ❌ ERROR)'
]

for col in columnas_tabla:
    p = doc.add_paragraph(col)
    p.style = 'List Bullet'

doc.add_heading('Detalles por País', 2)
doc.add_paragraph('Cada tab de país muestra:')

detalles = [
    'Primera fila: 3 métricas principales (📊 SQL Server, 📦 Snowflake ERP, 📈 Snowflake Sellin)',
    'Segunda fila: Diferencias (Dif SQL-ERP, Dif SQL-Sellin, Dif ERP-Sellin, Columnas SQL)',
    'Período de consulta con fechas inicio y fin',
    'Estados de match separados (SQL-ERP y SQL-Sellin con colores verde/amarillo)',
    'Expander con muestra de datos SQL Server (primeras 100 filas)'
]

for detalle in detalles:
    p = doc.add_paragraph(detalle)
    p.style = 'List Bullet'

# Ejemplo de salida
doc.add_heading('Ejemplo de Salida (Log)', 1)

ejemplo_log = """
[5] Verificando datos en Snowflake ERP...
    ✓ Snowflake ERP conectado
    Total registros en Snowflake ERP: 4,679
    Diferencia SQL-ERP: 0

[7] Verificando datos en Snowflake Sellin...
    ✓ Snowflake Sellin conectado
    Total registros en Snowflake Sellin: 4,234
    Diferencia SQL-Sellin: -445

[9] RESUMEN CHILE:
    ✓ SQL Server: 4,679 registros
    ✓ Snowflake ERP: 4,679 registros
    ✓ Snowflake Sellin: 4,234 registros
    ✓ Diferencia SQL-ERP: 0
    ✓ Diferencia SQL-Sellin: -445
    ✓ Diferencia ERP-Sellin: -445
    ✓ Match SQL-ERP: SI
    ✓ Match SQL-Sellin: NO
"""

p_log = doc.add_paragraph(ejemplo_log)
p_log.style = 'Intense Quote'

# Interpretación de resultados
doc.add_heading('Interpretación de Resultados', 1)

doc.add_heading('Escenario 1: Match perfecto SQL-ERP, diferencias Sellin', 2)
doc.add_paragraph(
    'SQL Server: 4,679 | Snowflake ERP: 4,679 ✅ | Snowflake Sellin: 4,234 ⚠️'
)
doc.add_paragraph(
    'Interpretación: Datos ERP correctamente sincronizados, pero Sellin tiene datos faltantes '
    'o diferentes. Requiere investigación de datos de sucursales.'
)

doc.add_heading('Escenario 2: Diferencias en todas las fuentes', 2)
doc.add_paragraph(
    'SQL Server: 7,959 | Snowflake ERP: 9,155 ⚠️ | Snowflake Sellin: 7,200 ⚠️'
)
doc.add_paragraph(
    'Interpretación: Inconsistencias generales en múltiples niveles. Requiere investigación '
    'profunda del proceso de pasaje y validación de datos.'
)

doc.add_heading('Escenario 3: Match triple perfecto', 2)
doc.add_paragraph(
    'SQL Server: 4,679 | Snowflake ERP: 4,679 ✅ | Snowflake Sellin: 4,679 ✅'
)
doc.add_paragraph(
    'Interpretación: Integridad de datos completa en todas las fuentes. Sistema funcionando correctamente.'
)

# Archivos modificados
doc.add_heading('Archivos Modificados', 1)

archivos = [
    ('verificar_erp_snowflake.py (613 líneas)', 
     'Backend de verificación con triple comparación. Función verificar_pais() actualizada con queries para ERP y Sellin. Retorno con 6 campos de diferencias.'),
    ('app.py (563 líneas)', 
     'Frontend Streamlit con UI actualizada. Tabla de 8 columnas, 6 métricas generales, detalles por país con 3 fuentes.'),
    ('ACTUALIZACION_VERIFICACION_SELLIN.md', 
     'Documentación técnica completa en Markdown con ejemplos, casos de uso y métricas.')
]

for archivo, descripcion in archivos:
    p = doc.add_paragraph()
    p.add_run(f'{archivo}: ').bold = True
    p.add_run(descripcion)

# Estructura técnica
doc.add_heading('Estructura Técnica', 1)

doc.add_heading('Query Snowflake ERP', 2)
query_erp = """
SELECT COUNT(*) as total
FROM "DEV_LND"."{schema}"."{tabla}"
WHERE FEC_FECHA_DOCUMENTO >= '{fecha_inicio}'
AND FEC_FECHA_DOCUMENTO <= '{fecha_fin}'
"""
p_query_erp = doc.add_paragraph(query_erp)
p_query_erp.style = 'Intense Quote'

doc.add_heading('Query Snowflake Sellin', 2)
query_sellin = """
SELECT COUNT(*) as total
FROM "DEV_LND"."{schema}"."{tabla}"
WHERE FECHA >= '{fecha_inicio}'
AND FECHA <= '{fecha_fin}'
"""
p_query_sellin = doc.add_paragraph(query_sellin)
p_query_sellin.style = 'Intense Quote'

# Próximos pasos
doc.add_heading('Próximos Pasos Sugeridos', 1)

proximos = [
    'Análisis de causas raíz para diferencias detectadas (especialmente PERU, COLOMBIA, ECUADOR)',
    'Implementar alertas automáticas cuando diferencias > umbral definido',
    'Crear dashboard histórico con evolución de diferencias por período',
    'Agregar drill-down por producto para identificar productos problemáticos',
    'Desarrollar proceso de reconciliación automática para casos específicos',
    'Documentar procedimientos de resolución para cada tipo de diferencia'
]

for paso in proximos:
    p = doc.add_paragraph(paso)
    p.style = 'List Bullet'

# Contacto y footer
doc.add_page_break()
doc.add_heading('Información del Sistema', 1)
doc.add_paragraph('Sistema: Comparación y Verificación ERP')
doc.add_paragraph('Cliente: GenommaLab')
doc.add_paragraph('Tecnologías: Python, Streamlit, SQLAlchemy, Snowflake Connector')
doc.add_paragraph('Última actualización: 8 de diciembre de 2025')
doc.add_paragraph()

footer = doc.add_paragraph()
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('Sistema de Comparación y Verificación ERP - GenommaLab © 2025').italic = True

# Guardar documento
doc.save('Documentacion_Verificacion_ERP_Sellin.docx')
print('✅ Documento Word creado exitosamente: Documentacion_Verificacion_ERP_Sellin.docx')
print(f'📁 Ubicación: c:\\Ciencia de Datos\\Comparativa\\Documentacion_Verificacion_ERP_Sellin.docx')
