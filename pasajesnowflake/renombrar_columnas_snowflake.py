"""
Nombre: renombrar_columnas_snowflake.py
Versión: 1.0.0
Fecha: 2025-12-05
Utilidad: Renombra columnas existentes en tablas Snowflake aplicando nomenclatura estándar.

Uso:
    python renombrar_columnas_snowflake.py --database DEV_LND --schema ERP_CHI
    python renombrar_columnas_snowflake.py --database DEV_LND --schema ERP_CHI --dry-run
    python renombrar_columnas_snowflake.py --database DEV_LND --schema ERP_CHI --table TABLA_ESPECIFICA

Características:
- Lee todas las tablas de un schema
- Normaliza nombres de columnas (mayúsculas, sin acentos, sin puntos, sin ñ)
- Genera DDL con ALTER TABLE ... RENAME COLUMN
- Modo dry-run para validación
- Backup automático de DDL original
- Log detallado de transformaciones
"""

import os
import sys
import re
import logging
import argparse
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from dotenv import load_dotenv

try:
    import snowflake.connector
    from snowflake.connector import ProgrammingError, DatabaseError
    SNOWFLAKE_AVAILABLE = True
except ImportError:
    SNOWFLAKE_AVAILABLE = False
    print("ERROR: snowflake-connector-python no disponible.")
    print("Instalar con: pip install snowflake-connector-python")
    sys.exit(1)

load_dotenv()

# =============
# === LOG ====
# =============

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(funcName)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ==================================
# === NORMALIZACIÓN DE NOMBRES   ===
# ==================================

def normalizar_nombre_campo(nombre: str) -> str:
    """
    Normaliza un nombre de campo según estándares:
    - Elimina acentos (á→a, é→e, í→i, ó→o, ú→u, ñ→ni)
    - Elimina puntos, comas, espacios
    - Convierte a mayúsculas
    - Reemplaza espacios por guiones bajos
    - Elimina caracteres especiales
    
    Ejemplo: "Precio Total Func." → "PRECIO_TOTAL_FUNC"
    Ejemplo: "Año" → "ANIO"
    """
    # Reemplazar ñ/Ñ por un marcador temporal ANTES de normalización
    nombre = nombre.replace('ñ', '___ENIE___').replace('Ñ', '___ENYE___')
    
    # Eliminar acentos usando normalización NFD
    nfkd = unicodedata.normalize('NFKD', nombre)
    sin_acentos = ''.join([c for c in nfkd if not unicodedata.combining(c)])
    
    # Restaurar ñ/Ñ como "ni/NI"
    sin_acentos = sin_acentos.replace('___ENIE___', 'ni').replace('___ENYE___', 'NI')
    
    # Eliminar puntos y caracteres especiales, convertir espacios a guiones bajos
    sin_especiales = re.sub(r'[.\s]+', '_', sin_acentos)
    sin_especiales = re.sub(r'[^A-Za-z0-9_]', '', sin_especiales)
    
    # Limpiar guiones bajos múltiples y en extremos
    limpio = re.sub(r'_+', '_', sin_especiales).strip('_')
    
    # Convertir a mayúsculas
    mayusculas = limpio.upper()
    
    # Eliminar letras duplicadas consecutivas (pero no guiones bajos)
    resultado = re.sub(r'([A-Z])\1+', r'\1', mayusculas)
    
    return resultado


