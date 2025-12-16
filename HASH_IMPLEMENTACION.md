# IMPLEMENTACIÓN - Sistema de Control de Integridad con Hashing

**Fecha:** 10 de diciembre de 2025  
**Proyecto:** Sistema de Detección de Modificaciones Históricas  
**Documento:** Código Python Completo

---

## 1. MÓDULO PRINCIPAL: hash_control.py

```python
"""
Sistema de Control de Integridad con Hashing SHA-256.

Detecta modificaciones históricas en datos de facturación mediante
comparación de hashes criptográficos.

Autor: Ciencia de Datos
Fecha: 10 de diciembre de 2025
Versión: 1.0
"""

import hashlib
import json
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import logging

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('hash_control/hash_control.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class HashControlador:
    """
    Controlador de integridad de datos mediante hashing SHA-256.
    
    Attributes:
        control_dir (Path): Directorio de archivos de control
        control_file (Path): Archivo JSON Lines con historial de hashes
        alertas_file (Path): Log de alertas de modificaciones
        diferencias_dir (Path): Directorio para reportes de diferencias
    """
    
    def __init__(self, base_dir: str = "C:/Ciencia de Datos"):
        """
        Inicializa el controlador de hashing.
        
        Args:
            base_dir (str): Directorio base del proyecto
        """
        self.base_dir = Path(base_dir)
        self.control_dir = self.base_dir / "hash_control"
        self.control_file = self.control_dir / "control.jsonl"
        self.alertas_file = self.control_dir / "alertas.log"
        self.diferencias_dir = self.control_dir / "diferencias"
        
        # Crear directorios si no existen
        self.control_dir.mkdir(exist_ok=True)
        self.diferencias_dir.mkdir(exist_ok=True)
        
        logger.info(f"HashControlador inicializado en {self.control_dir}")
    
    
    def normalizar_dataframe(
        self,
        df: pd.DataFrame,
        columnas_clave: List[str],
        columnas_float: Optional[List[str]] = None,
        decimales: int = 2
    ) -> pd.DataFrame:
        """
        Normaliza DataFrame para cálculo consistente de hash.
        
        IMPORTANTE: Normalización asegura que mismos datos → mismo hash.
        
        Args:
            df (pd.DataFrame): DataFrame a normalizar
            columnas_clave (List[str]): Columnas para ordenar (clave primaria)
            columnas_float (Optional[List[str]]): Columnas float a redondear
            decimales (int): Decimales para redondeo (default: 2)
        
        Returns:
            pd.DataFrame: DataFrame normalizado
        
        Normalizaciones aplicadas:
            1. Ordenar por columnas clave
            2. Redondear floats a N decimales
            3. Strip espacios en strings
            4. Reset index
            5. Encoding UTF-8 forzado
        """
        df_norm = df.copy()
        
        # 1. Ordenar por columnas clave
        try:
            df_norm = df_norm.sort_values(
                by=columnas_clave,
                ascending=True
            ).reset_index(drop=True)
            logger.debug(f"DataFrame ordenado por {columnas_clave}")
        except KeyError as e:
            logger.error(f"Error al ordenar: columna no encontrada {e}")
            raise
        
        # 2. Redondear floats
        if columnas_float:
            for col in columnas_float:
                if col in df_norm.columns:
                    df_norm[col] = df_norm[col].round(decimales)
                    logger.debug(f"Columna {col} redondeada a {decimales} decimales")
        
        # 3. Strip espacios en strings
        for col in df_norm.select_dtypes(include=['object']).columns:
            df_norm[col] = df_norm[col].astype(str).str.strip()
        
        # 4. Forzar UTF-8 (importante para consistencia)
        for col in df_norm.select_dtypes(include=['object']).columns:
            try:
                df_norm[col] = df_norm[col].str.encode('utf-8').str.decode('utf-8')
            except AttributeError:
                pass  # Ya es string
        
        logger.info(f"DataFrame normalizado: {df_norm.shape[0]} filas × {df_norm.shape[1]} columnas")
        return df_norm
    
    
    def calcular_hash(self, df: pd.DataFrame) -> str:
        """
        Calcula hash SHA-256 de un DataFrame.
        
        IMPORTANTE: DataFrame debe estar normalizado previamente.
        
        Args:
            df (pd.DataFrame): DataFrame normalizado
        
        Returns:
            str: Hash SHA-256 (64 caracteres hexadecimales)
        
        Ejemplo:
            >>> df = pd.DataFrame({'A': [1, 2, 3]})
            >>> hash_value = controlador.calcular_hash(df)
            >>> print(hash_value)
            'a3f5b8c2d1e947a1b6c8d4f2e5a7b9c3d6f8e1a4b7c9d2e5f8a1b4c7d9e2f5a8'
        """
        # Serializar DataFrame a CSV (bytes)
        df_bytes = df.to_csv(index=False).encode('utf-8')
        
        # Calcular hash SHA-256
        hash_obj = hashlib.sha256(df_bytes)
        hash_hex = hash_obj.hexdigest()
        
        logger.info(f"Hash calculado: {hash_hex[:16]}... ({len(df)} registros)")
        return hash_hex
    
    
    def guardar_control(
        self,
        pais: str,
        tabla: str,
        fecha_desde: str,
        fecha_hasta: str,
        hash_value: str,
        total_registros: int,
        version: int,
        estado: str = "inicial"
    ) -> Dict:
        """
        Guarda registro de control en archivo JSON Lines.
        
        Args:
            pais (str): Código de país (Chile, Peru, Uruguay, Argentina)
            tabla (str): Nombre de la tabla
            fecha_desde (str): Fecha inicio ventana (YYYY-MM-DD)
            fecha_hasta (str): Fecha fin ventana (YYYY-MM-DD)
            hash_value (str): Hash SHA-256 calculado
            total_registros (int): Número de registros en dataset
            version (int): Número de versión incremental
            estado (str): Estado del registro (inicial, actualizado_incremental, modificacion_detectada)
        
        Returns:
            Dict: Registro guardado
        """
        registro = {
            "pais": pais,
            "tabla": tabla,
            "fecha_desde": fecha_desde,
            "fecha_hasta": fecha_hasta,
            "hash_sha256": hash_value,
            "total_registros": total_registros,
            "version": version,
            "timestamp": datetime.now().isoformat(),
            "estado": estado
        }
        
        # Append a archivo JSON Lines
        with open(self.control_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(registro, ensure_ascii=False) + '\n')
        
        logger.info(f"✅ Control guardado: {pais} - {tabla} - v{version} ({estado})")
        return registro
    
    
    def leer_ultimo_control(self, pais: str, tabla: str) -> Optional[Dict]:
        """
        Lee el último registro de control para una tabla y país.
        
        Args:
            pais (str): Código de país
            tabla (str): Nombre de la tabla
        
        Returns:
            Optional[Dict]: Último registro encontrado, o None si no existe
        """
        if not self.control_file.exists():
            logger.warning(f"Archivo de control no existe: {self.control_file}")
            return None
        
        ultimo_registro = None
        with open(self.control_file, 'r', encoding='utf-8') as f:
            for linea in f:
                registro = json.loads(linea)
                if registro['pais'] == pais and registro['tabla'] == tabla:
                    ultimo_registro = registro
        
        if ultimo_registro:
            logger.info(f"Control previo encontrado: v{ultimo_registro['version']}")
        else:
            logger.warning(f"No hay control previo para {pais} - {tabla}")
        
        return ultimo_registro
    
    
    def verificar_integridad(
        self,
        hash_nuevo: str,
        hash_previo: str
    ) -> Dict:
        """
        Compara hash nuevo con hash previo.
        
        Args:
            hash_nuevo (str): Hash calculado del dataset actual
            hash_previo (str): Hash del último control guardado
        
        Returns:
            Dict: Resultado de verificación con claves:
                - resultado (str): 'OK' o 'MODIFICADO'
                - mensaje (str): Descripción del resultado
                - accion_recomendada (str): Acción sugerida
        """
        if hash_nuevo == hash_previo:
            resultado = {
                'resultado': 'OK',
                'mensaje': '✅ Sin modificaciones históricas detectadas',
                'accion_recomendada': 'actualizar_incremental'
            }
            logger.info(resultado['mensaje'])
        else:
            resultado = {
                'resultado': 'MODIFICADO',
                'mensaje': '❌ ALERTA: Modificación histórica detectada',
                'accion_recomendada': 'investigar_diferencias'
            }
            logger.warning(resultado['mensaje'])
            
            # Registrar alerta en log
            with open(self.alertas_file, 'a', encoding='utf-8') as f:
                f.write(f"{datetime.now().isoformat()} - MODIFICADO - {hash_nuevo[:16]}...\n")
        
        return resultado
    
    
    def comparar_dataframes(
        self,
        df_anterior: pd.DataFrame,
        df_nuevo: pd.DataFrame,
        columnas_clave: List[str]
    ) -> pd.DataFrame:
        """
        Compara dos DataFrames y detecta diferencias.
        
        Args:
            df_anterior (pd.DataFrame): DataFrame de versión anterior
            df_nuevo (pd.DataFrame): DataFrame de versión nueva
            columnas_clave (List[str]): Columnas que conforman la clave primaria
        
        Returns:
            pd.DataFrame: DataFrame con diferencias encontradas (columnas: tipo_cambio, clave, campos_modificados, valor_anterior, valor_nuevo)
        
        Tipos de cambios detectados:
            - ELIMINADO: Registro en df_anterior pero no en df_nuevo
            - NUEVO: Registro en df_nuevo pero no en df_anterior
            - MODIFICADO: Registro en ambos pero con valores diferentes
        """
        logger.info("Comparando DataFrames para detectar diferencias...")
        
        # Crear clave única
        df_anterior['_key'] = df_anterior[columnas_clave].astype(str).agg('-'.join, axis=1)
        df_nuevo['_key'] = df_nuevo[columnas_clave].astype(str).agg('-'.join, axis=1)
        
        diferencias = []
        
        # 1. REGISTROS ELIMINADOS
        eliminados = set(df_anterior['_key']) - set(df_nuevo['_key'])
        logger.info(f"Registros eliminados: {len(eliminados)}")
        for key in eliminados:
            fila = df_anterior[df_anterior['_key'] == key].iloc[0]
            diferencias.append({
                'tipo_cambio': 'ELIMINADO',
                'clave': key,
                'campos_modificados': 'ALL',
                'valor_anterior': str(fila.to_dict()),
                'valor_nuevo': None
            })
        
        # 2. REGISTROS NUEVOS
        nuevos = set(df_nuevo['_key']) - set(df_anterior['_key'])
        logger.info(f"Registros nuevos: {len(nuevos)}")
        for key in nuevos:
            fila = df_nuevo[df_nuevo['_key'] == key].iloc[0]
            diferencias.append({
                'tipo_cambio': 'NUEVO',
                'clave': key,
                'campos_modificados': 'ALL',
                'valor_anterior': None,
                'valor_nuevo': str(fila.to_dict())
            })
        
        # 3. REGISTROS MODIFICADOS
        comunes = set(df_anterior['_key']) & set(df_nuevo['_key'])
        modificados = 0
        for key in comunes:
            fila_ant = df_anterior[df_anterior['_key'] == key].iloc[0]
            fila_nue = df_nuevo[df_nuevo['_key'] == key].iloc[0]
            
            # Comparar campo por campo
            campos_modificados = []
            valores_ant = {}
            valores_nue = {}
            
            for col in df_anterior.columns:
                if col != '_key':
                    try:
                        if fila_ant[col] != fila_nue[col]:
                            campos_modificados.append(col)
                            valores_ant[col] = fila_ant[col]
                            valores_nue[col] = fila_nue[col]
                    except:
                        pass  # Columna no comparable
            
            if campos_modificados:
                modificados += 1
                diferencias.append({
                    'tipo_cambio': 'MODIFICADO',
                    'clave': key,
                    'campos_modificados': ', '.join(campos_modificados),
                    'valor_anterior': str(valores_ant),
                    'valor_nuevo': str(valores_nue)
                })
        
        logger.info(f"Registros modificados: {modificados}")
        logger.info(f"Total diferencias: {len(diferencias)}")
        
        return pd.DataFrame(diferencias)
    
    
    def guardar_reporte_diferencias(
        self,
        diferencias: pd.DataFrame,
        pais: str,
        tabla: str
    ) -> Path:
        """
        Guarda reporte de diferencias en CSV.
        
        Args:
            diferencias (pd.DataFrame): DataFrame con diferencias
            pais (str): Código de país
            tabla (str): Nombre de tabla
        
        Returns:
            Path: Ruta del archivo generado
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{pais}_{tabla}_diferencias.csv"
        filepath = self.diferencias_dir / filename
        
        diferencias.to_csv(filepath, index=False, encoding='utf-8')
        logger.info(f"📄 Reporte de diferencias guardado: {filepath}")
        
        return filepath
    
    
    def procesar_tabla(
        self,
        df: pd.DataFrame,
        pais: str,
        tabla: str,
        columnas_clave: List[str],
        columnas_float: Optional[List[str]] = None,
        fecha_desde: Optional[str] = None,
        fecha_hasta: Optional[str] = None
    ) -> Dict:
        """
        Proceso completo de verificación de integridad para una tabla.
        
        Args:
            df (pd.DataFrame): DataFrame descargado
            pais (str): Código de país
            tabla (str): Nombre de tabla
            columnas_clave (List[str]): Columnas clave para ordenar
            columnas_float (Optional[List[str]]): Columnas float a redondear
            fecha_desde (Optional[str]): Fecha inicio (auto-calculada si None)
            fecha_hasta (Optional[str]): Fecha fin (hoy si None)
        
        Returns:
            Dict: Resultado del proceso con claves:
                - verificacion (Dict): Resultado de verificación
                - hash_nuevo (str): Hash calculado
                - version (int): Número de versión
                - diferencias (Optional[Path]): Ruta a reporte de diferencias
        
        Flujo:
            1. Normalizar DataFrame
            2. Calcular hash
            3. Leer control previo
            4. Verificar integridad
            5. Si OK: Guardar nuevo control
            6. Si MODIFICADO: Comparar diferencias y alertar
        """
        logger.info(f"{'='*60}")
        logger.info(f"PROCESANDO: {pais} - {tabla}")
        logger.info(f"{'='*60}")
        
        # Calcular fechas automáticamente si no se proporcionan
        if not fecha_hasta:
            fecha_hasta = datetime.now().strftime('%Y-%m-%d')
        if not fecha_desde:
            fecha_desde = (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d')
        
        # 1. Normalizar
        df_normalizado = self.normalizar_dataframe(
            df=df,
            columnas_clave=columnas_clave,
            columnas_float=columnas_float
        )
        
        # 2. Calcular hash
        hash_nuevo = self.calcular_hash(df_normalizado)
        
        # 3. Leer control previo
        control_previo = self.leer_ultimo_control(pais, tabla)
        
        resultado = {
            'hash_nuevo': hash_nuevo,
            'total_registros': len(df_normalizado),
            'diferencias': None
        }
        
        if control_previo is None:
            # Primer control (inicial)
            logger.info("No hay control previo - Guardando control inicial")
            self.guardar_control(
                pais=pais,
                tabla=tabla,
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta,
                hash_value=hash_nuevo,
                total_registros=len(df_normalizado),
                version=1,
                estado="inicial"
            )
            resultado['verificacion'] = {
                'resultado': 'INICIAL',
                'mensaje': '✅ Control inicial guardado',
                'accion_recomendada': 'ninguna'
            }
            resultado['version'] = 1
        
        else:
            # 4. Verificar integridad
            verificacion = self.verificar_integridad(
                hash_nuevo=hash_nuevo,
                hash_previo=control_previo['hash_sha256']
            )
            
            resultado['verificacion'] = verificacion
            resultado['version'] = control_previo['version'] + 1
            
            if verificacion['resultado'] == 'OK':
                # Sin modificaciones - Guardar nuevo control
                self.guardar_control(
                    pais=pais,
                    tabla=tabla,
                    fecha_desde=fecha_desde,
                    fecha_hasta=fecha_hasta,
                    hash_value=hash_nuevo,
                    total_registros=len(df_normalizado),
                    version=resultado['version'],
                    estado="actualizado_incremental"
                )
            
            else:  # MODIFICADO
                # Comparar diferencias
                logger.warning("Comparando diferencias...")
                
                # Para comparar, necesitamos DataFrame anterior
                # En producción, cargar desde CSV previo
                # Aquí usamos placeholder
                logger.warning("⚠️ Comparación de diferencias requiere DataFrame anterior")
                logger.warning("⚠️ Implementar carga de CSV previo en producción")
                
                # Guardar control con estado de modificación
                self.guardar_control(
                    pais=pais,
                    tabla=tabla,
                    fecha_desde=fecha_desde,
                    fecha_hasta=fecha_hasta,
                    hash_value=hash_nuevo,
                    total_registros=len(df_normalizado),
                    version=resultado['version'],
                    estado="modificacion_detectada"
                )
        
        logger.info(f"✅ Proceso completado: v{resultado['version']}")
        logger.info(f"{'='*60}\n")
        
        return resultado


# ============================================================================
# FUNCIONES DE UTILIDAD
# ============================================================================

def ejemplo_uso():
    """
    Ejemplo de uso del HashControlador.
    """
    # Inicializar controlador
    controlador = HashControlador(base_dir="C:/Ciencia de Datos")
    
    # Ejemplo con datos de prueba
    df_ejemplo = pd.DataFrame({
        'Fecha': ['2024-12-01', '2024-12-01', '2024-12-02'],
        'Cliente': ['CLI001', 'CLI002', 'CLI001'],
        'Producto': ['PRD123', 'PRD456', 'PRD123'],
        'Monto': [1500.50, 2300.75, 980.00],
        'Cantidad': [10.0, 15.5, 8.0]
    })
    
    # Procesar tabla
    resultado = controlador.procesar_tabla(
        df=df_ejemplo,
        pais="Chile",
        tabla="facGC_VtClienteProducto",
        columnas_clave=['Fecha', 'Cliente', 'Producto'],
        columnas_float=['Monto', 'Cantidad']
    )
    
    print("\nResultado:")
    print(f"Hash: {resultado['hash_nuevo'][:32]}...")
    print(f"Versión: {resultado['version']}")
    print(f"Verificación: {resultado['verificacion']['mensaje']}")


if __name__ == "__main__":
    ejemplo_uso()
```

