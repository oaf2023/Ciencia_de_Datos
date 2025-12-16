import pandas as pd
import pytest
from unittest.mock import MagicMock

from back.lotes import geocodificar_direccion, RateLimiter


def make_row(address):
    return pd.Series({'Cod. Cliente': 'C1', 'Dirección': address})


def test_geocodificar_exito():
    row = make_row('Calle Falsa 123, Santiago')
    geolocator = MagicMock()
    loc = MagicMock()
    loc.longitude = -70.0
    loc.latitude = -33.0
    loc.address = 'Calle Falsa 123, Santiago, Chile'
    geolocator.geocode.return_value = loc

    rl = RateLimiter(min_delay=0)
    res = geocodificar_direccion(row, geolocator, rl, ['Dirección'], max_retries=1)

    assert res['Estado_Geocodificacion'] == 'EXITO'
    assert res['Longitud'] == -70.0
    assert res['Latitud'] == -33.0


def test_geocodificar_no_direccion():
    row = pd.Series({'Cod. Cliente': 'C2'})
    geolocator = MagicMock()
    rl = RateLimiter(min_delay=0)
    res = geocodificar_direccion(row, geolocator, rl, ['Dirección'], max_retries=1)
    assert res['Estado_Geocodificacion'] == 'NO_DIRECCION'
