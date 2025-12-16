"""
Utilidades helper para el sistema de hashing.

Funciones auxiliares reutilizables para configuración,
carga de datos y operaciones comunes.
"""

import json
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime, timedelta


def cargar_config_tablas(filepath: str = "config_tablas.json") -> Dict:
    """
    Carga configuración de tablas desde archivo JSON.
    
    Args:
        filepath (str): Ruta al archivo de configuración
    
    Returns:
        Dict: Configuración con estructura de tablas
    
    Ejemplo de JSON:
        {
          "tablas": [
            {
              "nombre": "Ventas",
              "paises": ["Chile", "Peru"],
              "columnas_clave": ["Fecha", "ID"],
              "columnas_float": ["Monto"],
              "ventana_dias": 90,
              "buscar_diferencias": 1
            }
          ],
          "configuracion_global": {
            "buscar_diferencias_default": 1
          }
        }
    """
    config_path = Path(filepath)
    
    if not config_path.exists():
        raise FileNotFoundError(f"Archivo de configuración no encontrado: {filepath}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    return config


def obtener_buscar_diferencias(
    tabla: str,
    config: Dict
) -> int:
    """
    Obtiene valor de buscar_diferencias para una tabla desde config.
    
    Args:
        tabla (str): Nombre de la tabla
        config (Dict): Configuración completa (de cargar_config_tablas)
    
    Returns:
        int: 0 = NO buscar (solo hash), 1 = SI buscar diferencias
    
    Lógica:
        1. Busca tabla en config['tablas']
        2. Si tiene 'buscar_diferencias', lo retorna
        3. Si no, retorna configuracion_global['buscar_diferencias_default']
        4. Si no existe global, default a 1 (buscar)
    
    Ejemplo:
        >>> config = cargar_config_tablas()
        >>> buscar = obtener_buscar_diferencias("Ventas", config)
        >>> print(buscar)
        1  # Buscar diferencias automáticamente
        
        >>> buscar = obtener_buscar_diferencias("HistoricoGrande", config)
        >>> print(buscar)
        0  # Solo hash (más rápido)
    """
    # 1. Buscar en configuración de tabla específica
    for tabla_config in config.get('tablas', []):
        if tabla_config.get('nombre') == tabla:
            # Si tiene buscar_diferencias definido, usar ese valor
            if 'buscar_diferencias' in tabla_config:
                return tabla_config['buscar_diferencias']
            break
    
    # 2. Buscar en configuración global
    config_global = config.get('configuracion_global', {})
    default_global = config_global.get('buscar_diferencias_default', 1)
    
    return default_global


def generar_query_sql(
    tabla: str,
    pais: str,
    dias: int = 90,
    columnas: Optional[List[str]] = None,
    campo_fecha: str = 'Fecha',
    campo_pais: str = 'Pais'
) -> str:
    """
    Genera query SQL para descargar datos con ventana temporal.
    
    Args:
        tabla (str): Nombre de la tabla
        pais (str): Código de país
        dias (int): Ventana de días hacia atrás
        columnas (Optional[List[str]]): Columnas específicas (None = todas)
        campo_fecha (str): Nombre del campo de fecha
        campo_pais (str): Nombre del campo de país
    
    Returns:
        str: Query SQL
    
    Ejemplo:
        >>> query = generar_query_sql("Ventas", "Chile", dias=90)
        >>> print(query)
        SELECT *
        FROM Ventas
        WHERE Fecha >= DATEADD(DAY, -90, GETDATE())
          AND Pais = 'Chile'
        ORDER BY Fecha DESC
    """
    # Columnas a seleccionar
    columnas_str = ', '.join(columnas) if columnas else '*'
    
    query = f"""
SELECT {columnas_str}
FROM {tabla}
WHERE {campo_fecha} >= DATEADD(DAY, -{dias}, GETDATE())
  AND {campo_pais} = '{pais}'
ORDER BY {campo_fecha} DESC
"""
    
    return query.strip()


def leer_historial_completo(
    control_file: str = "C:/Ciencia de Datos/hashados/control/control.jsonl",
    pais: Optional[str] = None,
    tabla: Optional[str] = None
) -> pd.DataFrame:
    """
    Lee historial completo de controles como DataFrame.
    
    Args:
        control_file (str): Ruta al archivo control.jsonl
        pais (Optional[str]): Filtrar por país
        tabla (Optional[str]): Filtrar por tabla
    
    Returns:
        pd.DataFrame: Historial de controles
    
    Ejemplo:
        >>> historial = leer_historial_completo(pais="Chile")
        >>> print(historial[['tabla', 'version', 'estado']].head())
    """
    control_path = Path(control_file)
    
    if not control_path.exists():
        return pd.DataFrame()
    
    registros = []
    with open(control_path, 'r', encoding='utf-8') as f:
        for linea in f:
            try:
                registro = json.loads(linea)
                
                # Aplicar filtros
                if pais and registro.get('pais') != pais:
                    continue
                if tabla and registro.get('tabla') != tabla:
                    continue
                
                registros.append(registro)
            except json.JSONDecodeError:
                continue
    
    return pd.DataFrame(registros)


def obtener_estadisticas_control(
    control_file: str = "C:/Ciencia de Datos/hashados/control/control.jsonl"
) -> Dict:
    """
    Genera estadísticas del sistema de control.
    
    Args:
        control_file (str): Ruta al archivo control.jsonl
    
    Returns:
        Dict: Estadísticas con claves:
            - total_registros: Total de controles guardados
            - tablas_unicas: Número de tablas diferentes
            - paises_unicos: Número de países diferentes
            - ultima_actualizacion: Timestamp del último control
            - modificaciones_detectadas: Número de modificaciones
    
    Ejemplo:
        >>> stats = obtener_estadisticas_control()
        >>> print(f"Total controles: {stats['total_registros']}")
        >>> print(f"Modificaciones: {stats['modificaciones_detectadas']}")
    """
    df = leer_historial_completo(control_file)
    
    if df.empty:
        return {
            'total_registros': 0,
            'tablas_unicas': 0,
            'paises_unicos': 0,
            'ultima_actualizacion': None,
            'modificaciones_detectadas': 0
        }
    
    stats = {
        'total_registros': len(df),
        'tablas_unicas': df['tabla'].nunique() if 'tabla' in df.columns else 0,
        'paises_unicos': df['pais'].nunique() if 'pais' in df.columns else 0,
        'ultima_actualizacion': df['timestamp'].max() if 'timestamp' in df.columns else None,
        'modificaciones_detectadas': len(df[df['estado'] == 'modificacion_detectada']) if 'estado' in df.columns else 0
    }
    
    return stats


def formatear_fecha_rango(dias: int = 90) -> tuple:
    """
    Calcula fechas de rango para ventana deslizante.
    
    Args:
        dias (int): Ventana de días hacia atrás
    
    Returns:
        tuple: (fecha_desde, fecha_hasta) en formato YYYY-MM-DD
    
    Ejemplo:
        >>> desde, hasta = formatear_fecha_rango(90)
        >>> print(f"Rango: {desde} a {hasta}")
        Rango: 2024-09-12 a 2024-12-10
    """
    fecha_hasta = datetime.now()
    fecha_desde = fecha_hasta - timedelta(days=dias)
    
    return (
        fecha_desde.strftime('%Y-%m-%d'),
        fecha_hasta.strftime('%Y-%m-%d')
    )


def validar_columnas_clave(
    df: pd.DataFrame,
    columnas_clave: List[str]
) -> bool:
    """
    Valida que las columnas clave existan en el DataFrame.
    
    Args:
        df (pd.DataFrame): DataFrame a validar
        columnas_clave (List[str]): Columnas requeridas
    
    Returns:
        bool: True si todas las columnas existen
    
    Raises:
        ValueError: Si alguna columna no existe
    
    Ejemplo:
        >>> validar_columnas_clave(df, ['Fecha', 'ID'])
        True
    """
    columnas_faltantes = [col for col in columnas_clave if col not in df.columns]
    
    if columnas_faltantes:
        raise ValueError(
            f"Columnas clave faltantes en DataFrame: {columnas_faltantes}\n"
            f"Columnas disponibles: {list(df.columns)}"
        )
    
    return True


def crear_backup_control(
    control_dir: str = "C:/Ciencia de Datos/hashados/control"
) -> Path:
    """
    Crea backup del archivo de control.
    
    Args:
        control_dir (str): Directorio de control
    
    Returns:
        Path: Ruta del archivo de backup
    
    Ejemplo:
        >>> backup_path = crear_backup_control()
        >>> print(f"Backup creado: {backup_path}")
    """
    control_path = Path(control_dir) / "control.jsonl"
    
    if not control_path.exists():
        raise FileNotFoundError(f"Archivo de control no encontrado: {control_path}")
    
    # Crear directorio de backups
    backup_dir = Path(control_dir) / "backups"
    backup_dir.mkdir(exist_ok=True)
    
    # Generar nombre con timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_path = backup_dir / f"control_backup_{timestamp}.jsonl"
    
    # Copiar archivo
    import shutil
    shutil.copy2(control_path, backup_path)
    
    return backup_path


def limpiar_diferencias_antiguas(
    diferencias_dir: str = "C:/Ciencia de Datos/hashados/control/diferencias",
    dias_retencion: int = 30
) -> int:
    """
    Limpia reportes de diferencias antiguos.
    
    Args:
        diferencias_dir (str): Directorio de diferencias
        dias_retencion (int): Días a retener (eliminar más antiguos)
    
    Returns:
        int: Número de archivos eliminados
    
    Ejemplo:
        >>> archivos_borrados = limpiar_diferencias_antiguas(dias_retencion=30)
        >>> print(f"Archivos eliminados: {archivos_borrados}")
    """
    diff_dir = Path(diferencias_dir)
    
    if not diff_dir.exists():
        return 0
    
    fecha_limite = datetime.now() - timedelta(days=dias_retencion)
    archivos_eliminados = 0
    
    for archivo in diff_dir.glob('*.csv'):
        if archivo.stat().st_mtime < fecha_limite.timestamp():
            archivo.unlink()
            archivos_eliminados += 1
    
    return archivos_eliminados


def generar_reporte_alertas(
    alertas_file: str = "C:/Ciencia de Datos/hashados/control/alertas.log",
    ultimas_n: int = 10
) -> List[Dict]:
    """
    Lee últimas N alertas del log.
    
    Args:
        alertas_file (str): Ruta al archivo de alertas
        ultimas_n (int): Número de alertas a retornar
    
    Returns:
        List[Dict]: Lista de alertas con timestamp y detalles
    
    Ejemplo:
        >>> alertas = generar_reporte_alertas(ultimas_n=5)
        >>> for alerta in alertas:
        ...     print(f"{alerta['timestamp']}: {alerta['mensaje']}")
    """
    alertas_path = Path(alertas_file)
    
    if not alertas_path.exists():
        return []
    
    alertas = []
    with open(alertas_path, 'r', encoding='utf-8') as f:
        lineas = f.readlines()
    
    # Tomar últimas N líneas
    for linea in lineas[-ultimas_n:]:
        partes = linea.strip().split(' - ', 2)
        if len(partes) >= 3:
            alertas.append({
                'timestamp': partes[0],
                'tipo': partes[1],
                'mensaje': partes[2]
            })
    
    return alertas