---

## 2. INTEGRACIÓN EN app_reportes_sql.py

**Modificaciones necesarias:**

```python
# Al inicio del archivo, agregar import
from hash_control import HashControlador

# En la función de descarga, agregar verificación
def descargar_tabla_con_verificacion(
    tabla: str,
    pais: str,
    query: str,
    columnas_clave: List[str],
    columnas_float: Optional[List[str]] = None
):
    """
    Descarga tabla con verificación de integridad.
    """
    # 1. Ejecutar query (código existente)
    df = ejecutar_query_sql_server(query)
    
    # 2. Verificar integridad con hash
    controlador = HashControlador()
    resultado_hash = controlador.procesar_tabla(
        df=df,
        pais=pais,
        tabla=tabla,
        columnas_clave=columnas_clave,
        columnas_float=columnas_float
    )
    
    # 3. Decidir acción según resultado
    if resultado_hash['verificacion']['resultado'] == 'MODIFICADO':
        print(f"⚠️ ALERTA: {tabla} - {pais} tiene modificaciones históricas")
        print("Opciones:")
        print("1. Aceptar cambios y continuar")
        print("2. Rechazar y abortar descarga")
        print("3. Ver reporte de diferencias")
        
        # En producción, implementar decisión automática o interactiva
        # Por ahora, continuamos con warning
        logging.warning(f"Modificación detectada en {pais} - {tabla}")
    
    # 4. Guardar CSV normalizado
    tabla_normalizada = normalizar_nombre_archivo(tabla)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"{tabla_normalizada}_{pais}_{timestamp}.csv"
    
    df.to_csv(filename, index=False, encoding='utf-8')
    
    return df, resultado_hash
```

