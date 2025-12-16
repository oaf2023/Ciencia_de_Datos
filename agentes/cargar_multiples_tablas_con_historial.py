#!/usr/bin/env python3
# Nombre:        cargar_campos_gl0001_25_sqlite.py
# Fecha:         04/11/2025
# Autor:         OAF
# Utilidad:      Carga documentación de campos en SQLite (campos.db) alineada con Doc GL 0001-25.
# Requiere:      campos.db (creado con script previo) + tablas.csv

import os
import csv
import re
import argparse
import sqlite3
from datetime import datetime


def conectar_sqlite():
    if not os.path.exists("campos.db"):
        raise FileNotFoundError("Base de datos 'campos.db' no encontrada.")
    return sqlite3.connect("campos.db")


def obtener_ultima_secuencia(conn):
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(MAX(secuencia_global), 0) FROM campos_chile")
    return cur.fetchone()[0]


def simular_metadatos_y_comentarios(nombre_tabla):
    """
    Simula los 24 campos del estándar GL 0001-25 + extras.
    En producción, reemplazar por lectura real de metadatos.
    """
    metadatos = []

    if nombre_tabla == "clientes":
        campos = [
            {"name": "cliente_id", "type": "INTEGER", "def": "Identificador único del cliente"},
            {"name": "cliente_nombre", "type": "VARCHAR(255)", "def": "Nombre completo del cliente"},
            {"name": "cliente_edad", "type": "INTEGER", "def": "Edad en años cumplidos"},
            {"name": "cliente_email", "type": "VARCHAR(255)", "def": "Correo electrónico del cliente – PII GDPR"}
        ]
    elif nombre_tabla == "ventas":
        campos = [
            {"name": "venta_id", "type": "INTEGER", "def": "Identificador único de la venta"},
            {"name": "cliente_id", "type": "INTEGER", "def": "Relación con tabla clientes"},
            {"name": "monto_pedido", "type": "DECIMAL(10,2)", "def": "Monto total antes de impuestos"},
            {"name": "fecha_registro", "type": "DATE", "def": "Fecha en que se registró la venta"}
        ]
    else:
        campos = [
            {"name": f"{nombre_tabla}_id", "type": "INTEGER", "def": "Identificador único"},
            {"name": f"{nombre_tabla}_descripcion", "type": "VARCHAR(255)", "def": "Descripción del registro"},
            {"name": f"{nombre_tabla}_activo", "type": "BOOLEAN", "def": "Indica si el registro está activo"}
        ]

    for c in campos:
        metadatos.append({
            "nombre_tecnico": c["name"],
            "tipo_dato": c["type"],
            "definicion": c["def"],
            "dominio_valores": "Sin validar (revisar con steward)",
            "origen": f"Tabla {nombre_tabla} (simulada)",
            "transformacion": "No aplica (campo fuente)",
            "destino": "Documentar en catálogo de datos",
            "dueno": "Definir – Comité de Gobierno de Datos",
            "data_steward": "Analista de Datos",
            "usuarios_autorizados": "Roles definidos por política de acceso",
            "sensibilidad": "Alta – PII (GDPR/LGPD)" if "email" in c["name"] else "Baja – No sensible",
            "reglas_negocio_asociadas": "Por definir",
            "calidad_del_campo": "Completitud: ?%, Exactitud: ?%",
            "lineage": f"{nombre_tabla} → Consumo directo",
            "historial_de_cambios": "Sin registro (implementar control de versiones)",
            "numero_del_campo": "",  # se llena después
            "nombre_de_la_tabla_o_base_de_datos": nombre_tabla,
            "criticidad": "Alta" if "id" in c["name"] or "monto" in c["name"] else "Media",
            "replicas_del_campo_en_otros_sistemas": "No documentado",
            "formacion_de_otros_campos": "No documentado",
            "formato_de_salida_en_informes_y_visualizaciones": "Según tipo de dato"
        })
    return metadatos


def inferir_nombre_funcional(nombre_tecnico):
    return re.sub(r"_", " ", nombre_tecnico).title()