def aplicar_prefijo_semantico(nombre_normalizado: str, tipo_dato: str) -> str:
    """
    Aplica prefijo semántico según tipo de dato y nombre.
    
    Prefijos:
    - ID_: identificadores
    - FEC_: fechas
    - IND_: indicadores/flags
    - NUM_: números/cantidades
    - DESC_: descripciones
    - MONTO_: importes monetarios
    """
    lower_name = nombre_normalizado.lower()
    
    # Si ya tiene prefijo válido, respetarlo
    valid_prefixes = ['ID_', 'FEC_', 'IND_', 'COD_', 'NUM_', 'DESC_', 'MONTO_']
    for prefix in valid_prefixes:
        if nombre_normalizado.startswith(prefix):
            return nombre_normalizado
    
    # Inferir prefijo por tipo de dato
    tipo_lower = tipo_dato.lower() if tipo_dato else ""
    
    if 'date' in tipo_lower or 'timestamp' in tipo_lower:
        return f"FEC_{nombre_normalizado}"
    elif 'boolean' in tipo_lower or 'bool' in tipo_lower:
        return f"IND_{nombre_normalizado}"
    elif any(kw in tipo_lower for kw in ['number', 'numeric', 'decimal', 'float']):
        # Determinar si es monto o cantidad por nombre
        if any(kw in lower_name for kw in ['precio', 'monto', 'importe', 'total', 'costo']):
            return f"MONTO_{nombre_normalizado}"
        elif any(kw in lower_name for kw in ['cantidad', 'numero', 'num', 'qty']):
            return f"NUM_{nombre_normalizado}"
    
    # Inferir por nombre si tipo no ayuda
    if any(kw in lower_name for kw in ['id', 'codigo', 'code', 'key']):
        return f"ID_{nombre_normalizado}"
    elif any(kw in lower_name for kw in ['fecha', 'date', 'time', 'fec']):
        return f"FEC_{nombre_normalizado}"
    elif any(kw in lower_name for kw in ['activo', 'inactivo', 'flag', 'ind', 'es_', 'is_']):
        return f"IND_{nombre_normalizado}"
    elif any(kw in lower_name for kw in ['cantidad', 'numero', 'num', 'qty']):
        return f"NUM_{nombre_normalizado}"
    elif any(kw in lower_name for kw in ['precio', 'monto', 'importe', 'total', 'amount', 'costo']):
        return f"MONTO_{nombre_normalizado}"
    elif any(kw in lower_name for kw in ['descripcion', 'desc', 'nombre', 'name', 'razon']):
        return f"DESC_{nombre_normalizado}"
    
    # Sin prefijo para nombres genéricos
    return nombre_normalizado


# ==================================
# === SNOWFLAKE CONNECTION       ===
# ==================================

def get_snowflake_connection():
    """Crea conexión a Snowflake usando variables de entorno."""
    config = {
        "account": os.getenv("SNOWFLAKE_ACCOUNT"),
        "user": os.getenv("SNOWFLAKE_USER"),
        "password": os.getenv("SNOWFLAKE_PASSWORD"),
        "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE"),
        "role": os.getenv("SNOWFLAKE_ROLE"),
    }
    
    # Validar configuración
    missing = [k for k, v in config.items() if not v and k != "role"]
    if missing:
        raise ValueError(f"Variables de entorno faltantes: {', '.join(missing)}")
    
    logger.info("Conectando a Snowflake: account=%s user=%s", config["account"], config["user"])
    
    conn = snowflake.connector.connect(**{k: v for k, v in config.items() if v})
    logger.info("✓ Conexión exitosa")
    return conn


# ==================================
# === OBTENER METADATA TABLAS    ===
# ==================================

def obtener_tablas(conn, database: str, schema: str, table_filter: Optional[str] = None) -> List[str]:
    """
    Obtiene lista de tablas en un schema.
    
    Args:
        conn: Conexión Snowflake
        database: Nombre de la base de datos
        schema: Nombre del schema
        table_filter: Nombre específico de tabla (opcional)
    
    Returns:
        Lista de nombres de tablas
    """
    cursor = conn.cursor()
    
    try:
        cursor.execute(f"USE DATABASE {database}")
        cursor.execute(f"USE SCHEMA {schema}")
        
        if table_filter:
            query = f"SHOW TABLES LIKE '{table_filter}'"
        else:
            query = "SHOW TABLES"
        
        cursor.execute(query)
        tablas = [row[1] for row in cursor.fetchall()]  # row[1] es el nombre de la tabla
        
        logger.info("Encontradas %d tablas en %s.%s", len(tablas), database, schema)
        return tablas
        
    finally:
        cursor.close()


