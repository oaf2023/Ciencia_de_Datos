import pyodbc
import polars as pl
from tqdm import tqdm
import time
from typing import List, Optional
from urllib.parse import quote_plus

class SQLServerPolarsReader:
    def __init__(self, server: str, database: str, username: str, password: str):
        self.conn_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}'
    
    def _get_row_count(self, conn, query: str) -> Optional[int]:
        """Obtiene el conteo total de forma segura"""
        try:
            # Usar una conexión SEPARADA para el conteo
            count_conn = pyodbc.connect(self.conn_str)
            count_cursor = count_conn.cursor()
            
            # Query optimizada para conteo
            count_query = f"SELECT COUNT(*) FROM ({query}) as sub"
            count_cursor.execute(count_query)
            result = count_cursor.fetchone()[0]
            
            count_cursor.close()
            count_conn.close()
            
            return result
        except Exception as e:
            print(f"⚠️ No se pudo obtener conteo exacto: {e}")
            return None
    
    def _validate_row_columns(self, row, expected_columns: int) -> bool:
        """Valida que la fila tenga el número correcto de columnas"""
        return len(row) == expected_columns
    
    def execute_query(
        self, 
        query: str, 
        chunksize: int = 100000,
        show_progress: bool = True
    ) -> pl.DataFrame:
        """
        Ejecuta consulta y devuelve Polars DataFrame con progreso
        """
        conn = pyodbc.connect(self.conn_str)
        cursor = conn.cursor()
        
        try:
            # Ejecutar consulta principal
            print("🚀 Ejecutando consulta principal...")
            cursor.execute(query)
            
            # Obtener metadatos de columnas
            columns = [desc[0] for desc in cursor.description]
            expected_columns = len(columns)
            print(f"📋 Columnas esperadas: {expected_columns} - {columns}")
            
            # Obtener total de filas (con conexión separada)
            print("🔢 Obteniendo conteo total...")
            total_rows = self._get_row_count(conn, query)
            
            if total_rows:
                print(f"📊 Total de filas: {total_rows:,}")
            else:
                print("📊 Leyendo sin conteo exacto")
            
            # Leer datos en chunks
            chunks: List[pl.DataFrame] = []
            processed = 0
            start_time = time.time()
            chunk_times = []
            invalid_rows = 0
            
            # Configurar barra de progreso
            pbar = tqdm(
                total=total_rows, 
                desc="📥 Leyendo datos", 
                unit='filas', 
                unit_scale=True,
                disable=not show_progress or total_rows is None
            )
            
            chunk_number = 0
            while True:
                chunk_start = time.time()
                chunk_number += 1
                
                # Leer chunk
                rows = cursor.fetchmany(chunksize)
                if not rows:
                    break
                
                # Validar y filtrar filas con número incorrecto de columnas
                valid_rows = []
                for row in rows:
                    if self._validate_row_columns(row, expected_columns):
                        valid_rows.append(row)
                    else:
                        invalid_rows += 1
                        print(f"⚠️ Fila inválida en chunk {chunk_number}: esperadas {expected_columns}, obtenidas {len(row)}")
                
                if not valid_rows:
                    print(f"💥 Chunk {chunk_number} completamente inválido, saltando...")
                    continue
                
                # Crear DataFrame del chunk
                try:
                    chunk_df = pl.DataFrame(valid_rows, schema=columns, orient="row")
                    chunks.append(chunk_df)
                    
                    # Calcular métricas
                    chunk_size = len(chunk_df)
                    processed += chunk_size
                    chunk_time = time.time() - chunk_start
                    chunk_times.append(chunk_time)
                    
                    # Actualizar progreso
                    if show_progress:
                        pbar.update(chunk_size)
                        
                        # Calcular métricas en tiempo real
                        elapsed = time.time() - start_time
                        avg_rows_per_sec = processed / elapsed if elapsed > 0 else 0
                        recent_speed = chunk_size / chunk_time if chunk_time > 0 else 0
                        
                        pbar.set_postfix({
                            'Velocidad': f"{avg_rows_per_sec:.0f}/s",
                            'Chunk': f"{chunk_number}",
                            'Invalidas': invalid_rows
                        })
                
                except Exception as e:
                    print(f"💥 Error creando DataFrame del chunk {chunk_number}: {e}")
                    print(f"   Filas en chunk: {len(valid_rows)}")
                    print(f"   Columnas esperadas: {expected_columns}")
                    if valid_rows:
                        print(f"   Primera fila tiene: {len(valid_rows[0])} columnas")
                    continue
            
            pbar.close()
            
            # Estadísticas finales
            total_time = time.time() - start_time
            print(f"\n✅ COMPLETADO en {total_time:.2f} segundos")
            print(f"📈 Velocidad promedio: {processed/total_time:.0f} filas/segundo")
            print(f"📦 Chunks procesados: {len(chunks)}")
            print(f"❌ Filas inválidas: {invalid_rows}")
            print(f"✅ Filas válidas: {processed:,}")
            
            if invalid_rows > 0:
                print(f"🚨 ADVERTENCIA: Se encontraron {invalid_rows} filas con número incorrecto de columnas")
            
            # Concatenar todos los chunks
            if chunks:
                final_df = pl.concat(chunks)
                print(f"🎯 DataFrame final: {final_df.shape[0]:,} filas x {final_df.shape[1]} columnas")
                return final_df
            else:
                print("📭 No se pudieron procesar chunks válidos")
                return pl.DataFrame()
                
        except Exception as e:
            print(f"💥 Error general: {e}")
            raise
        finally:
            cursor.close()
            conn.close()

