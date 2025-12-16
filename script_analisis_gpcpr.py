# script_analisis_gpcpr.py
import pyodbc
import json
import sys

# Configuración de conexión

# 🔒 Reemplaza estos parámetros con tu configuración real
username = "rdgp"
password = "P3muGP@386x"  # ¡sin codificar aquí!
server = r"IBMSQLN1\DynamicsChile"
database = "GPCPR"

SERVER = r"IBMSQLN1\DynamicsChile"          # Ej: 'localhost' o '192.168.1.10'
DATABASE = 'GPCPR'
USERNAME = 'rdgp'
PASSWORD = 'P3muGP@386x'

# Cadena de conexión
conn_str = (
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    f"UID={USERNAME};"
    f"PWD={PASSWORD}"
)

def obtener_metadata(conn):
    cursor = conn.cursor()
    metadata = {}

    # 1. Tablas
    cursor.execute("""
        SELECT TABLE_SCHEMA, TABLE_NAME
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_TYPE = 'BASE TABLE'
        ORDER BY TABLE_SCHEMA, TABLE_NAME
    """)
    metadata['Tables'] = [{"schema": row[0], "name": row[1]} for row in cursor.fetchall()]

    # 2. Vistas
    cursor.execute("""
        SELECT TABLE_SCHEMA, TABLE_NAME
        FROM INFORMATION_SCHEMA.VIEWS
        ORDER BY TABLE_SCHEMA, TABLE_NAME
    """)
    metadata['Views'] = [{"schema": row[0], "name": row[1]} for row in cursor.fetchall()]

    # 3. Sinónimos (SQL Server específico)
    cursor.execute("""
        SELECT name AS synonym_name, base_object_name
        FROM sys.synonyms
        ORDER BY synonym_name
    """)
    metadata['Synonyms'] = [{"name": row[0], "base_object": row[1]} for row in cursor.fetchall()]

    # 4. Programabilidad: Procedimientos, funciones, triggers
    cursor.execute("""
        SELECT 
            o.type_desc AS object_type,
            s.name AS schema_name,
            o.name AS object_name
        FROM sys.objects o
        INNER JOIN sys.schemas s ON o.schema_id = s.schema_id
        WHERE o.type IN ('P', 'FN', 'IF', 'TF', 'TR')  -- Procs, funciones, triggers
        ORDER BY o.type_desc, s.name, o.name
    """)
    programabilidad = {}
    for row in cursor.fetchall():
        obj_type = row[0]
        if obj_type not in programabilidad:
            programabilidad[obj_type] = []
        programabilidad[obj_type].append({"schema": row[1], "name": row[2]})
    metadata['Programmability'] = programabilidad

    # 5. Diagramas de base de datos (solo si existen)
    cursor.execute("""
        SELECT name FROM dbo.sysdiagrams
    """)
    diagrams = cursor.fetchall()
    metadata['Database Diagrams'] = [row[0] for row in diagrams] if diagrams else []

    # 6. Service Broker (estado)
    cursor.execute("SELECT is_broker_enabled FROM sys.databases WHERE name = ?", DATABASE)
    broker_enabled = cursor.fetchone()
    metadata['Service Broker'] = {
        "enabled": bool(broker_enabled[0]) if broker_enabled else False
    }

    # 7. Storage: Archivos de datos y logs
    cursor.execute("""
        SELECT name, type_desc, size*8/1024 AS size_mb
        FROM sys.database_files
    """)
    metadata['Storage'] = [
        {"name": row[0], "type": row[1], "size_mb": row[2]} for row in cursor.fetchall()
    ]

    # 8. Seguridad: Roles, usuarios, permisos (básico)
    cursor.execute("""
        SELECT name, type_desc FROM sys.database_principals
        WHERE type IN ('S', 'U', 'R')  -- SQL user, Windows user, Role
        ORDER BY type_desc, name
    """)
    metadata['Security'] = [
        {"name": row[0], "type": row[1]} for row in cursor.fetchall()
    ]

    return metadata

def main():
    try:
        conn = pyodbc.connect(conn_str)
        print("✅ Conexión exitosa a la base de datos GPCPR.")
        metadata = obtener_metadata(conn)
        conn.close()

        # Guardar en JSON
        with open('GPCPR_metadata.json', 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=4, ensure_ascii=False)

        print("📄 Archivo 'GPCPR_metadata.json' generado con éxito.")
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()