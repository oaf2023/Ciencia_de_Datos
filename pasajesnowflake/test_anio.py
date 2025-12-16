import re
import unicodedata

def normalizar_nombre_campo(nombre: str) -> str:
    # Reemplazar ñ/Ñ por un marcador temporal ANTES de normalización
    nombre = nombre.replace('ñ', '___ENIE___').replace('Ñ', '___ENYE___')
    
    # Eliminar acentos usando normalización NFD
    nfkd = unicodedata.normalize('NFKD', nombre)
    sin_acentos = ''.join([c for c in nfkd if not unicodedata.combining(c)])
    
    # Restaurar ñ/Ñ como "ni/NI"
    sin_acentos = sin_acentos.replace('___ENIE___', 'ni').replace('___ENYE___', 'NI')
    
    # Eliminar puntos y caracteres especiales, convertir espacios a guiones bajos
    sin_especiales = re.sub(r'[.\s]+', '_', sin_acentos)
    sin_especiales = re.sub(r'[^A-Za-z0-9_]', '', sin_especiales)
    
    # Limpiar guiones bajos múltiples y en extremos
    limpio = re.sub(r'_+', '_', sin_especiales).strip('_')
    
    # Convertir a mayúsculas
    mayusculas = limpio.upper()
    
    # Eliminar letras duplicadas consecutivas (pero no guiones bajos)
    resultado = re.sub(r'([A-Z])\1+', r'\1', mayusculas)
    
    return resultado

# Pruebas específicas
casos = [
    ("Año", "ANIO"),
    ("año", "ANIO"),
    ("Compañía", "COMPANIA"),  # ñ→ni + í→i = niia → nia (sin duplicados)
    ("compañía", "COMPANIA"),
    ("Nombre Compañía", "NOMBRE_COMPANIA"),
    ("Región", "REGION"),
    ("Niño", "NINIO"),
    ("Año Fiscal", "ANIO_FISCAL"),
    ("Pequeño", "PEQUENIO"),
]

print("=" * 60)
print("TEST: Conversión de ñ a NI (Año -> ANIO)")
print("=" * 60)

todos_ok = True
for entrada, esperado in casos:
    resultado = normalizar_nombre_campo(entrada)
    ok = "OK" if resultado == esperado else "FALLO"
    if resultado != esperado:
        todos_ok = False
    print(f"{entrada:25} -> {resultado:25} [{ok}] (esperado: {esperado})")

print("=" * 60)
if todos_ok:
    print("RESULTADO: TODOS LOS TESTS PASARON")
else:
    print("RESULTADO: ALGUNOS TESTS FALLARON")
print("=" * 60)
