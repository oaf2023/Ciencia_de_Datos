#!/usr/bin/env python3
# Nombre:        app_gobierno_datos.py
# Fecha:         04/11/2025
# Autor:         OAF
# Utilidad:      Aplicación Streamlit para gestionar la tabla campos_chile (SQLite)
#                alineada con Doc GL 0001-25: visualizar, crear, editar.
# Requiere:      campos.db (con tabla campos_chile creada), streamlit, pandas

import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
import os

# Configuración
DB_PATH = "campos.db"
CATEGORIAS_GL0001_25 = [
    "nombre_tecnico", "nombre_funcional", "definicion", "tipo_dato", "dominio_valores",
    "origen", "transformacion", "destino", "dueno", "data_steward", "usuarios_autorizados",
    "sensibilidad", "reglas_negocio_asociadas", "calidad_del_campo", "lineage",
    "historial_de_cambios", "numero_del_campo", "nombre_de_la_tabla_o_base_de_datos",
    "criticidad", "replicas_del_campo_en_otros_sistemas", "formacion_de_otros_campos",
    "formato_de_salida_en_informes_y_visualizaciones"
]

CAMPOS_ADICIONALES = [
    "tabla_fuente", "secuencia_global", "lo_consume", "actua_en_api", "pais", "titulo_documento"
]

TODOS_CAMPOS = CATEGORIAS_GL0001_25 + CAMPOS_ADICIONALES

# Inicialización de estado
if "mensaje" not in st.session_state:
    st.session_state.mensaje = ""

def conectar_db():
    if not os.path.exists(DB_PATH):
        st.error("❌ Base de datos 'campos.db' no encontrada.")
        st.stop()
    return sqlite3.connect(DB_PATH)

def obtener_ultima_secuencia(conn):
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(MAX(secuencia_global), 0) FROM campos_chile")
    return cur.fetchone()[0]

def cargar_datos():
    conn = conectar_db()
    df = pd.read_sql_query("SELECT * FROM campos_chile ORDER BY secuencia_global", conn)
    conn.close()
    return df

def guardar_registro(conn, datos, es_nuevo=False):
    now = datetime.now().isoformat()
    cur = conn.cursor()
    if es_nuevo:
        # Insertar con fecha_creacion inmutable
        campos = TODOS_CAMPOS + ["fecha_creacion", "fecha_actualizacion"]
        placeholders = ", ".join(["?" for _ in campos])
        query = f"INSERT INTO campos_chile ({', '.join(campos)}) VALUES ({placeholders})"
        valores = [datos.get(c, "") for c in TODOS_CAMPOS] + [now, now]
    else:
        # Actualizar (sin tocar fecha_creacion)
        sets = ", ".join([f"{c} = ?" for c in TODOS_CAMPOS])
        query = f"""
            UPDATE campos_chile SET {sets}, fecha_actualizacion = ?
            WHERE id = ?
        """
        valores = [datos.get(c, "") for c in TODOS_CAMPOS] + [now, datos["id"]]
    cur.execute(query, valores)
    conn.commit()

def formulario_registro(datos_iniciales=None, es_nuevo=False):
    st.subheader("📝 Formulario de Registro – Doc GL 0001-25")
    
    # Sección: Metadatos de gobernanza
    col1, col2 = st.columns(2)
    with col1:
        pais = st.text_input("País", value=datos_iniciales.get("pais", "") if datos_iniciales else "")
        tabla_fuente = st.text_input("Tabla Fuente", value=datos_iniciales.get("tabla_fuente", "") if datos_iniciales else "")
    with col2:
        titulo_doc = st.text_input("Título del Documento", value=datos_iniciales.get("titulo_documento", "") if datos_iniciales else "")
        sec_global = st.number_input("Secuencia Global", min_value=1, value=datos_iniciales.get("secuencia_global", 1) if datos_iniciales else 1, disabled=not es_nuevo)

    # Sección: Campos del estándar GL 0001-25 (agrupados para usabilidad)
    st.markdown("### 📚 Categorías del Estándar GL 0001-25")
    
    categorias = {
        "Identificación": ["nombre_tecnico", "nombre_funcional", "numero_del_campo", "nombre_de_la_tabla_o_base_de_datos"],
        "Definición y Tipo": ["definicion", "tipo_dato", "dominio_valores"],
        "Origen y Flujo": ["origen", "transformacion", "destino", "lineage"],
        "Gobernanza": ["dueno", "data_steward", "usuarios_autorizados", "pais", "titulo_documento"],
        "Sensibilidad y Calidad": ["sensibilidad", "criticidad", "calidad_del_campo", "reglas_negocio_asociadas"],
        "Relaciones": ["replicas_del_campo_en_otros_sistemas", "formacion_de_otros_campos"],
        "Presentación": ["formato_de_salida_en_informes_y_visualizaciones"],
        "Historial": ["historial_de_cambios"]
    }

    datos = {"id": datos_iniciales["id"] if datos_iniciales else None}
    for seccion, campos in categorias.items():
        with st.expander(seccion, expanded=False):
            for c in campos:
                if c in ["pais", "titulo_documento", "tabla_fuente", "secuencia_global"]:
                    continue  # ya se pidió arriba
                valor_default = datos_iniciales.get(c, "") if datos_iniciales else ""
                if c == "secuencia_global":
                    datos[c] = sec_global
                else:
                    datos[c] = st.text_area(c.replace("_", " ").title(), value=valor_default, height=60)
    
    # Campos adicionales
    st.markdown("### ➕ Campos Adicionales")
    col3, col4 = st.columns(2)
    with col3:
        datos["lo_consume"] = st.text_input("Lo consume", value=datos_iniciales.get("lo_consume", "") if datos_iniciales else "")
    with col4:
        datos["actua_en_api"] = st.text_input("Actúa en API", value=datos_iniciales.get("actua_en_api", "") if datos_iniciales else "")

    # Metadatos de gobernanza completos
    datos["pais"] = pais
    datos["titulo_documento"] = titulo_doc
    datos["tabla_fuente"] = tabla_fuente
    datos["secuencia_global"] = sec_global

    return datos