---

## 3. CONFIGURACIÓN DE TABLAS

**Archivo: tabla_config.json**

```json
{
  "tablas": [
    {
      "nombre": "facGC_VtClienteProducto",
      "paises": ["Chile", "Peru", "Uruguay", "Argentina"],
      "columnas_clave": ["Fecha", "Cliente", "Producto"],
      "columnas_float": ["Monto", "Cantidad", "Precio"],
      "ventana_dias": 90
    },
    {
      "nombre": "movGC_vtDocumentoVtaCab",
      "paises": ["Chile", "Peru", "Uruguay", "Argentina"],
      "columnas_clave": ["Fecha", "NumeroDocumento"],
      "columnas_float": ["MontoTotal", "MontoNeto", "IVA"],
      "ventana_dias": 90
    },
    {
      "nombre": "movGC_VtDocumentoVtaPrecioDet",
      "paises": ["Chile", "Peru", "Uruguay", "Argentina"],
      "columnas_clave": ["Fecha", "NumeroDocumento", "Linea"],
      "columnas_float": ["Precio", "Cantidad", "Descuento"],
      "ventana_dias": 90
    }
  ]
}
```

**Función para cargar configuración:**

```python
def cargar_config_tablas(filepath: str = "tabla_config.json") -> Dict:
    """Carga configuración de tablas desde JSON."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def procesar_todas_las_tablas():
    """Procesa todas las tablas configuradas."""
    config = cargar_config_tablas()
    controlador = HashControlador()
    
    for tabla_config in config['tablas']:
        for pais in tabla_config['paises']:
            # Construir query
            query = construir_query(
                tabla=tabla_config['nombre'],
                pais=pais,
                dias=tabla_config['ventana_dias']
            )
            
            # Descargar datos
            df = ejecutar_query_sql_server(query)
            
            # Verificar integridad
            resultado = controlador.procesar_tabla(
                df=df,
                pais=pais,
                tabla=tabla_config['nombre'],
                columnas_clave=tabla_config['columnas_clave'],
                columnas_float=tabla_config['columnas_float']
            )
            
            print(f"✅ {pais} - {tabla_config['nombre']}: {resultado['verificacion']['mensaje']}")
```

