# analizar_vistas.py
import pyodbc
import json
import sys

# === Configuración de conexión ===
SERVER = r"IBMSQLN1\DynamicsChile"          # Ej: 'localhost' o '192.168.1.10'
DATABASE = 'GPCPR'
USERNAME = 'rdgp'
PASSWORD = 'P3muGP@386x'

conn_str = (
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    f"UID={USERNAME};"
    f"PWD={PASSWORD}"
)

def obtener_vistas_con_columnas(conn):
    cursor = conn.cursor()

    # Paso 1: Obtener todas las vistas (schema + nombre)
    cursor.execute("""
        SELECT s.name AS schema_name, v.name AS view_name
        FROM sys.views v
        INNER JOIN sys.schemas s ON v.schema_id = s.schema_id
        ORDER BY s.name, v.name
    """)
    vistas = cursor.fetchall()

    resultado = []

    for schema, view in vistas:
        print(f"🔍 Analizando vista: {schema}.{view}")

        # Paso 2: Obtener columnas de cada vista
        cursor.execute("""
            SELECT
                c.name AS column_name,
                t.name AS data_type,
                c.max_length,
                c.precision,
                c.scale,
                c.is_nullable
            FROM sys.columns c
            INNER JOIN sys.types t ON c.user_type_id = t.user_type_id
            INNER JOIN sys.views v ON c.object_id = v.object_id
            INNER JOIN sys.schemas s ON v.schema_id = s.schema_id
            WHERE s.name = ? AND v.name = ?
            ORDER BY c.column_id
        """, schema, view)

        columnas = []
        for col in cursor.fetchall():
            col_info = {
                "nombre": col.column_name,
                "tipo": col.data_type,
                "longitud": col.max_length if col.data_type in ('char', 'varchar', 'nchar', 'nvarchar', 'binary', 'varbinary') else None,
                "precision": col.precision if col.data_type in ('decimal', 'numeric', 'float', 'real') else None,
                "escala": col.scale if col.data_type in ('decimal', 'numeric') else None,
                "permite_nulos": bool(col.is_nullable)
            }
            # Eliminar claves con valor None para limpieza
            col_info = {k: v for k, v in col_info.items() if v is not None}
            columnas.append(col_info)

        resultado.append({
            "esquema": schema,
            "vista": view,
            "columnas": columnas
        })

    return resultado

def main():
    try:
        conn = pyodbc.connect(conn_str)
        print("✅ Conexión exitosa a GPCPR.")
        vistas_con_columnas = obtener_vistas_con_columnas(conn)
        conn.close()

        # Guardar en JSON
        with open('vistas_chile.json', 'w', encoding='utf-8') as f:
            json.dump(vistas_con_columnas, f, indent=4, ensure_ascii=False)

        print(f"📄 Archivo 'vistas_chile.json' generado con {len(vistas_con_columnas)} vistas.")
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()