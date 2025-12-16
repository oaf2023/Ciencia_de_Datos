"""
Script de conversión de archivos Excel de facturación por países a formato normalizado CSV.

Transforma estructura wide (columnas por mes-año) a long (filas por mes-año).
Separa SKU en EAN y DESCRIPCION.

Autor: Generado automáticamente
Fecha: 2025-12-05
"""

import sys
import re
from pathlib import Path
import polars as pl
import pandas as pd


def extraer_ean_descripcion(sku: str) -> tuple[str, str]:
    """
    Extrae EAN y DESCRIPCION de una columna SKU.
    
    Formato esperado: "650240036965 - ASEPXIA JBN BICARBONATO 100G"
    
    Args:
        sku: String con formato "EAN - DESCRIPCION"
        
    Returns:
        Tupla (ean, descripcion)
    """
    if not sku or sku.strip() == "":
        return ("", "")
    
    # Buscar patrón: números seguidos de " - " y descripción
    match = re.match(r'^(\d+)\s*-\s*(.+)$', str(sku).strip())
    if match:
        return (match.group(1), match.group(2).strip())
    
    # Si no coincide el patrón, devolver todo como descripción
    return ("", str(sku).strip())


def parse_columna_mes_anio(col_name: str) -> tuple[str, int] | None:
    """
    Parsea columnas con formato "ene-17", "feb-18", o datetime "2017-01-01 00:00:00"
    
    Args:
        col_name: Nombre de columna (ej: "ene-17", "sept-19", "2017-01-01 00:00:00")
        
    Returns:
        Tupla (mes, año) o None si no es columna de mes
    """
    # Diccionario de meses en español
    meses_num_a_nombre = {
        1: 'ENERO', 2: 'FEBRERO', 3: 'MARZO', 4: 'ABRIL',
        5: 'MAYO', 6: 'JUNIO', 7: 'JULIO', 8: 'AGOSTO',
        9: 'SEPTIEMBRE', 10: 'OCTUBRE', 11: 'NOVIEMBRE', 12: 'DICIEMBRE'
    }
    
    meses_abrev = {
        'ene': 'ENERO',
        'feb': 'FEBRERO',
        'mar': 'MARZO',
        'abr': 'ABRIL',
        'may': 'MAYO',
        'jun': 'JUNIO',
        'jul': 'JULIO',
        'ago': 'AGOSTO',
        'sept': 'SEPTIEMBRE',
        'oct': 'OCTUBRE',
        'nov': 'NOVIEMBRE',
        'dic': 'DICIEMBRE'
    }
    
    col_str = str(col_name).strip()
    
    # Intento 1: Formato datetime "2017-01-01 00:00:00"
    match_dt = re.match(r'^(\d{4})-(\d{1,2})-\d{1,2}', col_str)
    if match_dt:
        anio = int(match_dt.group(1))
        mes_num = int(match_dt.group(2))
        mes = meses_num_a_nombre.get(mes_num)
        if mes:
            return (mes, anio)
    
    # Intento 2: Formato "ene-17"
    match = re.match(r'^(ene|feb|mar|abr|may|jun|jul|ago|sept|oct|nov|dic)-(\d{2})$', 
                     col_str.lower())
    if match:
        mes_abrev_str = match.group(1)
        anio_corto = match.group(2)
        
        # Convertir año corto a 4 dígitos (17 -> 2017)
        anio = 2000 + int(anio_corto)
        mes = meses_abrev[mes_abrev_str]
        
        return (mes, anio)
    
    return None


