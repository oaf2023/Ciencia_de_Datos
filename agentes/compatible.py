import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text, inspect
from urllib.parse import quote_plus

def analizar_nulos_y_compatibilidad():
    try:
        # 🔒 Credenciales de conexión
        username = "rdgp"
        password = "P3muGP@386x"
        server = r"IBMSQLN1\DynamicsChile"
        database = "GPCPR"

        # Codificamos la contraseña
        encoded_password = quote_plus(password)

        # Cadena de conexión
        connection_string = (
            f"mssql+pyodbc://{username}:{encoded_password}@{server}/{database}"
            "?driver=ODBC+Driver+11+for+SQL+Server"
        )

        # Crear engine
        engine = create_engine(connection_string)
        inspector = inspect(engine)
        
        with engine.connect() as conn:
            # Obtener todas las tablas
            tablas = inspector.get_table_names()
            
            resultados_completos = []
            problemas_compatibilidad = []
            analisis_nulos = []
            
            print("🔍 Analizando compatibilidad y valores nulos...")
            
            for i, tabla in enumerate(tablas, 1):
                try:
                    print(f"\n📊 Procesando tabla {i}/{len(tablas)}: {tabla}")
                    
                    # Obtener columnas de la tabla
                    columnas = inspector.get_columns(tabla)
                    
                    # ANALIZAR ESTRUCTURA Y COMPATIBILIDAD
                    for columna in columnas:
                        nombre_columna = columna['name']
                        tipo_dato = str(columna['type']).upper()
                        es_nullable = columna['nullable']
                        longitud = columna.get('length', None)
                        precision = columna.get('precision', None)
                        escala = columna.get('scale', None)
                        
                        # Analizar compatibilidad
                        problemas = analizar_problemas_compatibilidad(
                            tipo_dato, longitud, precision, escala, nombre_columna, tabla
                        )
                        
                        if problemas:
                            for problema in problemas:
                                problemas_compatibilidad.append({
                                    'tabla': tabla,
                                    'columna': nombre_columna,
                                    'tipo_dato_sqlserver': tipo_dato,
                                    'es_nullable': es_nullable,
                                    'problema': problema,
                                    'severidad': determinar_severidad(problema)
                                })
                    
                    # ANALIZAR VALORES NULOS EN DATOS REALES
                    analisis_nulos_tabla = analizar_valores_nulos_tabla(conn, tabla, columnas)
                    analisis_nulos.extend(analisis_nulos_tabla)
                    
                    # Contar filas para estadísticas
                    query_conteo = f"SELECT COUNT(*) FROM [{tabla}]"
                    cantidad_filas = conn.execute(text(query_conteo)).scalar()
                    
                    resultados_completos.append({
                        'nombre_tabla': tabla,
                        'cantidad_filas': cantidad_filas,
                        'cantidad_columnas': len(columnas),
                        'columnas_con_problemas': len([c for c in columnas if 
                                                      analizar_problemas_compatibilidad(
                                                          str(c['type']).upper(), 
                                                          c.get('length'), 
                                                          c.get('precision'), 
                                                          c.get('scale'), 
                                                          c['name'], 
                                                          tabla)])
                    })
                    
                except Exception as e:
                    print(f"❌ Error analizando tabla {tabla}: {str(e)}")
            
            # GUARDAR RESULTADOS
            guardar_resultados(database, resultados_completos, problemas_compatibilidad, analisis_nulos)
            
            return resultados_completos, problemas_compatibilidad, analisis_nulos
            
    except Exception as e:
        print(f"❌ Error general: {str(e)}")
        return None, None, None

