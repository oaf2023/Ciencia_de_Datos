"""
Test de normalización de nombres de campos
Demuestra la transformación de nombres con acentos, puntos, ñ, espacios
"""

import re
import unicodedata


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
    # Reemplazar ñ/Ñ explícitamente por "ni" ANTES de normalización
    nombre = nombre.replace('ñ', 'ni').replace('Ñ', 'NI')
    
    # Eliminar acentos usando normalización NFD
    nfkd = unicodedata.normalize('NFKD', nombre)
    sin_acentos = ''.join([c for c in nfkd if not unicodedata.combining(c)])
    
    # Eliminar puntos y caracteres especiales, convertir espacios a guiones bajos
    sin_especiales = re.sub(r'[.\s]+', '_', sin_acentos)  # Espacios y puntos → _
    sin_especiales = re.sub(r'[^A-Za-z0-9_]', '', sin_especiales)  # Solo alfanuméricos y _
    
    # Limpiar guiones bajos múltiples y en extremos
    limpio = re.sub(r'_+', '_', sin_especiales).strip('_')
    
    # Convertir a mayúsculas
    return limpio.upper()


# Casos de prueba reales de los archivos de facturación
casos_prueba = [
    "Rebate",
    "Rebate Fact.",
    "Estado Documento",
    "Estado Anulado",
    "Tipo",
    "Concepto",
    "Codigo",
    "Direccion",
    "Serie",
    "Correlativo",
    "Marca",
    "EAN",
    "Codigo Producto",
    "Nombre Producto",
    "Categoria",
    "Numero Cliente",
    "Nombre Cliente",
    "Clase Cliente",
    "Fecha Documento",
    "Fecha Entrega",
    "Cuenta Costo Ventas",
    "Cuenta Ventas",
    "Cuenta Descuento",
    "Cantidad",
    "Precio Total Func",
    "Costo Total",
    "Canal Total Func",
    "Descuento Total Func",
    "Costo Unitario Func",
    "Doc Anulado",
    "Doc Origen",
    "Numero Orden",
    # Casos con acentos y ñ
    "Año",
    "Región",
    "Descripción",
    "Clasificación",
    "Código Único",
    "Nombre Compañía",
    "Razón Social",
    "Dirección Principal",
    "Teléfono",
    "Email Facturación",
    "País de Origen",
]

print("=" * 80)
print("PRUEBA DE NORMALIZACIÓN DE NOMBRES DE CAMPOS")
print("=" * 80)
print()
print("Reglas aplicadas:")
print("  - Mayúsculas")
print("  - Acentos eliminados (á→a, é→e, í→i, ó→o, ú→u)")
print("  - Ñ → NI (Año → ANIO, Compañía → COMPANIA)")
print("  - Puntos eliminados")
print("  - Espacios → guiones bajos")
print("  - Caracteres especiales eliminados")
print()
print("=" * 80)
print(f"{'ORIGINAL':<40} | {'NORMALIZADO':<40}")
print("=" * 80)

for caso in casos_prueba:
    normalizado = normalizar_nombre_campo(caso)
    print(f"{caso:<40} | {normalizado:<40}")

print("=" * 80)
print()
print("EJEMPLOS DE TABLAS:")
print()

tablas_ejemplo = [
    "facGC_VtClienteProducto",
    "movGC_vtDocumentoVtaCab",
    "dim_Cliente_Año_2024",
    "fact_Ventas_Región_Sur",
]

for tabla in tablas_ejemplo:
    normalizado = normalizar_nombre_campo(tabla)
    print(f"  {tabla:<40} → STG_{normalizado}")

print()
print("=" * 80)
