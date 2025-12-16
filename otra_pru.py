import pandas as pd
from sqlalchemy import create_engine
from urllib.parse import quote_plus

usuario = 'rdgp'
contrasena = 'P3muGP@386x'
server = r'IBMSQLN1\DynamicsChile'  # ← ¡cambia esto a tu host real de MySQL!
puerto = 3306
base_datos = 'GPCPR'
contrasena_codificada = quote_plus(contrasena)
cnx = create_engine(f'mysql+pymysql://{usuario}:{contrasena_codificada}@{server}:3306/{base_datos}').connect()
sql = 'select * from Facturacion'
df = pd.read_sql(sql, cnx)
print(df)
#\DynamicsChile