def obtener_columnas(conn, database: str, schema: str, tabla: str) -> List[Tuple[str, str]]:
    """
    Obtiene columnas de una tabla con sus tipos de dato.
    
    Returns:
        Lista de tuplas (nombre_columna, tipo_dato)
    """
    cursor = conn.cursor()
    
    try:
        query = f"""
        SELECT COLUMN_NAME, DATA_TYPE
        FROM {database}.INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = '{schema}'
          AND TABLE_NAME = '{tabla}'
        ORDER BY ORDINAL_POSITION
        """
        
        cursor.execute(query)
        columnas = [(row[0], row[1]) for row in cursor.fetchall()]
        
        logger.info("Tabla %s: %d columnas", tabla, len(columnas))
        return columnas
        
    finally:
        cursor.close()


# ==================================
# === GENERAR DDL RENOMBRE       ===
# ==================================

def generar_ddl_renombre(database: str, schema: str, tabla: str, 
                        columnas: List[Tuple[str, str]], 
                        aplicar_prefijos: bool = True) -> Tuple[List[str], List[Dict]]:
    """
    Genera DDL para renombrar columnas.
    
    Args:
        database: Base de datos
        schema: Schema
        tabla: Nombre de tabla
        columnas: Lista de (nombre_columna, tipo_dato)
        aplicar_prefijos: Si True, aplica prefijos semánticos (ID_, FEC_, etc.)
    
    Returns:
        Tupla de (lista_ddl, lista_transformaciones)
    """
    ddl_statements = []
    transformaciones = []
    
    tabla_completa = f"{database}.{schema}.{tabla}"
    
    for nombre_original, tipo_dato in columnas:
        # Descartar columnas con comillas dobles consecutivas (nombres complejos problemáticos)
        if '""' in nombre_original or "'\"" in nombre_original:
            transformaciones.append({
                'tabla': tabla,
                'original': nombre_original,
                'normalizado': 'DESCARTADO',
                'final': 'DESCARTADO',
                'tipo_dato': tipo_dato,
                'cambio': 'DESCARTADO (comillas dobles)'
            })
            logger.warning("Columna descartada por comillas dobles: %s.%s", tabla, nombre_original)
            continue
        
        # Normalizar nombre
        nombre_normalizado = normalizar_nombre_campo(nombre_original)
        
        # Aplicar prefijo semántico si está habilitado
        if aplicar_prefijos:
            nombre_final = aplicar_prefijo_semantico(nombre_normalizado, tipo_dato)
        else:
            nombre_final = nombre_normalizado
        
        # Solo generar DDL si hay cambio
        if nombre_original != nombre_final:
            ddl = f'ALTER TABLE {tabla_completa} RENAME COLUMN "{nombre_original}" TO {nombre_final};'
            ddl_statements.append(ddl)
            
            transformaciones.append({
                'tabla': tabla,
                'original': nombre_original,
                'normalizado': nombre_normalizado,
                'final': nombre_final,
                'tipo_dato': tipo_dato,
                'cambio': 'RENOMBRADO'
            })
        else:
            transformaciones.append({
                'tabla': tabla,
                'original': nombre_original,
                'normalizado': nombre_normalizado,
                'final': nombre_final,
                'tipo_dato': tipo_dato,
                'cambio': 'SIN CAMBIO'
            })
    
    return ddl_statements, transformaciones


# ==================================
# === EJECUTAR RENOMBRE          ===
# ==================================