def analizar_valores_nulos_tabla(conn, tabla, columnas):
    """Analiza valores nulos, vacíos y problemas de datos en una tabla"""
    analisis = []
    
    try:
        # Para cada columna, analizar valores nulos y problemáticos
        for columna in columnas:
            nombre_columna = columna['name']
            tipo_dato = str(columna['type']).upper()
            es_nullable = columna['nullable']
            
            # Consulta para analizar valores
            query = f"""
            SELECT 
                COUNT(*) as total_filas,
                SUM(CASE WHEN [{nombre_columna}] IS NULL THEN 1 ELSE 0 END) as nulos_reales,
                SUM(CASE WHEN [{nombre_columna}] = '' THEN 1 ELSE 0 END) as vacios,
                SUM(CASE WHEN LTRIM(RTRIM(CAST([{nombre_columna}] as VARCHAR(MAX)))) = '' THEN 1 ELSE 0 END) as blancos,
                SUM(CASE WHEN CAST([{nombre_columna}] as VARCHAR(MAX)) = 'NULL' THEN 1 ELSE 0 END) as texto_null,
                SUM(CASE WHEN CAST([{nombre_columna}] as VARCHAR(MAX)) = 'NaN' THEN 1 ELSE 0 END) as texto_nan,
                SUM(CASE WHEN CAST([{nombre_columna}] as VARCHAR(MAX)) = '?' THEN 1 ELSE 0 END) as texto_interrogacion,
                MIN(CAST([{nombre_columna}] as VARCHAR(MAX))) as valor_minimo,
                MAX(CAST([{nombre_columna}] as VARCHAR(MAX))) as valor_maximo
            FROM [{tabla}]
            """
            
            resultado = conn.execute(text(query)).fetchone()
            
            if resultado:
                total_filas = resultado[0] or 0
                nulos_reales = resultado[1] or 0
                vacios = resultado[2] or 0
                blancos = resultado[3] or 0
                texto_null = resultado[4] or 0
                texto_nan = resultado[5] or 0
                texto_interrogacion = resultado[6] or 0
                
                # Calcular porcentajes
                pct_nulos = (nulos_reales / total_filas * 100) if total_filas > 0 else 0
                pct_vacios = (vacios / total_filas * 100) if total_filas > 0 else 0
                pct_problematicos = ((texto_null + texto_nan + texto_interrogacion) / total_filas * 100) if total_filas > 0 else 0
                
                # Determinar severidad
                severidad = "BAJO"
                if pct_nulos > 50 or pct_problematicos > 10:
                    severidad = "ALTO"
                elif pct_nulos > 20 or pct_problematicos > 5:
                    severidad = "MEDIO"
                
                analisis.append({
                    'tabla': tabla,
                    'columna': nombre_columna,
                    'tipo_dato': tipo_dato,
                    'es_nullable': es_nullable,
                    'total_filas': total_filas,
                    'nulos_reales': nulos_reales,
                    'porcentaje_nulos': round(pct_nulos, 2),
                    'vacios': vacios,
                    'blancos': blancos,
                    'texto_null': texto_null,
                    'texto_nan': texto_nan,
                    'texto_interrogacion': texto_interrogacion,
                    'total_problematicos': texto_null + texto_nan + texto_interrogacion,
                    'porcentaje_problematicos': round(pct_problematicos, 2),
                    'severidad_nulos': severidad,
                    'valor_minimo': resultado[7],
                    'valor_maximo': resultado[8]
                })
                
    except Exception as e:
        print(f"⚠️  Error analizando nulos en tabla {tabla}, columna {nombre_columna}: {str(e)}")
    
    return analisis

def analizar_problemas_compatibilidad(tipo_dato, longitud, precision, escala, columna, tabla):
    problemas = []
    
    # Tipos de datos problemáticos (función anterior)
    tipos_problematicos = {
        'TEXT': 'Usar VARCHAR en lugar de TEXT',
        'NTEXT': 'Usar VARCHAR en lugar de NTEXT',
        'IMAGE': 'Tipo IMAGE no soportado - usar VARBINARY',
        'TIMESTAMP': 'TIMESTAMP de SQL Server es diferente a Snowflake - usar DATETIME2',
        'SQL_VARIANT': 'Tipo SQL_VARIANT no soportado',
        'HIERARCHYID': 'Tipo HIERARCHYID no soportado',
        'GEOGRAPHY': 'Requiere conversión especial',
        'GEOMETRY': 'Requiere conversión especial',
        'XML': 'Puede requerir conversión especial',
        'CURSOR': 'Tipo CURSOR no soportado',
        'TABLE': 'Tipo TABLE no soportado'
    }
    
    for tipo_problematico, mensaje in tipos_problematicos.items():
        if tipo_problematico in tipo_dato:
            problemas.append(mensaje)
    
    if longitud and longitud > 16777216:
        problemas.append(f"Longitud {longitud} excede límite de Snowflake (16MB)")
    
    if any(caracter in columna for caracter in [' ', '-', '.', '#', '@']):
        problemas.append("Nombre de columna con caracteres especiales - usar comillas en Snowflake")
    
    nombres_reservados = ['ORDER', 'GROUP', 'TABLE', 'VIEW', 'USER', 'SESSION', 'VALUES']
    if columna.upper() in nombres_reservados:
        problemas.append(f"Nombre de columna es palabra reservada en Snowflake: {columna}")
    
    if precision and precision > 38:
        problemas.append(f"Precisión {precision} excede límite de Snowflake (38)")
    
    return problemas

