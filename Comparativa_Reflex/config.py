"""
Configuración de conexiones para comparativa de datos de facturación.
"""

from urllib.parse import quote_plus

# Configuración de bases de datos SQL Server por país
SQL_SERVERS = {
    'PERU': {
        'username': 'rdgp',
        'password': 'P3ruGP@386x',
        'server': r'IBMSQLN1\DynamicsPeru',
        'database': 'GPPER',
        'pais': 'PERU'
    },
    'CHILE': {
        'username': 'rdgp',
        'password': 'P3muGP@386x',
        'server': r'IBMSQLN1\DynamicsChile',
        'database': 'GPCPR',
        'pais': 'CHILE'
    },
    'COLOMBIA': {
        'username': 'rdgp',
        'password': 'P3muGP@386x',
        'server': r'IBMSQLN1\DynamicsColombia',
        'database': 'GPCOP',
        'pais': 'COLOMBIA'
    },
    'ECUADOR': {
        'username': 'rdgp',
        'password': 'P3muGP@386x',
        'server': r'IBMSQLN1\DynamicsEcuador',
        'database': 'GPECP',
        'pais': 'ECUADOR'
    }
}

# Configuración de Snowflake
SNOWFLAKE_CONFIG = {
    'CHILE': {
        'forecast_table': 'Base_Sellin_Fcst_Chile',
        'erp_table': 'FACTURACION_CHILE',
        'erp_schema': '_ERP_CHI',
        'forecast_schema': '_SQL_CHI',
        'catalogo_table': 'CATALOGO_PRODUCTO'
    },
    'PERU': {
        'forecast_table': 'Base_Sellin_Fcst_Peru',
        'erp_table': 'FACTURACION_PERU',
        'erp_schema': '_ERP_PER',
        'forecast_schema': '_SQL_CHI',
        'catalogo_table': 'CATALOGO_PRODUCTO'
    },
    'ECUADOR': {
        'forecast_table': 'Base_Sellin_Fcst_Ecuador',
        'erp_table': 'FACTURACION_ECUADOR',
        'erp_schema': '_ERP_ECU',
        'forecast_schema': '_SQL_CHI',
        'catalogo_table': 'CATALOGO_PRODUCTO'
    },
    'COLOMBIA': {
        'forecast_table': 'Base_Sellin_Fcst_Colombia',
        'erp_table': 'FACTURACION_COLOMBIA',
        'erp_schema': '_ERP_COL',
        'forecast_schema': '_SQL_CHI',
        'catalogo_table': 'CATALOGO_PRODUCTO'
    }
}


def get_sql_connection_string(pais):
    """
    Genera string de conexión para SQL Server.
    
    Args:
        pais: Nombre del país (CHILE, PERU, COLOMBIA, ECUADOR)
        
    Returns:
        String de conexión SQLAlchemy
    """
    config = SQL_SERVERS[pais]
    encoded_password = quote_plus(config['password'])
    
    conn_str = (
        f"mssql+pyodbc://{config['username']}:{encoded_password}"
        f"@{config['server']}/{config['database']}"
        f"?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes"
    )
    
    return conn_str