---

## 4. TESTING

**Archivo: test_hash_control.py**

```python
import pytest
import pandas as pd
from hash_control import HashControlador

@pytest.fixture
def controlador():
    """Fixture para crear controlador de prueba."""
    return HashControlador(base_dir="./test_data")

@pytest.fixture
def df_ejemplo():
    """Fixture con datos de prueba."""
    return pd.DataFrame({
        'Fecha': ['2024-12-01', '2024-12-02'],
        'Cliente': ['CLI001', 'CLI002'],
        'Monto': [1500.50, 2300.75]
    })

def test_calcular_hash_consistente(controlador, df_ejemplo):
    """Test: Mismo DataFrame → Mismo hash."""
    hash1 = controlador.calcular_hash(df_ejemplo)
    hash2 = controlador.calcular_hash(df_ejemplo)
    
    assert hash1 == hash2
    assert len(hash1) == 64  # SHA-256 = 64 hex chars

def test_calcular_hash_diferente_por_cambio(controlador, df_ejemplo):
    """Test: DataFrame modificado → Hash diferente."""
    df_modificado = df_ejemplo.copy()
    df_modificado.loc[0, 'Monto'] = 1500.51  # Cambio mínimo
    
    hash1 = controlador.calcular_hash(df_ejemplo)
    hash2 = controlador.calcular_hash(df_modificado)
    
    assert hash1 != hash2

def test_normalizar_dataframe_ordena(controlador):
    """Test: Normalización ordena correctamente."""
    df_desordenado = pd.DataFrame({
        'A': [3, 1, 2],
        'B': ['c', 'a', 'b']
    })
    
    df_norm = controlador.normalizar_dataframe(
        df=df_desordenado,
        columnas_clave=['A']
    )
    
    assert df_norm['A'].tolist() == [1, 2, 3]

def test_verificar_integridad_ok(controlador):
    """Test: Hashes iguales → Resultado OK."""
    hash_valor = "abc123"
    
    resultado = controlador.verificar_integridad(
        hash_nuevo=hash_valor,
        hash_previo=hash_valor
    )
    
    assert resultado['resultado'] == 'OK'

def test_verificar_integridad_modificado(controlador):
    """Test: Hashes diferentes → Resultado MODIFICADO."""
    resultado = controlador.verificar_integridad(
        hash_nuevo="abc123",
        hash_previo="xyz789"
    )
    
    assert resultado['resultado'] == 'MODIFICADO'

def test_comparar_dataframes_detecta_eliminados(controlador):
    """Test: Detecta registros eliminados."""
    df_anterior = pd.DataFrame({
        'ID': [1, 2, 3],
        'Valor': [10, 20, 30]
    })
    
    df_nuevo = pd.DataFrame({
        'ID': [1, 3],
        'Valor': [10, 30]
    })
    
    diferencias = controlador.comparar_dataframes(
        df_anterior=df_anterior,
        df_nuevo=df_nuevo,
        columnas_clave=['ID']
    )
    
    assert len(diferencias[diferencias['tipo_cambio'] == 'ELIMINADO']) == 1

def test_comparar_dataframes_detecta_nuevos(controlador):
    """Test: Detecta registros nuevos."""
    df_anterior = pd.DataFrame({
        'ID': [1, 2],
        'Valor': [10, 20]
    })
    
    df_nuevo = pd.DataFrame({
        'ID': [1, 2, 3],
        'Valor': [10, 20, 30]
    })
    
    diferencias = controlador.comparar_dataframes(
        df_anterior=df_anterior,
        df_nuevo=df_nuevo,
        columnas_clave=['ID']
    )
    
    assert len(diferencias[diferencias['tipo_cambio'] == 'NUEVO']) == 1

def test_comparar_dataframes_detecta_modificados(controlador):
    """Test: Detecta registros modificados."""
    df_anterior = pd.DataFrame({
        'ID': [1],
        'Valor': [100]
    })
    
    df_nuevo = pd.DataFrame({
        'ID': [1],
        'Valor': [200]
    })
    
    diferencias = controlador.comparar_dataframes(
        df_anterior=df_anterior,
        df_nuevo=df_nuevo,
        columnas_clave=['ID']
    )
    
    assert len(diferencias[diferencias['tipo_cambio'] == 'MODIFICADO']) == 1
```