def determinar_severidad(problema):
    problemas_criticos = ['no soportado', 'TIMESTAMP', 'SQL_VARIANT', 'HIERARCHYID']
    problemas_medios = ['longitud excede', 'precisión excede']
    
    if any(critico in problema.upper() for critico in problemas_criticos):
        return 'CRÍTICO'
    elif any(medio in problema.upper() for medio in problemas_medios):
        return 'ALTO'
    else:
        return 'MEDIO'

def guardar_resultados(database, resultados, problemas, nulos):
    """Guarda todos los resultados en archivos CSV"""
    
    # Guardar resumen de tablas
    if resultados:
        df_resultados = pd.DataFrame(resultados)
        df_resultados.to_csv(f"resumen_tablas_{database}.csv", index=False)
        print(f"✅ Resumen de tablas guardado en: resumen_tablas_{database}.csv")
    
    # Guardar problemas de compatibilidad
    if problemas:
        df_problemas = pd.DataFrame(problemas)
        df_problemas.to_csv(f"problemas_compatibilidad_{database}.csv", index=False)
        print(f"⚠️  Problemas de compatibilidad guardados en: problemas_compatibilidad_{database}.csv")
    
    # Guardar análisis de nulos
    if nulos:
        df_nulos = pd.DataFrame(nulos)
        df_nulos.to_csv(f"analisis_nulos_{database}.csv", index=False)
        print(f"🔍 Análisis de nulos guardado en: analisis_nulos_{database}.csv")
        
        # Guardar resumen de nulos problemáticos
        nulos_problematicos = [n for n in nulos if n['severidad_nulos'] in ['ALTO', 'MEDIO']]
        if nulos_problematicos:
            df_nulos_problematicos = pd.DataFrame(nulos_problematicos)
            df_nulos_problematicos.to_csv(f"nulos_problematicos_{database}.csv", index=False)
            print(f"🚨 Nulos problemáticos guardados en: nulos_problematicos_{database}.csv")

def generar_reporte_nulos(df_nulos):
    """Genera un reporte detallado sobre valores nulos y problemáticos"""
    
    print("\n" + "="*80)
    print("📋 REPORTE DE VALORES NULOS Y PROBLEMÁTICOS")
    print("="*80)
    
    if df_nulos.empty:
        print("✅ No se encontraron valores problemáticos")
        return
    
    # Estadísticas generales
    total_columnas = len(df_nulos)
    columnas_con_nulos = len(df_nulos[df_nulos['nulos_reales'] > 0])
    columnas_con_problematicos = len(df_nulos[df_nulos['total_problematicos'] > 0])
    
    print(f"\n📊 ESTADÍSTICAS GENERALES:")
    print(f"   Total de columnas analizadas: {total_columnas}")
    print(f"   Columnas con valores NULL: {columnas_con_nulos} ({columnas_con_nulos/total_columnas*100:.1f}%)")
    print(f"   Columnas con valores problemáticos: {columnas_con_problematicos} ({columnas_con_problematicos/total_columnas*100:.1f}%)")
    
    # Top columnas con más nulos
    top_nulos = df_nulos.nlargest(10, 'porcentaje_nulos')[['tabla', 'columna', 'porcentaje_nulos', 'total_filas']]
    print(f"\n🔝 TOP 10 COLUMNAS CON MÁS NULLS:")
    for _, row in top_nulos.iterrows():
        print(f"   {row['tabla']}.{row['columna']}: {row['porcentaje_nulos']}% ({row['nulos_reales']}/{row['total_filas']})")
    
    # Columnas con valores problemáticos
    problematicos = df_nulos[df_nulos['total_problematicos'] > 0]
    if not problematicos.empty:
        print(f"\n🚨 VALORES PROBLEMÁTICOS ENCONTRADOS:")
        for _, row in problematicos.head(10).iterrows():
            print(f"   {row['tabla']}.{row['columna']}:")
            if row['texto_null'] > 0:
                print(f"      'NULL' como texto: {row['texto_null']} ocurrencias")
            if row['texto_nan'] > 0:
                print(f"      'NaN' como texto: {row['texto_nan']} ocurrencias")
            if row['texto_interrogacion'] > 0:
                print(f"      '?' como valor: {row['texto_interrogacion']} ocurrencias")

