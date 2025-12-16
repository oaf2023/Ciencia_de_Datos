"""
Análisis detallado de compras de clientes sin ciudad ni estado.

Responde las preguntas:
1. ¿Alguna vez compraron?
2. ¿Cuántas veces compraron?
3. ¿Compraron y devolvieron?
4. ¿Cuándo fue la última vez que compraron?
"""

import pandas as pd
import argparse
import logging
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')


def analizar_clientes_sin_direccion(catalogo_file: str, facturacion_file: str, output_file: str = None):
    """Analiza el historial de compras de clientes sin ciudad/estado."""
    
    logging.info('Cargando catálogo de clientes: %s', catalogo_file)
    try:
        df_catalogo = pd.read_csv(catalogo_file, encoding='utf-8', low_memory=False)
    except UnicodeDecodeError:
        df_catalogo = pd.read_csv(catalogo_file, encoding='latin-1', low_memory=False)
    
    # Identificar clientes sin ciudad ni estado
    df_sin_direccion = df_catalogo[
        (df_catalogo['Ciudad'].isna() | (df_catalogo['Ciudad'] == '')) &
        (df_catalogo['Estado'].isna() | (df_catalogo['Estado'] == ''))
    ].copy()
    
    total_sin_direccion = len(df_sin_direccion)
    logging.info('Total de clientes sin ciudad ni estado: %d', total_sin_direccion)
    
    if total_sin_direccion == 0:
        logging.warning('No hay clientes sin dirección completa')
        return
    
    # Cargar facturación
    logging.info('Cargando facturación: %s', facturacion_file)
    columnas_necesarias = ['Numero Cliente', 'Precio Total Func', 'Fecha Documento', 'Estado Documento', 'Tipo']
    
    clientes_sin_direccion = set(df_sin_direccion['Cod. Cliente'].astype(str).str.strip())
    
    # Estadísticas por cliente
    stats = {}
    for cliente_id in clientes_sin_direccion:
        stats[cliente_id] = {
            'compras_positivas': 0,
            'compras_negativas': 0,
            'total_comprado': 0.0,
            'total_devuelto': 0.0,
            'años_con_compra': set(),
            'años_con_devolucion': set(),
            'ultimo_año_compra': None,
            'ultimo_año_devolucion': None,
            'primera_compra': None,
            'transacciones': []
        }
    
    # Procesar facturación en chunks
    chunk_count = 0
    registros_procesados = 0
    
    for chunk in pd.read_csv(facturacion_file, usecols=columnas_necesarias, chunksize=500000, low_memory=False):
        chunk_count += 1
        logging.info('Procesando chunk %d...', chunk_count)
        
        # Normalizar cliente
        chunk['Numero Cliente'] = chunk['Numero Cliente'].astype(str).str.strip()
        
        # Filtrar solo clientes sin dirección
        chunk = chunk[chunk['Numero Cliente'].isin(clientes_sin_direccion)]
        
        if len(chunk) == 0:
            continue
        
        # Convertir monto
        chunk['Precio Total Func'] = pd.to_numeric(chunk['Precio Total Func'], errors='coerce').fillna(0.0)
        
        # Extraer año
        chunk['Año'] = pd.to_datetime(chunk['Fecha Documento'], errors='coerce').dt.year
        
        # Detectar estado
        chunk['Anulado'] = chunk['Estado Documento'].astype(str).str.upper().str.contains('ANULADO', na=False)
        
        for _, row in chunk.iterrows():
            cliente_id = row['Numero Cliente']
            monto = float(row['Precio Total Func'])
            año = int(row['Año']) if pd.notna(row['Año']) else None
            anulado = row['Anulado']
            tipo = str(row.get('Tipo', ''))
            
            if anulado:
                continue  # Ignorar transacciones anuladas
            
            registros_procesados += 1
            
            # Registrar transacción
            stats[cliente_id]['transacciones'].append({
                'año': año,
                'monto': monto,
                'tipo': tipo,
                'fecha': row['Fecha Documento']
            })
            
            if monto > 0:
                stats[cliente_id]['compras_positivas'] += 1
                stats[cliente_id]['total_comprado'] += monto
                if año:
                    stats[cliente_id]['años_con_compra'].add(año)
                    if stats[cliente_id]['ultimo_año_compra'] is None or año > stats[cliente_id]['ultimo_año_compra']:
                        stats[cliente_id]['ultimo_año_compra'] = año
                    if stats[cliente_id]['primera_compra'] is None or año < stats[cliente_id]['primera_compra']:
                        stats[cliente_id]['primera_compra'] = año
            
            elif monto < 0:
                stats[cliente_id]['compras_negativas'] += 1
                stats[cliente_id]['total_devuelto'] += abs(monto)
                if año:
                    stats[cliente_id]['años_con_devolucion'].add(año)
                    if stats[cliente_id]['ultimo_año_devolucion'] is None or año > stats[cliente_id]['ultimo_año_devolucion']:
                        stats[cliente_id]['ultimo_año_devolucion'] = año
    
    logging.info('Total de registros procesados: %d', registros_procesados)
    
    # Análisis de resultados
    clientes_con_compras = sum(1 for s in stats.values() if s['compras_positivas'] > 0)
    clientes_con_devoluciones = sum(1 for s in stats.values() if s['compras_negativas'] > 0)
    clientes_sin_actividad = total_sin_direccion - clientes_con_compras
    
    # Convertir sets a listas para JSON
    for cliente_id in stats:
        stats[cliente_id]['años_con_compra'] = sorted(list(stats[cliente_id]['años_con_compra']))
        stats[cliente_id]['años_con_devolucion'] = sorted(list(stats[cliente_id]['años_con_devolucion']))
    
    # Crear reporte
    reporte = {
        'fecha_analisis': datetime.now().isoformat(),
        'total_clientes_sin_direccion': total_sin_direccion,
        'clientes_con_compras': clientes_con_compras,
        'clientes_sin_actividad': clientes_sin_actividad,
        'clientes_con_devoluciones': clientes_con_devoluciones,
        'porcentaje_con_compras': round(clientes_con_compras / total_sin_direccion * 100, 2) if total_sin_direccion > 0 else 0,
        'total_facturado': sum(s['total_comprado'] for s in stats.values()),
        'total_devuelto': sum(s['total_devuelto'] for s in stats.values()),
        'estadisticas_por_cliente': stats
    }
    
    # Mostrar resumen
    print("\n" + "="*80)
    print("ANÁLISIS DE CLIENTES SIN CIUDAD NI ESTADO")
    print("="*80)
    print(f"\nTotal de clientes sin dirección completa: {total_sin_direccion:,}")
    print(f"Clientes que compraron alguna vez: {clientes_con_compras:,} ({reporte['porcentaje_con_compras']}%)")
    print(f"Clientes sin actividad de compra: {clientes_sin_actividad:,}")
    print(f"Clientes con devoluciones: {clientes_con_devoluciones:,}")
    print(f"\nTotal facturado: ${reporte['total_facturado']:,.2f}")
    print(f"Total devuelto: ${reporte['total_devuelto']:,.2f}")
    print(f"Neto: ${reporte['total_facturado'] - reporte['total_devuelto']:,.2f}")
    
    # Top 10 clientes por monto
    print("\n" + "-"*80)
    print("TOP 10 CLIENTES POR MONTO COMPRADO:")
    print("-"*80)
    
    top_clientes = sorted(
        [(cid, s) for cid, s in stats.items() if s['compras_positivas'] > 0],
        key=lambda x: x[1]['total_comprado'],
        reverse=True
    )[:10]
    
    for i, (cid, s) in enumerate(top_clientes, 1):
        nombre = df_sin_direccion[df_sin_direccion['Cod. Cliente'].astype(str).str.strip() == cid]['Razón'].values
        nombre = nombre[0] if len(nombre) > 0 else 'N/A'
        print(f"{i:2d}. {cid} - {nombre[:50]}")
        print(f"    Compras: {s['compras_positivas']} | Devoluciones: {s['compras_negativas']}")
        print(f"    Total: ${s['total_comprado']:,.2f} | Devuelto: ${s['total_devuelto']:,.2f}")
        print(f"    Primera compra: {s['primera_compra']} | Última: {s['ultimo_año_compra']}")
        print(f"    Años activos: {len(s['años_con_compra'])}")
    
    # Clientes con más devoluciones
    print("\n" + "-"*80)
    print("TOP 10 CLIENTES CON MÁS DEVOLUCIONES:")
    print("-"*80)
    
    top_devoluciones = sorted(
        [(cid, s) for cid, s in stats.items() if s['compras_negativas'] > 0],
        key=lambda x: x[1]['total_devuelto'],
        reverse=True
    )[:10]
    
    for i, (cid, s) in enumerate(top_devoluciones, 1):
        nombre = df_sin_direccion[df_sin_direccion['Cod. Cliente'].astype(str).str.strip() == cid]['Razón'].values
        nombre = nombre[0] if len(nombre) > 0 else 'N/A'
        tasa_devolucion = (s['total_devuelto'] / s['total_comprado'] * 100) if s['total_comprado'] > 0 else 0
        print(f"{i:2d}. {cid} - {nombre[:50]}")
        print(f"    Compras: ${s['total_comprado']:,.2f} | Devuelto: ${s['total_devuelto']:,.2f} ({tasa_devolucion:.1f}%)")
        print(f"    Transacciones negativas: {s['compras_negativas']}")
    
    print("\n" + "="*80)
    
    # Guardar reporte
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            import json
            json.dump(reporte, f, ensure_ascii=False, indent=2)
        logging.info('Reporte guardado en: %s', output_file)
        print(f"\nReporte completo guardado en: {output_file}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Analizar compras de clientes sin dirección completa')
    parser.add_argument('--catalogo', required=True, help='Archivo CSV del catálogo de clientes')
    parser.add_argument('--facturacion', required=True, help='Archivo CSV de facturación')
    parser.add_argument('--output', default='analisis_clientes_sin_direccion.json', help='Archivo de salida JSON')
    
    args = parser.parse_args()
    
    analizar_clientes_sin_direccion(args.catalogo, args.facturacion, args.output)
