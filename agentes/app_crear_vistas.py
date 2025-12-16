# app_crear_vistas.py
import streamlit as st
import pyodbc
import re
import json
import os
from datetime import datetime

# === Configuración de conexión ===
SERVER = r"IBMSQLN1\DynamicsChile"          # Ej: 'localhost' o '192.168.1.10'
DATABASE = 'GPCPR'
USERNAME = 'rdgp'
PASSWORD = 'P3muGP@386x'

# Archivo de auditoría
HISTORIAL_FILE = 'historial_vistas.json'

# Cargar historial existente o iniciar vacío
if os.path.exists(HISTORIAL_FILE):
    with open(HISTORIAL_FILE, 'r', encoding='utf-8') as f:
        historial = json.load(f)
else:
    historial = []

# === Funciones ===

def validar_nombre_vista(nombre):
    """
    Valida que el nombre de la vista:
    - Comience con letra
    - Contenga solo letras, números y guión bajo
    - Longitud entre 3 y 128 caracteres
    """
    if not re.match(r'^[A-Za-z][A-Za-z0-9_]{2,127}$', nombre):
        return False
    return True

def generar_sql_vista(nombre_vista, pais=None, año=None, mes=None):
    where_parts = []
    if pais:
        where_parts.append(f"c.Pais = '{pais}'")
    if año:
        where_parts.append(f"YEAR(v.Fecha) = {int(año)}")
    if mes:
        where_parts.append(f"MONTH(v.Fecha) = {int(mes)}")

    where_clause = " WHERE " + " AND ".join(where_parts) if where_parts else ""

    sql = f"""
CREATE OR ALTER VIEW dbo.{nombre_vista} AS
SELECT
    v.Fecha,
    c.Nombre AS Cliente,
    p.Nombre AS Producto,
    v.Cantidad,
    v.PrecioUnitario,
    v.Cantidad * v.PrecioUnitario AS TotalLinea
FROM Ventas v
JOIN Clientes c ON v.ClienteID = c.ID
JOIN Productos p ON v.ProductoID = p.ID
{where_clause};
"""
    return sql.strip()

def ejecutar_sql(sql):
    try:
        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={SERVER};"
            f"DATABASE={DATABASE};"
            f"UID={USERNAME};"
            f"PWD={PASSWORD}"
        )
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        cursor.execute(sql)
        conn.commit()
        conn.close()
        return True, ""
    except Exception as e:
        return False, str(e)

def guardar_en_historial(nombre_vista, descripcion, sql, exito=True, error=""):
    registro = {
        "timestamp": datetime.now().isoformat(),
        "nombre_vista": nombre_vista,
        "descripcion": descripcion,
        "sql": sql,
        "exito": exito,
        "error": error
    }
    historial.append(registro)
    with open(HISTORIAL_FILE, 'w', encoding='utf-8') as f:
        json.dump(historial, f, indent=4, ensure_ascii=False)

# === Interfaz de Streamlit ===

st.set_page_config(page_title="🧪 Agente Creador de Vistas - GPCPR", layout="wide")
st.title("🧪 Agente Creador de Vistas SQL")
st.markdown("Describe la vista que deseas crear. El sistema generará y ejecutará el `CREATE VIEW` de forma segura.")

# Entrada de usuario
st.subheader("1. Describe tu vista")
descripcion = st.text_input(
    "Ej: 'ventas en Chile del año 2024'",
    placeholder="Ej: ventas mensuales de productos en Argentina en 2025"
)

with st.expander("🔍 Parámetros avanzados (opcional)"):
    col1, col2, col3 = st.columns(3)
    with col1:
        pais_manual = st.selectbox("País", ["", "Chile", "Argentina", "Perú", "Colombia", "México"])
    with col2:
        año_manual = st.number_input(
            "Año",
            min_value=2000,
            max_value=2030,
            value=None,
            placeholder="Ej: 2025",
            help="Deja vacío para no filtrar por año"
        )
    with col3:
        mes_manual = st.number_input(
            "Mes (1-12)",
            min_value=1,
            max_value=12,
            value=None,
            placeholder="Ej: 3",
            help="Deja vacío para no filtrar por mes"
        )
# Sugerir nombre de vista
nombre_sugerido = "VW_MiVista"
if descripcion:
    # Sanitizar descripción para nombre
    nombre_sugerido = "VW_" + re.sub(r'[^A-Za-z0-9]', '_', descripcion.lower())[:50]
    nombre_sugerido = re.sub(r'_+', '_', nombre_sugerido).rstrip('_')

st.subheader("2. Nombre de la vista")
nombre_vista = st.text_input("Nombre de la vista (dbo.schema)", value=nombre_sugerido)

# Validación
if nombre_vista and not validar_nombre_vista(nombre_vista):
    st.error("❌ El nombre de la vista debe comenzar con una letra y contener solo letras, números y guiones bajos (3-128 caracteres).")

# Generar SQL
pais = pais_manual or ("Chile" if "chile" in descripcion.lower() else None)
año = año_manual if año_manual != 0 else None
mes = mes_manual if mes_manual != 0 else None

sql_generado = ""
if nombre_vista and validar_nombre_vista(nombre_vista):
    sql_generado = generar_sql_vista(nombre_vista, pais, año, mes)
    st.subheader("3. SQL generado")
    st.code(sql_generado, language="sql")

# Botón para crear
st.subheader("4. Crear vista")
if st.button("✅ Crear vista en GPCPR", disabled=not (sql_generado and validar_nombre_vista(nombre_vista))):
    with st.spinner("Ejecutando..."):
        exito, error = ejecutar_sql(sql_generado)
        if exito:
            st.success(f"✅ ¡Vista '{nombre_vista}' creada con éxito!")
            guardar_en_historial(nombre_vista, descripcion, sql_generado, exito=True)
        else:
            st.error(f"❌ Error al crear la vista: {error}")
            guardar_en_historial(nombre_vista, descripcion, sql_generado, exito=False, error=error)

# Mostrar historial
st.subheader("5. Historial de vistas creadas")
if historial:
    for reg in reversed(historial[-10:]):  # Últimas 10
        color = "🟢" if reg["exito"] else "🔴"
        st.markdown(f"{color} **{reg['nombre_vista']}** - {reg['timestamp'][:19]} - {reg['descripcion']}")
else:
    st.info("No hay vistas creadas aún.")