def upsert_campo(conn, valores):
    cur = conn.cursor()
    # Verificar existencia
    cur.execute("""
        SELECT fecha_creacion FROM campos_chile
        WHERE nombre_tecnico = ? AND tabla_fuente = ? AND pais = ?
    """, (valores["nombre_tecnico"], valores["tabla_fuente"], valores["pais"]))

    row = cur.fetchone()
    now = datetime.now().isoformat()

    if row:
        # Actualizar (sin tocar fecha_creacion)
        cur.execute("""
            UPDATE campos_chile SET
                nombre_funcional = ?,
                definicion = ?,
                tipo_dato = ?,
                dominio_valores = ?,
                origen = ?,
                transformacion = ?,
                destino = ?,
                dueno = ?,
                data_steward = ?,
                usuarios_autorizados = ?,
                sensibilidad = ?,
                reglas_negocio_asociadas = ?,
                calidad_del_campo = ?,
                lineage = ?,
                historial_de_cambios = ?,
                numero_del_campo = ?,
                nombre_de_la_tabla_o_base_de_datos = ?,
                criticidad = ?,
                replicas_del_campo_en_otros_sistemas = ?,
                formacion_de_otros_campos = ?,
                formato_de_salida_en_informes_y_visualizaciones = ?,
                lo_consume = ?,
                actua_en_api = ?,
                titulo_documento = ?,
                fecha_actualizacion = ?
            WHERE nombre_tecnico = ? AND tabla_fuente = ? AND pais = ?
        """, (
            valores["nombre_funcional"],
            valores["definicion"],
            valores["tipo_dato"],
            valores["dominio_valores"],
            valores["origen"],
            valores["transformacion"],
            valores["destino"],
            valores["dueno"],
            valores["data_steward"],
            valores["usuarios_autorizados"],
            valores["sensibilidad"],
            valores["reglas_negocio_asociadas"],
            valores["calidad_del_campo"],
            valores["lineage"],
            valores["historial_de_cambios"],
            valores["numero_del_campo"],
            valores["nombre_de_la_tabla_o_base_de_datos"],
            valores["criticidad"],
            valores["replicas_del_campo_en_otros_sistemas"],
            valores["formacion_de_otros_campos"],
            valores["formato_de_salida_en_informes_y_visualizaciones"],
            valores["lo_consume"],
            valores["actua_en_api"],
            valores["titulo_documento"],
            now,
            valores["nombre_tecnico"],
            valores["tabla_fuente"],
            valores["pais"]
        ))
    else:
        # Insertar nuevo
        cur.execute("""
            INSERT INTO campos_chile (
                nombre_tecnico, nombre_funcional, definicion, tipo_dato, dominio_valores,
                origen, transformacion, destino, dueno, data_steward, usuarios_autorizados,
                sensibilidad, reglas_negocio_asociadas, calidad_del_campo, lineage,
                historial_de_cambios, numero_del_campo, nombre_de_la_tabla_o_base_de_datos,
                criticidad, replicas_del_campo_en_otros_sistemas, formacion_de_otros_campos,
                formato_de_salida_en_informes_y_visualizaciones, tabla_fuente, secuencia_global,
                lo_consume, actua_en_api, pais, titulo_documento,
                fecha_creacion, fecha_actualizacion
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            valores["nombre_tecnico"],
            valores["nombre_funcional"],
            valores["definicion"],
            valores["tipo_dato"],
            valores["dominio_valores"],
            valores["origen"],
            valores["transformacion"],
            valores["destino"],
            valores["dueno"],
            valores["data_steward"],
            valores["usuarios_autorizados"],
            valores["sensibilidad"],
            valores["reglas_negocio_asociadas"],
            valores["calidad_del_campo"],
            valores["lineage"],
            valores["historial_de_cambios"],
            valores["numero_del_campo"],
            valores["nombre_de_la_tabla_o_base_de_datos"],
            valores["criticidad"],
            valores["replicas_del_campo_en_otros_sistemas"],
            valores["formacion_de_otros_campos"],
            valores["formato_de_salida_en_informes_y_visualizaciones"],
            valores["tabla_fuente"],
            valores["secuencia_global"],
            valores["lo_consume"],
            valores["actua_en_api"],
            valores["pais"],
            valores["titulo_documento"],
            now,
            now
        ))
    conn.commit()


def procesar_tabla(conn, nombre_tabla, pais, titulo, secuencia_inicial):
    print(f"🔍 Procesando tabla: {nombre_tabla}")
    campos = simular_metadatos_y_comentarios(nombre_tabla)

    for i, c in enumerate(campos):
        c["nombre_funcional"] = inferir_nombre_funcional(c["nombre_tecnico"])
        c["numero_del_campo"] = f"F{i+1:03d}"
        c["tabla_fuente"] = nombre_tabla
        c["secuencia_global"] = secuencia_inicial + i
        c["lo_consume"] = "Área Finanzas, Área Contable"
        c["actua_en_api"] = "api-ventas, api-clientes"
        c["pais"] = pais
        c["titulo_documento"] = titulo

        upsert_campo(conn, c)

    print(f"✅ {len(campos)} campos cargados para '{nombre_tabla}'")
    return secuencia_inicial + len(campos)


# === Ejecución principal ===
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pais", required=True, help="País asociado al conjunto de tablas")
    parser.add_argument("--titulo", required=True, help="Título del documento de gobierno de datos")
    args = parser.parse_args()

    if not os.path.exists("tablas.csv"):
        raise FileNotFoundError("Archivo 'tablas.csv' no encontrado.")

    with open("tablas.csv", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        tablas = [
            row["table_name"].strip()
            for row in reader
            if row.get("table_type", "").strip() == "BASE TABLE"
            and row.get("table_name", "").strip()
        ]

    if not tablas:
        print("⚠️ No hay tablas de tipo 'BASE TABLE' en tablas.csv")
        exit(0)

    conn = conectar_sqlite()
    secuencia = obtener_ultima_secuencia(conn) + 1

    for tabla in tablas:
        secuencia = procesar_tabla(conn, tabla, args.pais, args.titulo, secuencia)

    conn.close()
    print(f"\n🎉 ¡Completado! Secuencia global final: {secuencia - 1}")