"""
Sistema de Control de Integridad con Hashing SHA-256.

Módulo reutilizable para detectar modificaciones históricas en datos
mediante comparación de hashes criptográficos.

Uso:
    from hashados.hash_control import HashControlador
    
    controlador = HashControlador()
    resultado = controlador.procesar_tabla(
        df=mi_dataframe,
        pais="Chile",
        tabla="MiTabla",
        columnas_clave=['Fecha', 'ID']
    )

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
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from functools import lru_cache
import shutil

# Importar configuración centralizada
try:
    from config import ConfiguracionHash, obtener_configuracion
except ImportError:
    ConfiguracionHash = None
    obtener_configuracion = None

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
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
    
    Ejemplo:
        >>> controlador = HashControlador()
        >>> df = pd.DataFrame({'A': [1, 2, 3], 'B': [10, 20, 30]})
        >>> resultado = controlador.procesar_tabla(
        ...     df=df,
        ...     pais="Chile",
        ...     tabla="Ventas",
        ...     columnas_clave=['A']
        ... )
        >>> print(resultado['verificacion']['mensaje'])
        ✅ Control inicial guardado
    """
    
    def __init__(
        self, 
        base_dir: Optional[str] = None,
        config_file: Optional[str] = None,
        backup_automatico: Optional[bool] = None,
        notificaciones_email: Optional[bool] = None,
        usar_config_centralizada: bool = True
    ):
        """
        Inicializa el controlador de hashing.
        
        Args:
            base_dir (Optional[str]): Directorio base del proyecto
                                     Si None, usa configuración centralizada o default
            config_file (Optional[str]): Ruta a config_tablas.json
            backup_automatico (Optional[bool]): Si True, crea backup antes de cada guardado.
                                                 Si None, lee de configuración
            notificaciones_email (Optional[bool]): Si True, envía emails en modificaciones.
                                                    Si None, lee de configuración
            usar_config_centralizada (bool): Si True, usa config.py centralizada
                                            Si False, usa configuración legacy
        """
        # Usar configuración centralizada si está disponible
        if usar_config_centralizada and ConfiguracionHash:
            self.config = obtener_configuracion(
                base_dir=base_dir,
                config_file=config_file
            )
            self._inicializar_desde_config(backup_automatico, notificaciones_email)
        else:
            # Fallback a configuración legacy
            self._inicializar_legacy(base_dir, backup_automatico, notificaciones_email)
        
        # Cache de hashes en memoria
        self._hash_cache = {}
        self._cache_lock = threading.Lock()
        
        logger.info(f"HashControlador inicializado en {self.control_dir}")
        logger.info(f"Backup automático: {'✅ ACTIVADO' if self.backup_automatico else '❌ DESACTIVADO'}")
        logger.info(f"Notificaciones email: {'✅ ACTIVADAS' if self.notificaciones_email else '❌ DESACTIVADAS'}")
    
    def _inicializar_desde_config(
        self,
        backup_automatico: Optional[bool],
        notificaciones_email: Optional[bool]
    ):
        """Inicializa usando configuración centralizada."""
        # Directorios desde config
        self.base_dir = self.config.base_dir
        self.control_dir = self.config.control_dir
        self.control_file = self.config.control_file
        self.alertas_file = self.config.alertas_file
        self.diferencias_dir = self.config.diferencias_dir
        self.backup_dir = self.config.backup_dir
        
        # Opciones (parámetro > config)
        if backup_automatico is not None:
            self.backup_automatico = backup_automatico
        else:
            self.backup_automatico = self.config.backup_automatico
        
        if notificaciones_email is not None:
            self.notificaciones_email = notificaciones_email
        else:
            self.notificaciones_email = self.config.email_enabled
        
        # Inicializar notificador
        self._inicializar_notificador()
    
    def _inicializar_legacy(
        self,
        base_dir: Optional[str],
        backup_automatico: Optional[bool],
        notificaciones_email: Optional[bool]
    ):
        """Inicializa usando configuración legacy (backward compatibility)."""
        self.config = None
        base_dir = base_dir or "C:/Ciencia de Datos/hashados"
        
        self.base_dir = Path(base_dir)
        self.control_dir = self.base_dir / "control"
        self.control_file = self.control_dir / "control.jsonl"
        self.alertas_file = self.control_dir / "alertas.log"
        self.diferencias_dir = self.control_dir / "diferencias"
        self.backup_dir = self.control_dir / "backups"
        
        # Crear directorios
        self.control_dir.mkdir(parents=True, exist_ok=True)
        self.diferencias_dir.mkdir(exist_ok=True)
        self.backup_dir.mkdir(exist_ok=True)
        
        # Cargar opciones legacy
        self._cargar_configuracion_opciones(backup_automatico, notificaciones_email)
    
    def _inicializar_notificador(self):
        """Inicializa notificador de emails."""
        self.notificador = None
        if self.notificaciones_email:
            try:
                from notificaciones import NotificadorEmail
                
                # Pasar configuración desde config centralizada
                if self.config:
                    config_notif = self.config.obtener_config_notificaciones()
                    self.notificador = NotificadorEmail(
                        config_dict=config_notif
                    )
                else:
                    # Legacy: buscar config_tablas.json
                    config_path = self.base_dir / "config_tablas.json"
                    self.notificador = NotificadorEmail(str(config_path))
                
                logger.info("✉️ NotificadorEmail inicializado")
            except ImportError:
                logger.warning("notificaciones.py no encontrado - Notificaciones deshabilitadas")
                self.notificaciones_email = False
            except Exception as e:
                logger.error(f"Error al inicializar notificador: {e}")
                self.notificaciones_email = False
    
    def _cargar_configuracion_opciones(
        self,
        backup_automatico: Optional[bool],
        notificaciones_email: Optional[bool]
    ):
        """Carga configuración de opciones desde config o parámetros."""
        # Intentar cargar config
        config_path = self.base_dir / "config_tablas.json"
        config = {}
        
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            except Exception as e:
                logger.warning(f"Error al cargar config: {e}")
        
        config_global = config.get('configuracion_global', {})
        config_notif = config.get('notificaciones', {})
        
        # Backup automático: parámetro > config > False
        if backup_automatico is not None:
            self.backup_automatico = backup_automatico
        else:
            self.backup_automatico = config_global.get('backup_automatico', False)
        
        # Notificaciones email: parámetro > config > False
        if notificaciones_email is not None:
            self.notificaciones_email = notificaciones_email
        else:
            self.notificaciones_email = config_notif.get('email_enabled', False)
        
        # Inicializar notificador si está habilitado
        self.notificador = None
        if self.notificaciones_email:
            try:
                from notificaciones import NotificadorEmail
                self.notificador = NotificadorEmail(str(config_path))
                logger.info("✉️ NotificadorEmail inicializado")
            except ImportError:
                logger.warning("notificaciones.py no encontrado - Notificaciones deshabilitadas")
                self.notificaciones_email = False
            except Exception as e:
                logger.error(f"Error al inicializar notificador: {e}")
                self.notificaciones_email = False
    
    def _crear_backup_automatico(self):
        """Crea backup del archivo de control si está habilitado."""
        if not self.backup_automatico:
            return None
        
        if not self.control_file.exists():
            logger.debug("No hay archivo de control para backup")
            return None
        
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_path = self.backup_dir / f"control_backup_{timestamp}.jsonl"
            
            shutil.copy2(self.control_file, backup_path)
            logger.info(f"📦 Backup automático creado: {backup_path.name}")
            return backup_path
        except Exception as e:
            logger.error(f"Error al crear backup automático: {e}")
            return None
    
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
    
    def calcular_hash(self, df: pd.DataFrame, usar_cache: bool = True, nombre_archivo: str = None, incluir_nombre_en_hash: bool = False) -> str:
        """
        Calcula hash SHA-256 de un DataFrame con soporte de caché.
        
        IMPORTANTE: DataFrame debe estar normalizado previamente.
        
        Args:
            df (pd.DataFrame): DataFrame normalizado
            usar_cache (bool): Si True, usa caché en memoria para evitar recálculos
            nombre_archivo (str): Nombre o ruta del archivo (opcional)
            incluir_nombre_en_hash (bool): Si True, incluye el nombre/ruta en el hash
        
        Returns:
            str: Hash SHA-256 (64 caracteres hexadecimales)
        
        Ejemplo:
            >>> df = pd.DataFrame({'A': [1, 2, 3]})
            >>> hash_value = controlador.calcular_hash(df, nombre_archivo="/ruta/archivo.csv", incluir_nombre_en_hash=True)
            >>> len(hash_value)
            64
        """
        # Generar clave de caché basada en shape y primeras filas
        if usar_cache:
            cache_key = f"{df.shape}_{hash(str(df.head(5).values.tobytes()))}_{nombre_archivo if incluir_nombre_en_hash else ''}"
            with self._cache_lock:
                if cache_key in self._hash_cache:
                    logger.info(f"Hash obtenido de caché (ahorro de {len(df)} registros)")
                    return self._hash_cache[cache_key]

        # Serializar DataFrame a CSV (bytes)
        df_bytes = df.to_csv(index=False).encode('utf-8')
        if incluir_nombre_en_hash and nombre_archivo:
            # Concatenar nombre/ruta al final de los bytes
            df_bytes += f"|{nombre_archivo}".encode('utf-8')

        # Calcular hash SHA-256
        hash_obj = hashlib.sha256(df_bytes)
        hash_hex = hash_obj.hexdigest()

        # Guardar en caché
        if usar_cache:
            with self._cache_lock:
                self._hash_cache[cache_key] = hash_hex

        logger.info(f"Hash calculado: {hash_hex[:16]}... ({len(df)} registros)" + (f" [incluye nombre archivo: {nombre_archivo}]" if incluir_nombre_en_hash and nombre_archivo else ""))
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
        estado: str = "inicial",
        hash_rapido: Optional[str] = None
    ) -> Dict:
        """
        Guarda registro de control en archivo JSON Lines.
        
        Si backup_automatico está habilitado, crea backup antes de guardar.
        
        Args:
            pais (str): Código de país (Chile, Peru, Uruguay, Argentina)
            tabla (str): Nombre de la tabla
            fecha_desde (str): Fecha inicio ventana (YYYY-MM-DD)
            fecha_hasta (str): Fecha fin ventana (YYYY-MM-DD)
            hash_value (str): Hash SHA-256 calculado
            total_registros (int): Número de registros en dataset
            version (int): Número de versión incremental
            estado (str): Estado del registro (inicial, actualizado_incremental, modificacion_detectada)
            hash_rapido (Optional[str]): Hash rápido (muestra 10%) para detección rápida
        
        Returns:
            Dict: Registro guardado
        """
        # Crear backup automático si está habilitado
        self._crear_backup_automatico()
        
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
        
        # Agregar hash rápido si se proporciona
        if hash_rapido:
            registro["hash_rapido"] = hash_rapido
        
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
                try:
                    registro = json.loads(linea)
                    if registro['pais'] == pais and registro['tabla'] == tabla:
                        ultimo_registro = registro
                except json.JSONDecodeError:
                    logger.warning(f"Línea JSON inválida en control: {linea[:50]}")
                    continue
        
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
                timestamp = datetime.now().isoformat()
                f.write(f"{timestamp} - MODIFICADO - Hash nuevo: {hash_nuevo[:16]}... vs Hash previo: {hash_previo[:16]}...\n")
        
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
            pd.DataFrame: DataFrame con diferencias encontradas
            
        Columnas del resultado:
            - tipo_cambio: ELIMINADO, NUEVO, MODIFICADO
            - clave: Valor de la clave primaria
            - campos_modificados: Nombres de columnas modificadas
            - valor_anterior: Valores anteriores
            - valor_nuevo: Valores nuevos
        """
        logger.info("Comparando DataFrames para detectar diferencias...")
        
        # Crear clave única
        df_anterior = df_anterior.copy()
        df_nuevo = df_nuevo.copy()
        
        df_anterior['_key'] = df_anterior[columnas_clave].astype(str).agg('-'.join, axis=1)
        df_nuevo['_key'] = df_nuevo[columnas_clave].astype(str).agg('-'.join, axis=1)
        
        diferencias = []
        
        # Convertir a diccionarios para acceso más rápido
        dict_anterior = df_anterior.set_index('_key').to_dict('index')
        dict_nuevo = df_nuevo.set_index('_key').to_dict('index')
        
        # 1. REGISTROS ELIMINADOS
        eliminados = set(dict_anterior.keys()) - set(dict_nuevo.keys())
        logger.info(f"Registros eliminados: {len(eliminados)}")
        for key in eliminados:
            diferencias.append({
                'tipo_cambio': 'ELIMINADO',
                'clave': key,
                'campos_modificados': 'ALL',
                'valor_anterior': str(dict_anterior[key]),
                'valor_nuevo': None
            })
        
        # 2. REGISTROS NUEVOS
        nuevos = set(dict_nuevo.keys()) - set(dict_anterior.keys())
        logger.info(f"Registros nuevos: {len(nuevos)}")
        for key in nuevos:
            diferencias.append({
                'tipo_cambio': 'NUEVO',
                'clave': key,
                'campos_modificados': 'ALL',
                'valor_anterior': None,
                'valor_nuevo': str(dict_nuevo[key])
            })
        
        # 3. REGISTROS MODIFICADOS
        comunes = set(dict_anterior.keys()) & set(dict_nuevo.keys())
        modificados = 0
        for key in comunes:
            fila_ant = dict_anterior[key]
            fila_nue = dict_nuevo[key]
            
            # Comparar campo por campo
            campos_modificados = []
            valores_ant = {}
            valores_nue = {}
            
            for col in fila_ant.keys():
                try:
                    val_ant = fila_ant[col]
                    val_nue = fila_nue[col]
                    
                    # Comparar valores (manejar NaN)
                    if pd.isna(val_ant) and pd.isna(val_nue):
                        continue
                    
                    if val_ant != val_nue:
                        campos_modificados.append(col)
                        valores_ant[col] = str(val_ant)
                        valores_nue[col] = str(val_nue)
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
        fecha_hasta: Optional[str] = None,
        df_anterior: Optional[pd.DataFrame] = None,
        buscar_diferencias: Optional[int] = None,
        archivo_csv: Optional[str] = None,
        incluir_nombre_en_hash: Optional[bool] = None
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
            df_anterior (Optional[pd.DataFrame]): DataFrame anterior para comparar diferencias
            buscar_diferencias (Optional[int]): 0=NO buscar (solo hash), 1=SI buscar automáticamente
                Si None, usa valor de config_tablas.json o default 1
        
        Returns:
            Dict: Resultado del proceso con claves:
                - verificacion (Dict): Resultado de verificación
                - hash_nuevo (str): Hash calculado
                - version (int): Número de versión
                - diferencias_path (Optional[Path]): Ruta a reporte de diferencias
                - total_registros (int): Total de registros
        
        Ejemplo:
            >>> # Buscar diferencias automáticamente
            >>> resultado = controlador.procesar_tabla(
            ...     df=mi_df,
            ...     pais="Chile",
            ...     tabla="Ventas",
            ...     columnas_clave=['Fecha', 'ID'],
            ...     columnas_float=['Monto'],
            ...     buscar_diferencias=1  # Busca diferencias si hash difiere
            ... )
            >>> 
            >>> # Solo verificar hash, sin buscar diferencias (más rápido)
            >>> resultado = controlador.procesar_tabla(
            ...     df=mi_df,
            ...     pais="Chile",
            ...     tabla="VentasGrandes",
            ...     columnas_clave=['Fecha'],
            ...     buscar_diferencias=0  # Solo alerta, no compara
            ... )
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
        
        # 2. Determinar si se debe incluir el nombre/ruta en el hash
        if incluir_nombre_en_hash is None:
            incluir_nombre_en_hash = False
            if self.config and hasattr(self.config, 'config_json'):
                tablas_cfg = self.config.config_json.get('tablas', [])
                for t in tablas_cfg:
                    if t.get('nombre') == tabla and 'incluir_nombre_en_hash' in t:
                        incluir_nombre_en_hash = bool(t['incluir_nombre_en_hash'])
                        break
        # 3. Calcular hash
        hash_nuevo = self.calcular_hash(
            df_normalizado,
            nombre_archivo=archivo_csv,
            incluir_nombre_en_hash=incluir_nombre_en_hash
        )
        
        # 3. Leer control previo
        control_previo = self.leer_ultimo_control(pais, tabla)
        
        resultado = {
            'hash_nuevo': hash_nuevo,
            'total_registros': len(df_normalizado),
            'diferencias_path': None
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
                # Determinar si buscar diferencias
                # Prioridad: parámetro > df_anterior disponible > config default (1)
                if buscar_diferencias is None:
                    buscar_diferencias = 1  # Default: buscar si df_anterior disponible
                
                # Comparar diferencias solo si buscar_diferencias=1 Y df_anterior disponible
                if buscar_diferencias == 1 and df_anterior is not None:
                    logger.warning("Comparando diferencias...")
                    df_anterior_normalizado = self.normalizar_dataframe(
                        df=df_anterior,
                        columnas_clave=columnas_clave,
                        columnas_float=columnas_float
                    )
                    
                    diferencias = self.comparar_dataframes(
                        df_anterior=df_anterior_normalizado,
                        df_nuevo=df_normalizado,
                        columnas_clave=columnas_clave
                    )
                    
                    if len(diferencias) > 0:
                        resultado['diferencias_path'] = self.guardar_reporte_diferencias(
                            diferencias=diferencias,
                            pais=pais,
                            tabla=tabla
                        )
                elif buscar_diferencias == 0:
                    logger.info("⚙️ buscar_diferencias=0 - Comparación de diferencias desactivada")
                else:
                    logger.warning("⚠️ No se proporcionó df_anterior - No se puede comparar diferencias")
                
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
                
                # Enviar notificación por email si está habilitado
                if self.notificaciones_email and self.notificador:
                    logger.info("📧 Enviando notificación por email...")
                    self.notificador.enviar_alerta_modificacion(
                        pais=pais,
                        tabla=tabla,
                        resultado=resultado,
                        diferencias_path=resultado.get('diferencias_path')
                    )
        
        logger.info(f"✅ Proceso completado: v{resultado['version']}")
        logger.info(f"{'='*60}\n")
        
        return resultado
    
    def calcular_hash_rapido(self, df: pd.DataFrame, sample_size: float = 0.1) -> str:
        """
        Calcula hash rápido sobre muestra del DataFrame (detección rápida).
        
        Útil para detección inicial rápida. Si difiere, ejecutar hash completo.
        
        Args:
            df (pd.DataFrame): DataFrame a muestrear
            sample_size (float): Porcentaje de muestra (0.1 = 10%)
        
        Returns:
            str: Hash SHA-256 de la muestra
        
        Ejemplo:
            >>> hash_rapido = controlador.calcular_hash_rapido(df, sample_size=0.1)
            >>> # Si difiere del previo, ejecutar hash completo
        """
        n_samples = max(int(len(df) * sample_size), 100)  # Mínimo 100 filas
        df_sample = df.sample(n=min(n_samples, len(df)), random_state=42)
        
        # Hash de muestra
        df_bytes = df_sample.to_csv(index=False).encode('utf-8')
        hash_obj = hashlib.sha256(df_bytes)
        hash_hex = hash_obj.hexdigest()
        
        logger.info(f"Hash rápido calculado sobre {len(df_sample)} filas ({sample_size*100}% muestra)")
        return hash_hex
    
    def procesar_tabla_rapido(
        self,
        df: pd.DataFrame,
        pais: str,
        tabla: str,
        columnas_clave: List[str],
        columnas_float: Optional[List[str]] = None,
        sample_size: float = 0.1,
        buscar_diferencias: Optional[int] = None
    ) -> Dict:
        """
        Detección rápida con sampling. Si detecta cambio, ejecuta verificación completa.
        
        Args:
            df (pd.DataFrame): DataFrame descargado
            pais (str): Código de país
            tabla (str): Nombre de tabla
            columnas_clave (List[str]): Columnas clave
            columnas_float (Optional[List[str]]): Columnas float
            sample_size (float): % de muestra para detección rápida (0.1 = 10%)
            buscar_diferencias (Optional[int]): 0=NO buscar, 1=SI buscar. Si None, usa default
        
        Returns:
            Dict: Resultado del proceso (igual que procesar_tabla)
        """
        logger.info(f"Modo RÁPIDO: Verificación con muestra del {sample_size*100}%")
        
        # 1. Normalizar muestra
        df_normalizado = self.normalizar_dataframe(
            df=df,
            columnas_clave=columnas_clave,
            columnas_float=columnas_float
        )
        
        # 2. Hash rápido
        hash_rapido = self.calcular_hash_rapido(df_normalizado, sample_size=sample_size)
        
        # 3. Comparar con control previo (si existe)
        control_previo = self.leer_ultimo_control(pais, tabla)
        
        if control_previo is None:
            # No hay control previo - ejecutar proceso completo
            logger.info("No hay control previo - Ejecutando verificación completa")
            return self.procesar_tabla(df, pais, tabla, columnas_clave, columnas_float, 
                                      buscar_diferencias=buscar_diferencias)
        
        # 4. Verificar hash rápido vs previo (si existe hash_rapido guardado)
        hash_rapido_previo = control_previo.get('hash_rapido')
        
        if hash_rapido_previo and hash_rapido == hash_rapido_previo:
            # Muestra idéntica - Muy probable que no haya cambios
            logger.info("✅ Hash rápido coincide - Ejecutando verificación ligera")
            
            # Calcular hash completo para confirmar (sin comparar diferencias)
            hash_completo = self.calcular_hash(df_normalizado)
            
            if hash_completo == control_previo['hash_sha256']:
                # Sin cambios - Guardar y retornar
                self.guardar_control(
                    pais=pais,
                    tabla=tabla,
                    fecha_desde=(datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d'),
                    fecha_hasta=datetime.now().strftime('%Y-%m-%d'),
                    hash_value=hash_completo,
                    total_registros=len(df_normalizado),
                    version=control_previo['version'] + 1,
                    estado="actualizado_incremental",
                    hash_rapido=hash_rapido
                )
                
                return {
                    'verificacion': {
                        'resultado': 'OK',
                        'mensaje': '✅ Datos sin modificaciones (verificación rápida)',
                        'accion_recomendada': 'ninguna'
                    },
                    'hash_nuevo': hash_completo,
                    'version': control_previo['version'] + 1,
                    'total_registros': len(df_normalizado),
                    'diferencias_path': None,
                    'modo': 'rapido'
                }
        
        # 5. Hash rápido difiere - Ejecutar verificación completa
        logger.warning("⚠️ Hash rápido difiere - Ejecutando verificación COMPLETA")
        resultado = self.procesar_tabla(df, pais, tabla, columnas_clave, columnas_float, 
                                       buscar_diferencias=buscar_diferencias)
        
        # Agregar hash_rapido al control
        if resultado['verificacion']['resultado'] != 'INICIAL':
            # Actualizar registro con hash_rapido
            # (Ya guardado por procesar_tabla, aquí solo lo marcamos)
            resultado['hash_rapido'] = hash_rapido
            resultado['modo'] = 'completo_por_diferencia'
        
        return resultado
    
    def procesar_tablas_paralelo(
        self,
        tablas_config: List[Dict],
        max_workers: int = 4,
        modo_rapido: bool = False
    ) -> Dict[str, Dict]:
        """
        Procesa múltiples tablas en paralelo con ThreadPoolExecutor.
        
        Args:
            tablas_config (List[Dict]): Lista de configuraciones de tablas
                Cada elemento debe tener: {
                    'df': DataFrame,
                    'pais': str,
                    'tabla': str,
                    'columnas_clave': List[str],
                    'columnas_float': List[str] (opcional)
                }
            max_workers (int): Número máximo de threads paralelos
            modo_rapido (bool): Si True, usa procesar_tabla_rapido
        
        Returns:
            Dict[str, Dict]: Resultados por tabla {
                'tabla_pais': resultado,
                ...
            }
        
        Ejemplo:
            >>> config = [
            ...     {'df': df1, 'pais': 'Chile', 'tabla': 'Ventas', 'columnas_clave': ['Fecha']},
            ...     {'df': df2, 'pais': 'Peru', 'tabla': 'Ventas', 'columnas_clave': ['Fecha']}
            ... ]
            >>> resultados = controlador.procesar_tablas_paralelo(config, max_workers=4)
            >>> print(resultados['Ventas_Chile']['verificacion']['resultado'])
        """
        logger.info(f"{'='*60}")
        logger.info(f"PROCESAMIENTO PARALELO: {len(tablas_config)} tablas con {max_workers} workers")
        logger.info(f"Modo: {'RÁPIDO (sampling)' if modo_rapido else 'COMPLETO'}")
        logger.info(f"{'='*60}\n")
        
        resultados = {}
        inicio = datetime.now()
        
        def procesar_una_tabla(config):
            """Función auxiliar para procesar una tabla."""
            df = config['df']
            pais = config['pais']
            tabla = config['tabla']
            columnas_clave = config['columnas_clave']
            columnas_float = config.get('columnas_float')
            buscar_diferencias = config.get('buscar_diferencias')  # Leer de config
            
            clave = f"{tabla}_{pais}"
            
            try:
                if modo_rapido:
                    resultado = self.procesar_tabla_rapido(
                        df=df,
                        pais=pais,
                        tabla=tabla,
                        columnas_clave=columnas_clave,
                        columnas_float=columnas_float,
                        sample_size=0.1,
                        buscar_diferencias=buscar_diferencias
                    )
                else:
                    resultado = self.procesar_tabla(
                        df=df,
                        pais=pais,
                        tabla=tabla,
                        columnas_clave=columnas_clave,
                        columnas_float=columnas_float,
                        buscar_diferencias=buscar_diferencias
                    )
                
                return clave, resultado
            
            except Exception as e:
                logger.error(f"❌ Error procesando {clave}: {e}")
                return clave, {
                    'verificacion': {
                        'resultado': 'ERROR',
                        'mensaje': f'Error: {str(e)}',
                        'accion_recomendada': 'revisar_logs'
                    },
                    'error': str(e)
                }
        
        # Ejecutar en paralelo
        futures = {executor.submit(procesar_una_tabla, config): config for config in tablas_config}
        for future in as_completed(futures):
            clave, resultado = future.result()
            resultados[clave] = resultado
            # Log de progreso
            estado = resultado['verificacion']['resultado']
            emoji = '✅' if estado == 'OK' else '⚠️' if estado == 'MODIFICADO' else 'ℹ️'
            logger.info(f"{emoji} {clave}: {estado}")
        # Resumen final
        duracion = (datetime.now() - inicio).total_seconds()
        total = len(resultados)
        ok_count = sum(1 for r in resultados.values() if r['verificacion']['resultado'] == 'OK')
        mod_count = sum(1 for r in resultados.values() if r['verificacion']['resultado'] == 'MODIFICADO')
        inicial_count = sum(1 for r in resultados.values() if r['verificacion']['resultado'] == 'INICIAL')
        error_count = sum(1 for r in resultados.values() if r['verificacion']['resultado'] == 'ERROR')
        
        logger.info(f"\n{'='*60}")
        logger.info(f"RESUMEN PROCESAMIENTO PARALELO")
        logger.info(f"{'='*60}")
        logger.info(f"Total tablas: {total}")
        logger.info(f"✅ Sin cambios: {ok_count}")
        logger.info(f"⚠️ Modificadas: {mod_count}")
        logger.info(f"ℹ️ Iniciales: {inicial_count}")
        logger.info(f"❌ Errores: {error_count}")
        logger.info(f"⏱️ Duración: {duracion:.2f} seg ({duracion/total:.2f} seg/tabla promedio)")
        logger.info(f"{'='*60}\n")
        
        return resultados
    
    def limpiar_cache(self):
        """Limpia el caché de hashes en memoria."""
        with self._cache_lock:
            cache_size = len(self._hash_cache)
            self._hash_cache.clear()
            logger.info(f"Caché limpiado: {cache_size} entradas eliminadas")