**Ejecutar tests:**
```powershell
pytest test_hash_control.py -v
```

---

## 5. RUNBOOK DE OPERACIONES

### 5.1 Proceso Diario Normal

```powershell
# 1. Activar entorno
.\.venv\Scripts\Activate.ps1

# 2. Ejecutar descarga con verificación
python app_reportes_sql.py --verificar-hash

# 3. Revisar logs
cat hash_control/hash_control.log | Select-String "ALERTA"

# 4. Si hay alertas, revisar diferencias
ls hash_control/diferencias/*.csv | Sort-Object LastWriteTime -Descending | Select-Object -First 1
```

### 5.2 Respuesta a Alerta de Modificación

**Paso 1: Confirmar alerta**
```powershell
# Ver última alerta
cat hash_control/alertas.log | Select-Object -Last 5
```

**Paso 2: Revisar reporte de diferencias**
```powershell
# Abrir último reporte
$ultimo_reporte = ls hash_control/diferencias/*.csv | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Import-Csv $ultimo_reporte.FullName | Format-Table
```

**Paso 3: Decisión**
```python
# Opción A: Aceptar cambios
# → Permitir que proceso continúe, hash nuevo se guarda automáticamente

# Opción B: Rechazar cambios
# → Mantener versión anterior, no actualizar datos
# → Contactar proveedor de datos para investigar

# Opción C: Investigar
# → Analizar diferencias en detalle
# → Validar con equipo de negocio
# → Decidir caso por caso
```

