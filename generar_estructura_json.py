# Nombre: generar_estructura_json.py
# Fecha: 22 de octubre de 2025
# Utilidad: Leer un archivo CSV con metadatos de tablas SQL Server (con encabezado)
#           y generar un archivo JSON estructurado con descripciones legibles.
# API/Dependencias: pandas, json
# Descripción:
#   Procesa un CSV generado desde INFORMATION_SCHEMA.COLUMNS y crea un JSON anidado
#   por esquema → tabla → columnas, con descripciones automáticas.

import pandas as pd
import json
import os

# ==============================
# 1. Cargar el archivo CSV (con encabezado)
# ==============================
archivo_csv = "estructura_tablas.csv"

if not os.path.exists(archivo_csv):
    raise FileNotFoundError(f"❌ No se encontró el archivo '{archivo_csv}'")

# Leer con encabezado (primera fila = nombres de columnas)
df = pd.read_csv(
    archivo_csv,
    header=0,  # Usa la primera fila como encabezado
    dtype={
        "TABLE_SCHEMA": str,
        "TABLE_NAME": str,
        "COLUMN_NAME": str,
        "ORDINAL_POSITION": "Int64",
        "DATA_TYPE": str,
        "IS_NULLABLE": str,
        "CHARACTER_MAXIMUM_LENGTH": object,
        "NUMERIC_PRECISION": object,
        "NUMERIC_SCALE": object
    }
)

# Renombrar columnas a nombres simples
df.columns = [
    "esquema",
    "tabla",
    "columna",
    "posición",
    "tipo_datos",
    "permite_nulos",
    "longitud",
    "precisión",
    "escala"
]

# ==============================
# 2. Limpiar y convertir datos
# ==============================
# Convertir "YES"/"NO" a booleano
df["permite_nulos"] = df["permite_nulos"].str.upper() == "YES"

# Convertir columnas numéricas (manejar vacíos como NaN)
for col in ["longitud", "precisión", "escala"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# ==============================
# 3. Funciones de descripción (ajusta según tu negocio)
# ==============================
def generar_descripcion_columna(nombre_columna):
    """Mejora estas descripciones según tu dominio."""
    descripciones = {
        "cListaPrecio": "Código o identificador de la lista de precios",
        "DOCDATE": "Fecha del documento",
        "RVLUDATE": "Fecha de última actualización",
        "RevalPostDate": "Fecha de contabilización de revaluación",
        "RATETPID": "ID del tipo de tasa de cambio",
        "RTCLCMTD": "Método de cálculo de tasa",
        "XCHGRATE": "Tasa de cambio",
        "AUDITTRAIL": "Pista de auditoría",
        "GAINLOSS": "Indicador de ganancia/pérdida",
        "GLCURTRX": "Monto en moneda funcional",
        "GLDSCAVL": "Monto descontado disponible"
    }
    return descripciones.get(nombre_columna, f"Campo '{nombre_columna}'")

def generar_descripcion_tabla(nombre_tabla):
    if nombre_tabla.startswith("MC"):
        return "Tabla de movimientos contables o transacciones"
    elif nombre_tabla.startswith("RM") or nombre_tabla.startswith("$"):
        return "Tabla de maestros, listas o configuraciones"
    elif nombre_tabla.startswith("GL"):
        return "Tabla de contabilidad general"
    else:
        return "Tabla sin clasificación específica"

def generar_descripcion_esquema(nombre_esquema):
    return "Esquema predeterminado de la base de datos" if nombre_esquema == "dbo" else f"Esquema: {nombre_esquema}"

# ==============================
# 4. Construir estructura JSON
# ==============================
estructura = {}

for _, row in df.iterrows():
    esq = row["esquema"]
    tabla = row["tabla"]
    col = row["columna"]
    
    if esq not in estructura:
        estructura[esq] = {
            "descripción": generar_descripcion_esquema(esq),
            "tablas": {}
        }
    
    if tabla not in estructura[esq]["tablas"]:
        estructura[esq]["tablas"][tabla] = {
            "descripción": generar_descripcion_tabla(tabla),
            "columnas": {}
        }
    
    estructura[esq]["tablas"][tabla]["columnas"][col] = {
        "posición": row["posición"],
        "tipo_datos": row["tipo_datos"],
        "permite_nulos": row["permite_nulos"],
        "longitud": row["longitud"] if pd.notna(row["longitud"]) else None,
        "precisión": row["precisión"] if pd.notna(row["precisión"]) else None,
        "escala": row["escala"] if pd.notna(row["escala"]) else None,
        "descripción": generar_descripcion_columna(col)
    }

# ==============================
# 5. Guardar JSON
# ==============================
archivo_json = "estructura_tabla.json"

with open(archivo_json, "w", encoding="utf-8") as f:
    json.dump(estructura, f, ensure_ascii=False, indent=4)

print(f"✅ Archivo generado: {archivo_json}")
print(f"📊 Tablas procesadas: {sum(len(v['tablas']) for v in estructura.values())}")