# Versión de prueba diagnóstica
def diagnostic_query(server: str, database: str, username: str, password: str, query: str):
    """Ejecuta una consulta de diagnóstico"""
    conn_str =  f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}'
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    try:
        print("🔍 EJECUTANDO DIAGNÓSTICO...")
        
        # 1. Verificar la consulta
        print(f"📝 Consulta: {query[:100]}..." if len(query) > 100 else f"📝 Consulta: {query}")
        
        # 2. Ejecutar y obtener metadatos
        cursor.execute(query)
        
        # 3. Información de columnas
        columns = cursor.description
        print(f"📋 Número de columnas: {len(columns)}")
        for i, col in enumerate(columns):
            print(f"   Columna {i}: {col[0]} (Tipo SQL: {col[1]})")
        
        # 4. Leer algunas filas de muestra
        sample_rows = cursor.fetchmany(5)
        print(f"🔬 Muestra de {len(sample_rows)} filas:")
        for i, row in enumerate(sample_rows):
            print(f"   Fila {i}: {len(row)} valores - {tuple(row)}")
            
    finally:
        cursor.close()
        conn.close()

# USO CORREGIDO
if __name__ == "__main__":
    # Primero ejecutar diagnóstico
    print("=== DIAGNÓSTICO INICIAL ===")
    encoded_password = quote_plus("P3muGP@386x")
    diagnostic_query(
        server=r"IBMSQLN1\DynamicsChile",
        database="GPCPR", 
        username="rdgp",
        password="P3muGP@386x",
        query="select * from maeGC_cfTipoDocumento"  # Tu query aquí
    )
    
    print("\n=== EJECUCIÓN PRINCIPAL ===")
    reader = SQLServerPolarsReader(
        server=r"IBMSQLN1\DynamicsChile",
        database="GPCPR", 
        username="rdgp",
        password="P3muGP@386x"
    )
    
    df = reader.execute_query(
        query="select * from movGC_vtDocumentoVtaDet",  # Tu query aquí
        chunksize=50000,
        show_progress=True
    )
    
    # Mostrar resultado
    if df.shape[0] > 0:
        print(f"\n🎉 RESULTADO OBTENIDO:")
        print(f"   Filas: {df.shape[0]:,}")
        print(f"   Columnas: {df.shape[1]}")
        print(f"   Esquema: {df.schema}")
        print(f"\n📊 Primeras filas:")
        print(df.head())
    else:
        print("📭 No se obtuvieron datos")