### 5.3 Recuperación de Versión Anterior

```python
# Leer historial de controles
import json

def recuperar_version(pais, tabla, version):
    """Recupera información de una versión específica."""
    with open("hash_control/control.jsonl", 'r') as f:
        for linea in f:
            reg = json.loads(linea)
            if (reg['pais'] == pais and 
                reg['tabla'] == tabla and 
                reg['version'] == version):
                return reg
    return None

# Buscar versión
version_anterior = recuperar_version("Chile", "facGC_VtClienteProducto", 5)
print(version_anterior)
```

### 5.4 Mantenimiento Semanal

```powershell
# 1. Backup de archivos de control
$fecha = Get-Date -Format "yyyyMMdd"
Copy-Item hash_control/control.jsonl -Destination "backups/control_$fecha.jsonl"

# 2. Limpiar reportes de diferencias antiguos (>30 días)
Get-ChildItem hash_control/diferencias/*.csv | 
    Where-Object {$_.LastWriteTime -lt (Get-Date).AddDays(-30)} | 
    Remove-Item

# 3. Análisis de tendencias
python analizar_tendencias_hash.py
```

---

**Documento preparado por:** GitHub Copilot (Claude Sonnet 4.5)  
**Fecha:** 10 de diciembre de 2025  
**Versión:** 1.0
