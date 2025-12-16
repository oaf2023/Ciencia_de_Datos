"""
Script de diagnóstico para verificar datos en servidores SQL.
"""

import pandas as pd
from sqlalchemy import create_engine, text
from config import get_sql_connection_string

def diagnosticar_sql_server(pais, fecha_inicio='2024-01-01', fecha_fin='2024-12-31'):
    """
    Diagnóstico completo de datos en SQL Server para un país.
    """
    print(f"\n{'='*80}")
    print(f"DIAGNÓSTICO SQL SERVER - {pais}")
    print(f"{'='*80}")
    
    try:
        conn_str = get_sql_connection_string(pais)
        engine = create_engine(conn_str)
        
        # Test 1: Verificar conexión
        print("\n[1] Verificando conexión...")
        with engine.connect() as conn:
            result = conn.execute(text("SELECT @@VERSION"))
            version = result.fetchone()[0]
            print(f"    ✅ Conexión exitosa")
            print(f"    Versión: {version.split('Microsoft SQL Server')[1].split('-')[0].strip()[:50]}")
        
        # Test 2: Verificar tabla existe
        print("\n[2] Verificando tabla movGC_vtDocumentoVtaDet...")
        query_tabla = text("""
        SELECT COUNT(*) as total
        FROM INFORMATION_SCHEMA.TABLES 
        WHERE TABLE_NAME = 'movGC_vtDocumentoVtaDet'
        """)
        with engine.connect() as conn:
            df = pd.read_sql(query_tabla, conn)
            if df['total'][0] > 0:
                print(f"    ✅ Tabla existe")
            else:
                print(f"    ❌ Tabla NO existe")
                return
        
        # Test 3: Contar registros totales
        print("\n[3] Contando registros totales...")
        query_total = text("SELECT COUNT(*) as total FROM dbo.movGC_vtDocumentoVtaDet")
        with engine.connect() as conn:
            df = pd.read_sql(query_total, conn)
            print(f"    Total registros: {df['total'][0]:,}")
        
        # Test 4: Contar por tipo documento
        print("\n[4] Registros por tipo documento...")
        query_tipo = text("""
        SELECT cTipoDocumento, COUNT(*) as total
        FROM dbo.movGC_vtDocumentoVtaDet
        GROUP BY cTipoDocumento
        ORDER BY total DESC
        """)
        with engine.connect() as conn:
            df = pd.read_sql(query_tipo, conn)
            for _, row in df.head(10).iterrows():
                print(f"    {row['cTipoDocumento']}: {row['total']:,}")
        
        # Test 5: Verificar facturas (FT) en rango de fechas
        print(f"\n[5] Facturas (FT) entre {fecha_inicio} y {fecha_fin}...")
        query_ft = text("""
        SELECT COUNT(*) as total
        FROM dbo.movGC_vtDocumentoVtaDet
        WHERE cTipoDocumento = 'FT'
            AND fUsuarioReg >= :fecha_inicio
            AND fUsuarioReg <= :fecha_fin
        """)
        with engine.connect() as conn:
            df = pd.read_sql(query_ft, conn, params={
                'fecha_inicio': fecha_inicio,
                'fecha_fin': fecha_fin
            })
            print(f"    Total facturas en rango: {df['total'][0]:,}")
        
        # Test 6: Verificar campos clave
        print("\n[6] Verificando campos cProductoVta y dProductoVta...")
        query_campos = text("""
        SELECT 
            COUNT(*) as total,
            COUNT(cProductoVta) as con_codigo,
            COUNT(dProductoVta) as con_descripcion,
            COUNT(nUnidades) as con_unidades
        FROM dbo.movGC_vtDocumentoVtaDet
        WHERE cTipoDocumento = 'FT'
            AND fUsuarioReg >= :fecha_inicio
            AND fUsuarioReg <= :fecha_fin
        """)
        with engine.connect() as conn:
            df = pd.read_sql(query_campos, conn, params={
                'fecha_inicio': fecha_inicio,
                'fecha_fin': fecha_fin
            })
            row = df.iloc[0]
            print(f"    Total registros: {row['total']:,}")
            print(f"    Con cProductoVta: {row['con_codigo']:,} ({row['con_codigo']/row['total']*100:.1f}%)")
            print(f"    Con dProductoVta: {row['con_descripcion']:,} ({row['con_descripcion']/row['total']*100:.1f}%)")
            print(f"    Con nUnidades: {row['con_unidades']:,} ({row['con_unidades']/row['total']*100:.1f}%)")
        
        # Test 7: Ejemplos de datos reales
        print("\n[7] Ejemplos de productos (primeros 10)...")
        query_ejemplos = text("""
        SELECT TOP 10
            cProductoVta AS CODIGO,
            dProductoVta AS DESCRIPCION,
            SUM(nUnidades) AS TOTAL_UNIDADES,
            COUNT(*) AS NUM_REGISTROS
        FROM dbo.movGC_vtDocumentoVtaDet
        WHERE cTipoDocumento = 'FT'
            AND fUsuarioReg >= :fecha_inicio
            AND fUsuarioReg <= :fecha_fin
            AND cProductoVta IS NOT NULL
        GROUP BY cProductoVta, dProductoVta
        ORDER BY SUM(nUnidades) DESC
        """)
        with engine.connect() as conn:
            df = pd.read_sql(query_ejemplos, conn, params={
                'fecha_inicio': fecha_inicio,
                'fecha_fin': fecha_fin
            })
            for i, row in df.iterrows():
                print(f"    {i+1}. [{row['CODIGO'].strip()}] {row['DESCRIPCION'][:60]}")
                print(f"       → {row['TOTAL_UNIDADES']:,.0f} unidades en {row['NUM_REGISTROS']} registros")
        
        # Test 8: Query exacta que usa la app
        print("\n[8] Ejecutando query exacta de la aplicación...")
        query_app = text("""
        SELECT 
            cProductoVta AS CODIGO_PRODUCTO,
            dProductoVta AS DESCRIPCION,
            SUM(nUnidades) AS CANTIDAD,
            YEAR(fUsuarioReg) AS ANIO,
            MONTH(fUsuarioReg) AS NUM_MES
        FROM dbo.movGC_vtDocumentoVtaDet
        WHERE cTipoDocumento = 'FT'
            AND fUsuarioReg >= :fecha_inicio
            AND fUsuarioReg <= :fecha_fin
            AND cProductoVta IS NOT NULL
        GROUP BY cProductoVta, dProductoVta, YEAR(fUsuarioReg), MONTH(fUsuarioReg)
        ORDER BY ANIO, NUM_MES, cProductoVta
        """)
        with engine.connect() as conn:
            df = pd.read_sql(query_app, conn, params={
                'fecha_inicio': fecha_inicio,
                'fecha_fin': fecha_fin
            })
            print(f"    ✅ Query exitosa: {len(df)} registros agrupados")
            
            if len(df) > 0:
                print(f"\n    Resumen por año/mes:")
                resumen = df.groupby(['ANIO', 'NUM_MES']).agg({
                    'CANTIDAD': 'sum',
                    'CODIGO_PRODUCTO': 'count'
                }).reset_index()
                resumen.columns = ['AÑO', 'MES', 'TOTAL_UNIDADES', 'NUM_PRODUCTOS']
                for _, row in resumen.head(12).iterrows():
                    print(f"    {int(row['AÑO'])}-{int(row['MES']):02d}: {row['TOTAL_UNIDADES']:,.0f} unidades ({int(row['NUM_PRODUCTOS'])} productos)")
                
                print(f"\n    Top 5 productos más vendidos:")
                top5 = df.groupby('DESCRIPCION')['CANTIDAD'].sum().sort_values(ascending=False).head(5)
                for desc, cant in top5.items():
                    print(f"    • {desc[:70]}: {cant:,.0f} unidades")
        
        print(f"\n{'='*80}")
        print(f"✅ DIAGNÓSTICO COMPLETADO - {pais}")
        print(f"{'='*80}\n")
        
    except Exception as e:
        import traceback
        print(f"\n❌ ERROR en diagnóstico de {pais}:")
        print(f"   {str(e)}")
        print(traceback.format_exc())


if __name__ == '__main__':
    import sys
    
    # Permitir especificar país por argumento o diagnosticar todos
    paises = sys.argv[1:] if len(sys.argv) > 1 else ['CHILE', 'PERU', 'COLOMBIA', 'ECUADOR']
    
    for pais in paises:
        if pais.upper() in ['CHILE', 'PERU', 'COLOMBIA', 'ECUADOR']:
            diagnosticar_sql_server(pais.upper())
        else:
            print(f"⚠️ País '{pais}' no válido. Use: CHILE, PERU, COLOMBIA o ECUADOR")
