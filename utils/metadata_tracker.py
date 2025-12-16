"""
Metadata Tracker - Registra ejecuciones en Snowflake
=====================================================

Uso:
    from utils.metadata_tracker import MetadataTracker
    
    tracker = MetadataTracker(conn_snowflake, pais='CHI')
    
    # Iniciar ejecución
    exec_id = tracker.start_execution(tabla='FACTURACION_CHILE')
    
    try:
        # Tu proceso ETL aquí
        filas_cargadas = procesar_datos()
        
        # Registrar éxito
        tracker.end_execution(
            exec_id,
            estado='SUCCESS',
            filas_leidas=1000,
            filas_cargadas=995
        )
    except Exception as e:
        # Registrar error
        tracker.end_execution(
            exec_id,
            estado='FAILED',
            error_message=str(e)
        )
"""
import uuid
import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging
import traceback

logger = logging.getLogger(__name__)


class MetadataTracker:
    """
    Rastrea y registra metadatos de ejecuciones en Snowflake
    """
    
    def __init__(self, snowflake_conn, pais: str):
        """
        Args:
            snowflake_conn: Conexión activa a Snowflake
            pais: Código de país (CHI, COL, ECU, PER)
        """
        self.conn = snowflake_conn
        self.pais = pais.upper()
        self.executions = {}  # Cache de ejecuciones activas
    
    def start_execution(
        self, 
        tabla: str,
        archivos: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Inicia una nueva ejecución y registra en Snowflake
        
        Args:
            tabla: Nombre de la tabla destino
            archivos: Lista de archivos procesados
            metadata: Metadata adicional en formato dict
        
        Returns:
            execution_id: UUID de la ejecución
        """
        execution_id = str(uuid.uuid4())
        
        # Obtener info del entorno
        usuario = os.getenv('USER', os.getenv('USERNAME', 'UNKNOWN'))
        git_sha = self._get_git_sha()
        rules_hash = self._get_rules_hash()
        
        # Preparar datos
        archivos_array = archivos if archivos else []
        metadata_json = json.dumps(metadata) if metadata else '{}'
        
        # INSERT a Snowflake
        sql = """
        INSERT INTO DEV_LND.METADATA.INGESTION_RUNS (
            EXECUTION_ID,
            PAIS,
            TABLA_DESTINO,
            FECHA_INICIO,
            USUARIO,
            GIT_SHA,
            RULES_HASH,
            ARCHIVOS_ORIGEN,
            TOTAL_ARCHIVOS,
            ESTADO,
            METADATA
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, 'RUNNING', PARSE_JSON(%s)
        )
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(sql, (
                execution_id,
                self.pais,
                tabla,
                datetime.now(),
                usuario,
                git_sha,
                rules_hash,
                archivos_array,
                len(archivos_array),
                metadata_json
            ))
            cursor.close()
            
            # Guardar en cache
            self.executions[execution_id] = {
                'tabla': tabla,
                'inicio': datetime.now(),
                'archivos': archivos_array
            }
            
            logger.info(
                f"✅ Ejecución iniciada - ID: {execution_id[:8]}... "
                f"Tabla: {tabla}, País: {self.pais}"
            )
            
            return execution_id
            
        except Exception as e:
            logger.error(f"❌ Error registrando inicio de ejecución: {e}")
            # No fallar el proceso si falla el tracking
            return execution_id
    
    def end_execution(
        self,
        execution_id: str,
        estado: str,
        filas_leidas: int = 0,
        filas_cargadas: int = 0,
        filas_rechazadas: int = 0,
        bytes_procesados: Optional[int] = None,
        error_message: Optional[str] = None
    ):
        """
        Finaliza una ejecución y actualiza en Snowflake
        
        Args:
            execution_id: UUID de la ejecución
            estado: SUCCESS, FAILED, PARTIAL
            filas_leidas: Total de filas leídas
            filas_cargadas: Filas cargadas exitosamente
            filas_rechazadas: Filas rechazadas
            bytes_procesados: Bytes procesados (opcional)
            error_message: Mensaje de error si estado=FAILED
        """
        # Calcular duración
        if execution_id in self.executions:
            inicio = self.executions[execution_id]['inicio']
            duracion = (datetime.now() - inicio).total_seconds()
        else:
            duracion = None
        
        # UPDATE en Snowflake
        sql = """
        UPDATE DEV_LND.METADATA.INGESTION_RUNS
        SET 
            FECHA_FIN = %s,
            DURACION_SEGUNDOS = %s,
            ESTADO = %s,
            FILAS_LEIDAS = %s,
            FILAS_CARGADAS = %s,
            FILAS_RECHAZADAS = %s,
            BYTES_PROCESADOS = %s,
            ERROR_MESSAGE = %s,
            ERROR_STACK = %s,
            UPDATED_AT = CURRENT_TIMESTAMP()
        WHERE EXECUTION_ID = %s
        """
        
        # Capturar stack trace si hay error
        error_stack = None
        if estado == 'FAILED' and error_message:
            error_stack = traceback.format_exc()
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(sql, (
                datetime.now(),
                duracion,
                estado,
                filas_leidas,
                filas_cargadas,
                filas_rechazadas,
                bytes_procesados,
                error_message,
                error_stack,
                execution_id
            ))
            cursor.close()
            
            # Log según estado
            emoji = "✅" if estado == 'SUCCESS' else "❌"
            logger.info(
                f"{emoji} Ejecución finalizada - ID: {execution_id[:8]}... "
                f"Estado: {estado}, Filas: {filas_cargadas:,}, "
                f"Duración: {duracion:.1f}s"
            )
            
            # Limpiar cache
            if execution_id in self.executions:
                del self.executions[execution_id]
                
        except Exception as e:
            logger.error(f"❌ Error registrando fin de ejecución: {e}")
            # No fallar el proceso
    
    def register_data_quality(
        self,
        execution_id: str,
        tabla: str,
        regla_id: str,
        regla_tipo: str,
        filas_evaluadas: int,
        filas_con_error: int,
        columna: Optional[str] = None,
        severidad: str = 'WARNING',
        valores_invalidos: Optional[List] = None
    ):
        """
        Registra resultado de validación de calidad
        
        Args:
            execution_id: UUID de la ejecución padre
            tabla: Tabla validada
            regla_id: ID de la regla aplicada
            regla_tipo: NULL_CHECK, RANGE, UNIQUE, etc.
            filas_evaluadas: Total de filas evaluadas
            filas_con_error: Filas que fallaron
            columna: Columna validada (opcional)
            severidad: ERROR, WARNING, INFO
            valores_invalidos: Ejemplos de valores inválidos
        """
        dq_id = str(uuid.uuid4())
        estado = 'PASS' if filas_con_error == 0 else 'FAIL'
        
        valores_array = valores_invalidos[:10] if valores_invalidos else []
        
        sql = """
        INSERT INTO DEV_LND.METADATA.DATA_QUALITY_RESULTS (
            DQ_ID,
            EXECUTION_ID,
            TABLA,
            COLUMNA,
            REGLA_ID,
            REGLA_TIPO,
            FILAS_EVALUADAS,
            FILAS_CON_ERROR,
            VALORES_INVALIDOS,
            SEVERIDAD,
            ESTADO
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
        )
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(sql, (
                dq_id,
                execution_id,
                tabla,
                columna,
                regla_id,
                regla_tipo,
                filas_evaluadas,
                filas_con_error,
                valores_array,
                severidad,
                estado
            ))
            cursor.close()
            
            logger.info(
                f"📊 Calidad registrada - Regla: {regla_id}, "
                f"Estado: {estado}, Errores: {filas_con_error}/{filas_evaluadas}"
            )
            
        except Exception as e:
            logger.error(f"❌ Error registrando calidad de datos: {e}")
    
    def register_lineage(
        self,
        execution_id: str,
        tipo_origen: str,
        origen_path: str,
        destino_tabla: str,
        transformaciones: Optional[List[str]] = None,
        filas_origen: Optional[int] = None,
        filas_destino: Optional[int] = None
    ):
        """
        Registra lineage (trazabilidad) de datos
        
        Args:
            execution_id: UUID de la ejecución
            tipo_origen: CSV, SQL_SERVER, API, etc.
            origen_path: Path del archivo o tabla origen
            destino_tabla: Tabla destino en Snowflake
            transformaciones: Lista de transformaciones aplicadas
            filas_origen: Filas en origen
            filas_destino: Filas en destino
        """
        lineage_id = str(uuid.uuid4())
        
        transformaciones_array = transformaciones if transformaciones else []
        
        # Extraer database y schema de la conexión
        database = 'DEV_LND'  # Por defecto
        schema = f'_ERP_{self.pais}'
        
        sql = """
        INSERT INTO DEV_LND.METADATA.DATA_LINEAGE (
            LINEAGE_ID,
            EXECUTION_ID,
            TIPO_ORIGEN,
            ORIGEN_PATH,
            DESTINO_DATABASE,
            DESTINO_SCHEMA,
            DESTINO_TABLA,
            TRANSFORMACIONES,
            FILAS_ORIGEN,
            FILAS_DESTINO
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
        )
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(sql, (
                lineage_id,
                execution_id,
                tipo_origen,
                origen_path,
                database,
                schema,
                destino_tabla,
                transformaciones_array,
                filas_origen,
                filas_destino
            ))
            cursor.close()
            
            logger.info(
                f"🔗 Lineage registrado - Origen: {origen_path[:50]}... → "
                f"Destino: {destino_tabla}"
            )
            
        except Exception as e:
            logger.error(f"❌ Error registrando lineage: {e}")
    
    def _get_git_sha(self) -> str:
        """Obtiene hash del último commit Git"""
        try:
            import subprocess
            sha = subprocess.check_output(
                ['git', 'rev-parse', 'HEAD'],
                stderr=subprocess.DEVNULL,
                cwd='C:/Ciencia de Datos'
            ).decode('ascii').strip()
            return sha
        except:
            return 'NO_GIT'
    
    def _get_rules_hash(self) -> str:
        """Calcula MD5 hash de archivos de reglas"""
        try:
            import hashlib
            import glob
            
            files = glob.glob('C:/Ciencia de Datos/agentes/*.csv')
            if not files:
                return 'NO_RULES'
            
            combined = ''
            for f in sorted(files):
                try:
                    with open(f, 'rb') as file:
                        combined += hashlib.md5(file.read()).hexdigest()
                except:
                    pass
            
            if combined:
                return hashlib.md5(combined.encode()).hexdigest()
            else:
                return 'NO_RULES'
        except:
            return 'ERROR'


if __name__ == "__main__":
    # Test (requiere conexión Snowflake activa)
    print("Metadata Tracker Test")
    print("Para probar, usar con conexión Snowflake real")
    print("\nEjemplo de uso:")
    print("""
    from utils.secret_manager import get_snowflake_connection
    from utils.metadata_tracker import MetadataTracker
    
    conn = get_snowflake_connection('CHI')
    tracker = MetadataTracker(conn, 'CHI')
    
    exec_id = tracker.start_execution('MI_TABLA')
    # ... proceso ETL ...
    tracker.end_execution(exec_id, 'SUCCESS', filas_cargadas=1000)
    """)
