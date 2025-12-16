import pandas as pd
import pytest
from back.mapper_clientes import get_color_and_icon, infer_partial_state, validate_dataframe


def test_color_exito():
    """EXITO debe ser verde con ícono 'home'."""
    color, icon, categoria = get_color_and_icon('EXITO', suspendido=False, inactivo=False)
    assert color == 'green'
    assert icon == 'home'
    assert categoria == 'Exitoso'


def test_color_parcial():
    """PARCIAL debe ser naranja con ícono 'map-marker'."""
    color, icon, categoria = get_color_and_icon('PARCIAL', suspendido=False, inactivo=False)
    assert color == 'orange'
    assert icon == 'map-marker'
    assert categoria == 'Parcial (solo región/pueblo)'


def test_color_no_encontrada():
    """NO_ENCONTRADA debe ser gris."""
    color, icon, categoria = get_color_and_icon('NO_ENCONTRADA', suspendido=False, inactivo=False)
    assert color == 'gray'
    assert icon == 'question'


def test_color_suspendido():
    """Suspendido siempre es rojo, sin importar estado de geocodificación."""
    color, icon, categoria = get_color_and_icon('EXITO', suspendido=True, inactivo=False)
    assert color == 'red'
    assert icon == 'remove-circle'


def test_infer_partial_exito():
    """Si Estado_Geocodificacion es EXITO, debe mantenerse."""
    row = pd.Series({
        'Estado_Geocodificacion': 'EXITO',
        'Latitud': -33.0,
        'Longitud': -70.0,
        'Ciudad': None,
        'Estado': None,
        'País': None
    })
    estado = infer_partial_state(row, ['Ciudad', 'Estado', 'País'])
    assert estado == 'EXITO'


def test_infer_partial_sin_coords_con_ciudad():
    """Sin coordenadas pero con Ciudad -> PARCIAL."""
    row = pd.Series({
        'Estado_Geocodificacion': 'NO_ENCONTRADA',
        'Latitud': None,
        'Longitud': None,
        'Ciudad': 'Santiago',
        'Estado': None,
        'País': 'Chile'
    })
    estado = infer_partial_state(row, ['Ciudad', 'Estado', 'País'])
    assert estado == 'PARCIAL'


def test_validate_dataframe_ok():
    """DataFrame con columnas requeridas debe pasar validación."""
    df = pd.DataFrame({
        'Cod. Cliente': [1],
        'Latitud': [-33.0],
        'Longitud': [-70.0],
        'Estado_Geocodificacion': ['EXITO']
    })
    valid, msg = validate_dataframe(df)
    assert valid is True
    assert msg == ""


def test_validate_dataframe_missing_column():
    """DataFrame sin columnas requeridas debe fallar."""
    df = pd.DataFrame({
        'Cod. Cliente': [1],
        'Latitud': [-33.0]
    })
    valid, msg = validate_dataframe(df)
    assert valid is False
    assert 'faltantes' in msg.lower()