def convertir_excel_a_csv(archivo_excel: Path, directorio_salida: Path | None = None) -> Path:
    """
    Convierte archivo Excel de facturación a formato CSV normalizado.
    
    Transformaciones:
    - Wide -> Long: columnas mes-año a filas
    - SKU -> EAN + DESCRIPCION
    - Normaliza nombres de columnas
    - Filtra valores = 0
    
    Args:
        archivo_excel: Path al archivo .xlsx
        directorio_salida: Directorio de salida (default: mismo que entrada)
        
    Returns:
        Path al archivo CSV generado
    """
    print(f"\n{'='*80}")
    print(f"Procesando: {archivo_excel.name}")
    print(f"{'='*80}")
    
    # Leer Excel con Pandas primero, luego convertir a Polars
    print(f"[1/5] Leyendo archivo Excel...")
    df_pandas = pd.read_excel(archivo_excel, engine='openpyxl')
    
    # Convertir columnas datetime a string con formato "mes-año"
    for col in df_pandas.columns:
        if isinstance(col, pd.Timestamp):
            # Convertir datetime a formato "ene-17"
            mes_map = {
                1: 'ene', 2: 'feb', 3: 'mar', 4: 'abr',
                5: 'may', 6: 'jun', 7: 'jul', 8: 'ago',
                9: 'sept', 10: 'oct', 11: 'nov', 12: 'dic'
            }
            mes = mes_map[col.month]
            anio = str(col.year)[-2:]  # Últimos 2 dígitos
            nuevo_nombre = f"{mes}-{anio}"
            df_pandas.rename(columns={col: nuevo_nombre}, inplace=True)
    
    df = pl.from_pandas(df_pandas)
    print(f"  ✓ Filas: {df.height:,}, Columnas: {df.width}")
    
    # Normalizar nombres de columnas fijas
    print(f"[2/5] Normalizando columnas...")
    rename_map = {
        'Destino': 'DESTINO',
        'Region': 'REGION',
        'País': 'PAIS',
        'BU': 'BU',
        'Marca': 'MARCA',
        'Agrupación Pauta': 'AGRUPACION_PAUTA',
        'SKU': 'SKU',
        'Canal': 'CANAL',
        'Tipo Estructura': 'TIPO_ESTRUCTURA',
        'Grupo': 'GRUPO',
        'Description': 'DESCRIPTION'
    }
    
    # Renombrar solo las columnas que existen
    existing_renames = {k: v for k, v in rename_map.items() if k in df.columns}
    df = df.rename(existing_renames)
    
    # Identificar columnas fijas vs columnas de mes-año
    columnas_fijas = ['DESTINO', 'REGION', 'PAIS', 'BU', 'MARCA', 'AGRUPACION_PAUTA', 
                      'SKU', 'CANAL', 'TIPO_ESTRUCTURA', 'GRUPO', 'DESCRIPTION']
    
    # Filtrar solo las que existen en el DataFrame
    columnas_fijas_existentes = [col for col in columnas_fijas if col in df.columns]
    
    # Ignorar columnas x, y, z, w (son auxiliares)
    columnas_ignorar = ['x', 'y', 'z', 'w']
    
    # Identificar columnas de mes-año
    columnas_mes_anio = []
    for col in df.columns:
        if col in columnas_fijas_existentes or col in columnas_ignorar:
            continue
        if parse_columna_mes_anio(col):
            columnas_mes_anio.append(col)
    
    print(f"  ✓ Columnas fijas: {len(columnas_fijas_existentes)}")
    print(f"  ✓ Columnas mes-año: {len(columnas_mes_anio)}")
    
    # Separar SKU en EAN y DESCRIPCION
    print(f"[3/5] Separando SKU en EAN y DESCRIPCION...")
    if 'SKU' in df.columns:
        df = df.with_columns([
            pl.col('SKU').map_elements(
                lambda x: extraer_ean_descripcion(x)[0],
                return_dtype=pl.Utf8
            ).alias('EAN'),
            pl.col('SKU').map_elements(
                lambda x: extraer_ean_descripcion(x)[1],
                return_dtype=pl.Utf8
            ).alias('DESCRIPCION')
        ])
        # Remover columna SKU original
        df = df.drop('SKU')
        columnas_fijas_existentes = [c for c in columnas_fijas_existentes if c != 'SKU']
        columnas_fijas_existentes.extend(['EAN', 'DESCRIPCION'])
    
    # Transformar de wide a long (unpivot)
    print(f"[4/5] Transformando wide -> long (unpivot)...")
    df_long = df.unpivot(
        index=columnas_fijas_existentes,
        on=columnas_mes_anio,
        variable_name='PERIODO',
        value_name='CANTIDAD'
    )
    
    # Parsear PERIODO en MES y ANIO
    print(f"[5/5] Parseando MES, ANIO y NUM_MES...")
    
    # Mapeo de mes a número
    mes_a_numero = {
        'ENERO': 1, 'FEBRERO': 2, 'MARZO': 3, 'ABRIL': 4,
        'MAYO': 5, 'JUNIO': 6, 'JULIO': 7, 'AGOSTO': 8,
        'SEPTIEMBRE': 9, 'OCTUBRE': 10, 'NOVIEMBRE': 11, 'DICIEMBRE': 12
    }
    
    df_long = df_long.with_columns([
        pl.col('PERIODO').map_elements(
            lambda x: parse_columna_mes_anio(x)[0] if parse_columna_mes_anio(x) else None,
            return_dtype=pl.Utf8
        ).alias('MES'),
        pl.col('PERIODO').map_elements(
            lambda x: parse_columna_mes_anio(x)[1] if parse_columna_mes_anio(x) else None,
            return_dtype=pl.Int32
        ).alias('ANIO')
    ])
    
    # Agregar NUM_MES basado en MES
    df_long = df_long.with_columns([
        pl.col('MES').map_elements(
            lambda x: mes_a_numero.get(x) if x else None,
            return_dtype=pl.Int32
        ).alias('NUM_MES')
    ])
    
    # Remover columna PERIODO temporal
    df_long = df_long.drop('PERIODO')
    
    # Filtrar valores = 0 o nulos
    filas_antes = df_long.height
    df_long = df_long.filter(
        (pl.col('CANTIDAD').is_not_null()) & 
        (pl.col('CANTIDAD') != 0)
    )
    filas_despues = df_long.height
    print(f"  ✓ Filtradas {filas_antes - filas_despues:,} filas con CANTIDAD=0 o NULL")
    
    # Ordenar columnas finales (solo las especificadas por el usuario)
    columnas_finales = ['DESTINO', 'REGION', 'PAIS', 'BU', 'MARCA', 'AGRUPACION_PAUTA', 
                        'EAN', 'DESCRIPCION', 'MES', 'NUM_MES', 'ANIO', 'CANTIDAD']
    
    # Solo incluir columnas que existen
    columnas_finales_existentes = [col for col in columnas_finales if col in df_long.columns]
    
    df_long = df_long.select(columnas_finales_existentes)
    
    # Generar nombre de archivo CSV
    if directorio_salida is None:
        directorio_salida = archivo_excel.parent
    
    nombre_csv = archivo_excel.stem + '.csv'
    archivo_csv = directorio_salida / nombre_csv
    
    # Guardar CSV
    print(f"\n{'='*80}")
    print(f"Guardando CSV...")
    df_long.write_csv(archivo_csv)
    print(f"  ✓ Archivo guardado: {archivo_csv}")
    print(f"  ✓ Filas finales: {df_long.height:,}")
    print(f"  ✓ Columnas finales: {df_long.width}")
    print(f"{'='*80}\n")
    
    return archivo_csv