# === Interfaz principal ===
st.set_page_config(page_title="Gobierno de Datos – Doc GL 0001-25", layout="wide")
st.title("🛡️ Aplicación de Gobierno de Datos")
st.markdown("Gestión de la tabla `campos_chile` según estándar **Doc GL 0001-25**")

# Cargar datos
df = cargar_datos()
st.sidebar.metric("Total de Campos", len(df))

# Filtros
st.sidebar.subheader("🔍 Filtros")
filtro_tabla = st.sidebar.text_input("Filtrar por Tabla Fuente")
filtro_pais = st.sidebar.text_input("Filtrar por País")
filtro_tecnico = st.sidebar.text_input("Filtrar por Nombre Técnico")

df_filtrado = df.copy()
if filtro_tabla:
    df_filtrado = df_filtrado[df_filtrado["tabla_fuente"].str.contains(filtro_tabla, case=False, na=False)]
if filtro_pais:
    df_filtrado = df_filtrado[df_filtrado["pais"].str.contains(filtro_pais, case=False, na=False)]
if filtro_tecnico:
    df_filtrado = df_filtrado[df_filtrado["nombre_tecnico"].str.contains(filtro_tecnico, case=False, na=False)]

# Mostrar tabla
st.dataframe(df_filtrado[["secuencia_global", "tabla_fuente", "nombre_tecnico", "nombre_funcional", "pais"]], use_container_width=True)

# Botones de acción
accion = st.radio("Selecciona una acción", ["Agregar nuevo campo", "Editar campo existente"], horizontal=True)

if accion == "Agregar nuevo campo":
    conn = conectar_db()
    ultima_sec = obtener_ultima_secuencia(conn) + 1
    conn.close()
    datos_form = formulario_registro(es_nuevo=True)
    if st.button("✅ Guardar Nuevo Campo"):
        if not datos_form.get("nombre_tecnico") or not datos_form.get("tabla_fuente"):
            st.error("❌ Los campos 'Nombre Técnico' y 'Tabla Fuente' son obligatorios.")
        else:
            try:
                conn = conectar_db()
                guardar_registro(conn, datos_form, es_nuevo=True)
                conn.close()
                st.success("🎉 Campo agregado exitosamente.")
                st.rerun()
            except Exception as e:
                st.error(f"❌ Error al guardar: {e}")

elif accion == "Editar campo existente":
    if df_filtrado.empty:
        st.warning("No hay registros para editar. Cambia los filtros.")
    else:
        id_seleccionado = st.selectbox("Selecciona un campo para editar (ID)", df_filtrado["id"].tolist())
        registro = df[df["id"] == id_seleccionado].iloc[0].to_dict()
        datos_form = formulario_registro(datos_iniciales=registro, es_nuevo=False)
        if st.button("🔄 Actualizar Campo"):
            try:
                conn = conectar_db()
                guardar_registro(conn, datos_form, es_nuevo=False)
                conn.close()
                st.success("✅ Campo actualizado.")
                st.rerun()
            except Exception as e:
                st.error(f"❌ Error al actualizar: {e}")

# Mensaje de estado
if st.session_state.mensaje:
    st.info(st.session_state.mensaje)