def generar_recomendaciones_nulos(df_nulos):
    """Genera recomendaciones específicas para el manejo de nulos en Snowflake"""
    
    recomendaciones = []
    
    # Analizar patrones problemáticos
    nulos_altos = df_nulos[df_nulos['severidad_nulos'] == 'ALTO']
    problematicos = df_nulos[df_nulos['total_problematicos'] > 0]
    
    if not nulos_altos.empty:
        recomendaciones.append("-- 🔴 COLUMNAS CON ALTO PORCENTAJE DE NULLS (requieren atención):")
        for _, row in nulos_altos.head(20).iterrows():
            recomendaciones.append(f"--    {row['tabla']}.{row['columna']}: {row['porcentaje_nulos']}% nulos")
    
    if not problematicos.empty:
        recomendaciones.append("\n-- 🟡 VALORES PROBLEMÁTICOS DETECTADOS:")
        recomendaciones.append("-- Considerar limpieza antes de la migración:")
        for _, row in problematicos.head(15).iterrows():
            problemas = []
            if row['texto_null'] > 0:
                problemas.append(f"'NULL' texto: {row['texto_null']}")
            if row['texto_nan'] > 0:
                problemas.append(f"'NaN': {row['texto_nan']}")
            if row['texto_interrogacion'] > 0:
                problemas.append(f"'?': {row['texto_interrogacion']}")
            
            if problemas:
                recomendaciones.append(f"--    {row['tabla']}.{row['columna']}: {', '.join(problemas)}")
    
    # Recomendaciones generales para Snowflake
    recomendaciones.extend([
        "\n-- ✅ RECOMENDACIONES PARA SNOWFLAKE:",
        "-- 1. NULL vs NOT NULL: Definir explícitamente en DDL",
        "-- 2. Valores por defecto: Considerar COALESCE o DEFAULT VALUES",
        "-- 3. Limpieza: Reemplazar 'NULL', 'NaN', '?' con NULL real",
        "-- 4. Consistencia: Estandarizar representación de valores missing",
        "-- 5. Documentación: Registrar decisiones sobre manejo de nulos",
        "",
        "-- 🛠 SCRIPT DE LIMPIEZA SUGERIDO:",
        "UPDATE tabla SET columna = NULL WHERE columna IN ('NULL', 'NaN', '?', '');",
        "",
        "-- 🎯 CONVERSIÓN SEGURA A SNOWFLAKE:",
        "CREATE TABLE tabla_snowflake AS",
        "SELECT",
        "    NULLIF(NULLIF(columna, 'NULL'), 'NaN') as columna_limpia,",
        "    COALESCE(columna, 'valor_por_defecto') as columna_con_default",
        "FROM tabla_original;"
    ])
    
    # Guardar recomendaciones
    with open("recomendaciones_nulos_snowflake.sql", "w", encoding='utf-8') as f:
        f.write("\n".join(recomendaciones))
    
    print("✅ Recomendaciones de nulos guardadas en: recomendaciones_nulos_snowflake.sql")
    
    # Mostrar resumen en consola
    print("\n".join(recomendaciones[:20]))  # Mostrar primeras 20 líneas

if __name__ == "__main__":
    print("🚀 Iniciando análisis completo de compatibilidad y valores nulos...")
    
    resultados, problemas, nulos = analizar_nulos_y_compatibilidad()
    
    if nulos:
        df_nulos = pd.DataFrame(nulos)
        generar_reporte_nulos(df_nulos)
        generar_recomendaciones_nulos(df_nulos)
    
    print(f"\n🎯 ANÁLISIS COMPLETADO:")
    print(f"   Tablas procesadas: {len(resultados) if resultados else 0}")
    print(f"   Problemas de compatibilidad: {len(problemas) if problemas else 0}")
    print(f"   Columnas analizadas para nulos: {len(nulos) if nulos else 0}")