def main():
    """
    Función principal - procesa archivo Excel desde línea de comandos.
    
    Uso:
        python conversion.py <archivo.xlsx>
        python conversion.py <archivo.xlsx> <directorio_salida>
    """
    if len(sys.argv) < 2:
        print("❌ Error: Se requiere archivo Excel como argumento")
        print("\nUso:")
        print("  python conversion.py <archivo.xlsx>")
        print("  python conversion.py <archivo.xlsx> <directorio_salida>")
        print("\nEjemplo:")
        print('  python conversion.py "Base Sellin Fcst Chile.xlsx"')
        sys.exit(1)
    
    # Obtener archivo de entrada
    archivo_excel = Path(sys.argv[1])
    
    if not archivo_excel.exists():
        print(f"❌ Error: Archivo no encontrado: {archivo_excel}")
        sys.exit(1)
    
    if not archivo_excel.suffix.lower() in ['.xlsx', '.xls']:
        print(f"❌ Error: El archivo debe ser Excel (.xlsx o .xls)")
        sys.exit(1)
    
    # Obtener directorio de salida (opcional)
    directorio_salida = None
    if len(sys.argv) >= 3:
        directorio_salida = Path(sys.argv[2])
        directorio_salida.mkdir(parents=True, exist_ok=True)
    
    # Procesar archivo
    try:
        archivo_csv = convertir_excel_a_csv(archivo_excel, directorio_salida)
        print(f"✅ Conversión exitosa: {archivo_csv.name}")
        
    except Exception as e:
        print(f"\n❌ Error durante la conversión:")
        print(f"   {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