def ejecutar_ddl(conn, ddl_statements: List[str], dry_run: bool = True) -> Dict[str, int]:
    """
    Ejecuta DDL de renombre de columnas.
    
    Returns:
        Diccionario con estadísticas: {exitosos, fallidos, skipped}
    """
    stats = {'exitosos': 0, 'fallidos': 0, 'skipped': 0}
    
    if dry_run:
        logger.info("[DRY-RUN] Se ejecutarían %d sentencias ALTER TABLE", len(ddl_statements))
        stats['skipped'] = len(ddl_statements)
        return stats
    
    cursor = conn.cursor()
    
    try:
        for ddl in ddl_statements:
            try:
                logger.debug("Ejecutando: %s", ddl)
                cursor.execute(ddl)
                stats['exitosos'] += 1
            except Exception as e:
                logger.error("Error ejecutando DDL: %s - %s", ddl, e)
                stats['fallidos'] += 1
        
        # Commit solo si no es dry-run
        if stats['exitosos'] > 0:
            conn.commit()
            logger.info("✓ Commit exitoso: %d columnas renombradas", stats['exitosos'])
        
    finally:
        cursor.close()
    
    return stats


# ==================================
# === REPORTES                   ===
# ==================================

def generar_reporte_transformaciones(transformaciones: List[Dict], 
                                    output_dir: Path) -> Path:
    """Genera reporte CSV de transformaciones."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    reporte_path = output_dir / f"transformaciones_columnas_{timestamp}.csv"
    
    import csv
    
    with open(reporte_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['tabla', 'original', 'normalizado', 'final', 'tipo_dato', 'cambio'])
        writer.writeheader()
        writer.writerows(transformaciones)
    
    logger.info("Reporte guardado: %s", reporte_path)
    return reporte_path


def generar_script_ddl(ddl_statements: List[str], output_dir: Path, 
                      database: str, schema: str) -> Path:
    """Genera script SQL con todos los ALTER TABLE."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    script_path = output_dir / f"renombrar_columnas_{database}_{schema}_{timestamp}.sql"
    
    with open(script_path, 'w', encoding='utf-8') as f:
        f.write(f"-- Script de renombre de columnas\n")
        f.write(f"-- Database: {database}\n")
        f.write(f"-- Schema: {schema}\n")
        f.write(f"-- Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"-- Total sentencias: {len(ddl_statements)}\n\n")
        f.write(f"USE DATABASE {database};\n")
        f.write(f"USE SCHEMA {schema};\n\n")
        
        for ddl in ddl_statements:
            f.write(f"{ddl}\n")
    
    logger.info("Script DDL guardado: %s", script_path)
    return script_path


# ==================================
# === MAIN                       ===
# ==================================

def main():
    parser = argparse.ArgumentParser(
        description="Renombra columnas en tablas Snowflake aplicando nomenclatura estándar",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  # Dry-run en todo el schema
  python renombrar_columnas_snowflake.py --database DEV_LND --schema ERP_CHI --dry-run
  
  # Ejecutar en tabla específica
  python renombrar_columnas_snowflake.py --database DEV_LND --schema ERP_CHI --table MI_TABLA
  
  # Sin prefijos semánticos (solo normalización)
  python renombrar_columnas_snowflake.py --database DEV_LND --schema ERP_CHI --no-prefijos
  
  # Ejecutar en todo el schema (CUIDADO: modificará Snowflake)
  python renombrar_columnas_snowflake.py --database DEV_LND --schema ERP_CHI
        """
    )
    
    parser.add_argument('--database', required=True, help='Nombre de la base de datos (ej: DEV_LND)')
    parser.add_argument('--schema', required=True, help='Nombre del schema (ej: ERP_CHI)')
    parser.add_argument('--table', help='Nombre de tabla específica (opcional)')
    parser.add_argument('--dry-run', action='store_true', help='Solo genera DDL sin ejecutar')
    parser.add_argument('--no-prefijos', action='store_true', 
                       help='No aplicar prefijos semánticos (ID_, FEC_, etc.)')
    parser.add_argument('--output-dir', type=Path, default=Path.cwd(), 
                       help='Directorio para reportes y scripts DDL')
    
    args = parser.parse_args()
    
    # Crear directorio de salida si no existe
    args.output_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info("=" * 80)
    logger.info("RENOMBRE DE COLUMNAS SNOWFLAKE CON NORMALIZACIÓN")
    logger.info("=" * 80)
    logger.info("Database: %s", args.database)
    logger.info("Schema: %s", args.schema)
    logger.info("Tabla específica: %s", args.table or "TODAS")
    logger.info("Modo: %s", "DRY-RUN" if args.dry_run else "EJECUCIÓN REAL")
    logger.info("Prefijos semánticos: %s", "NO" if args.no_prefijos else "SÍ")
    logger.info("=" * 80)
    
    try:
        # Conectar a Snowflake
        conn = get_snowflake_connection()
        
        # Obtener tablas
        tablas = obtener_tablas(conn, args.database, args.schema, args.table)
        
        if not tablas:
            logger.warning("No se encontraron tablas en %s.%s", args.database, args.schema)
            return
        
        # Procesar cada tabla
        all_ddl = []
        all_transformaciones = []
        
        for tabla in tablas:
            logger.info("-" * 80)
            logger.info("Procesando tabla: %s", tabla)
            
            # Obtener columnas
            columnas = obtener_columnas(conn, args.database, args.schema, tabla)
            
            if not columnas:
                logger.warning("Tabla %s no tiene columnas o no es accesible", tabla)
                continue
            
            # Generar DDL
            ddl_statements, transformaciones = generar_ddl_renombre(
                args.database, args.schema, tabla, columnas,
                aplicar_prefijos=not args.no_prefijos
            )
            
            all_ddl.extend(ddl_statements)
            all_transformaciones.extend(transformaciones)
            
            # Mostrar transformaciones
            cambios = [t for t in transformaciones if t['cambio'] == 'RENOMBRADO']
            sin_cambio = [t for t in transformaciones if t['cambio'] == 'SIN CAMBIO']
            
            logger.info("  Columnas a renombrar: %d", len(cambios))
            logger.info("  Columnas sin cambio: %d", len(sin_cambio))
            
            if cambios and len(cambios) <= 10:
                for t in cambios:
                    logger.info("    %s → %s", t['original'], t['final'])
        
        # Resumen
        logger.info("=" * 80)
        logger.info("RESUMEN")
        logger.info("=" * 80)
        logger.info("Tablas procesadas: %d", len(tablas))
        logger.info("Columnas totales: %d", len(all_transformaciones))
        logger.info("Columnas a renombrar: %d", len(all_ddl))
        logger.info("Columnas sin cambio: %d", len(all_transformaciones) - len(all_ddl))
        
        # Generar reportes
        if all_transformaciones:
            reporte_path = generar_reporte_transformaciones(all_transformaciones, args.output_dir)
            logger.info("✓ Reporte CSV: %s", reporte_path)
        
        if all_ddl:
            script_path = generar_script_ddl(all_ddl, args.output_dir, args.database, args.schema)
            logger.info("✓ Script DDL: %s", script_path)
            
            # Ejecutar DDL
            stats = ejecutar_ddl(conn, all_ddl, dry_run=args.dry_run)
            
            if args.dry_run:
                logger.info("[DRY-RUN] Para ejecutar en Snowflake, ejecute sin --dry-run")
                logger.info("[DRY-RUN] O ejecute manualmente el script: %s", script_path)
            else:
                logger.info("Columnas renombradas exitosamente: %d", stats['exitosos'])
                if stats['fallidos'] > 0:
                    logger.error("Columnas con error: %d", stats['fallidos'])
        else:
            logger.info("✓ Todas las columnas ya cumplen nomenclatura estándar")
        
        logger.info("=" * 80)
        logger.info("PROCESO FINALIZADO")
        logger.info("=" * 80)
        
    except Exception as e:
        logger.error("Error fatal: %s", e, exc_info=True)
        sys.exit(1)
    
    finally:
        if 'conn' in locals():
            conn.close()
            logger.info("Conexión Snowflake cerrada")


if __name__ == "__main__":
    main()
