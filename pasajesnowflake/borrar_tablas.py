import snowflake.connector
import os
from dotenv import load_dotenv

load_dotenv()

conn = snowflake.connector.connect(
    account=os.getenv('SNOWFLAKE_ACCOUNT'),
    user=os.getenv('SNOWFLAKE_USER'),
    password=os.getenv('SNOWFLAKE_PASSWORD'),
    warehouse=os.getenv('SNOWFLAKE_WAREHOUSE'),
    database=os.getenv('SNOWFLAKE_DATABASE_CHI'),
    schema=os.getenv('SNOWFLAKE_SCHEMA_CHI'),
    role=os.getenv('SNOWFLAKE_ROLE')
)

cur = conn.cursor()

tables = [
    'Base Sellin Fcst Chile',
    'Base Sellin Fcst Colombia',
    'Base Sellin Fcst Ecuador',
    'Base Sellin Fcst Peru'
]

for t in tables:
    try:
        cur.execute(f'DROP TABLE IF EXISTS "{t}"')
        print(f'✓ Borrada: {t}')
    except Exception as e:
        print(f'✗ Error borrando {t}: {e}')

cur.close()
conn.close()

print('\n✅ Proceso completado')
