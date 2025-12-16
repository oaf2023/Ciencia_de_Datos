#!/usr/bin/env python3
# Nombre:        crear_tabla_campos_chile_alineada_gl0001_25.py
# Fecha:         04/11/2025
# Autor:         OAF
# Utilidad:      Crea la tabla 'campos_chile' en SQLite con estructura fiel a Doc GL 0001-25
#                + campos solicitados: secuencia_global, tabla_fuente, lo_consume, actua_en_api,
#                fecha_creacion, fecha_actualizacion, pais, titulo_documento.

import sqlite3
import os

def crear_tabla():
    db_path = "campos.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Eliminar tabla si ya existe (opcional para desarrollo)
    # cursor.execute("DROP TABLE IF EXISTS campos_chile")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS campos_chile (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        -- Campos de Doc GL 0001-25 (24 categorías)
        nombre_tecnico TEXT NOT NULL,
        nombre_funcional TEXT,
        definicion TEXT,
        tipo_dato TEXT,
        dominio_valores TEXT,
        origen TEXT,
        transformacion TEXT,
        destino TEXT,
        dueno TEXT,                    -- Dueño (Data Owner)
        data_steward TEXT,
        usuarios_autorizados TEXT,
        sensibilidad TEXT,
        reglas_negocio_asociadas TEXT,
        calidad_del_campo TEXT,
        lineage TEXT,
        historial_de_cambios TEXT,
        numero_del_campo TEXT,         -- Ej: F001
        nombre_de_la_tabla_o_base_de_datos TEXT,
        criticidad TEXT,
        replicas_del_campo_en_otros_sistemas TEXT,
        formacion_de_otros_campos TEXT,
        formato_de_salida_en_informes_y_visualizaciones TEXT,

        -- Campos adicionales solicitados
        tabla_fuente TEXT NOT NULL,    -- tabla de origen real
        secuencia_global INTEGER NOT NULL UNIQUE,
        lo_consume TEXT,
        actua_en_api TEXT,

        -- Metadatos de gobernanza
        pais TEXT NOT NULL,
        titulo_documento TEXT,

        -- Fechas de historial
        fecha_creacion TEXT NOT NULL,
        fecha_actualizacion TEXT NOT NULL,
        fecha_carga TEXT DEFAULT (datetime('now'))
    );
    """)

    conn.commit()
    conn.close()
    print("✅ Tabla 'campos_chile' creada en SQLite, alineada con Doc GL 0001-25 + campos solicitados.")


if __name__ == "__main__":
    crear_tabla()