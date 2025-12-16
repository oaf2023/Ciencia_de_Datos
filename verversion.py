import duckdb
print(duckdb.__version__)

import pyodbc

def listar_drivers_odbc():
    """Lista todos los drivers ODBC disponibles"""
    drivers = pyodbc.drivers()
    print("📋 Drivers ODBC disponibles:")
    for driver in drivers:
        print(f"  - {driver}")
    
    return drivers

# Ver qué drivers tienes
drivers = listar_drivers_odbc()