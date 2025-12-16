import snowflake.connector
import polars as pl
import streamlit as st
import pandas as pd
from snowflake.connector.pandas_tools import write_pandas

def crear_base_datos_snowflake_desde_cero(datos_dict, config_snowflake):
    """
    Crea base de datos completa en Snowflake desde cero
    """
    try:
        # 1. Conectar a Snowflake (sin especificar database inicial)
        conn = snowflake.connector.connect(
            user=config_snowflake['user'],
            password=config_snowflake['password'],
            account=config_snowflake['account'],
            warehouse=config_snowflake.get('warehouse', 'COMPUTE_WH')
        )
        
        cursor = conn.cursor()
        st.info("🔗 Conectado a Snowflake...")
        
        # 2. Crear Database
        database_name = config_snowflake['database']
        schema_name = config_snowflake.get('schema', 'PUBLIC')
        #'PUBLIC'
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database_name}")
        st.success(f"✅ Database '{database_name}' creada")
        
        # 3. Usar la database
        cursor.execute(f"USE DATABASE {database_name}")
        
        # 4. Crear Schema
        cursor.execute(f"CREATE SCHEMA IF NOT EXISTS {schema_name}")
        cursor.execute(f"USE SCHEMA {schema_name}")
        st.success(f"✅ Schema '{schema_name}' creado")
        
        # 5. Crear Warehouse si no existe
        warehouse = config_snowflake.get('warehouse', 'COMPUTE_WH')
        cursor.execute(f"""
            CREATE WAREHOUSE IF NOT EXISTS {warehouse}
            WITH WAREHOUSE_SIZE = 'X-SMALL'
            AUTO_SUSPEND = 300
            AUTO_RESUME = TRUE
        """)
        cursor.execute(f"USE WAREHOUSE {warehouse}")
        st.success(f"✅ Warehouse '{warehouse}' configurado")
        
        # 6. Crear tablas y cargar datos
        for tabla_nombre, df in datos_dict.items():
            crear_y_cargar_tabla(cursor, conn, tabla_nombre, df)
        
        cursor.close()
        conn.close()
        
        st.success("🎉 ¡Base de datos completa creada exitosamente en Snowflake!")
        
    except Exception as e:
        st.error(f"❌ Error: {e}")

def crear_y_cargar_tabla(cursor, conn, tabla_nombre, df):
    """Crear tabla y cargar datos desde DataFrame"""
    try:
        # Convertir Polars a Pandas si es necesario
        if isinstance(df, pl.DataFrame):
            df_pandas = df.to_pandas()
        else:
            df_pandas = df
        
        # Inferir tipos de datos para Snowflake
        tipo_mapping = {
            'int64': 'NUMBER',
            'float64': 'FLOAT',
            'object': 'VARCHAR(16777216)',
            'bool': 'BOOLEAN',
            'datetime64[ns]': 'TIMESTAMP_NTZ'
        }
        
        # Crear definición de columnas
        column_defs = []
        for col, dtype in df_pandas.dtypes.items():
            snowflake_type = tipo_mapping.get(str(dtype), 'VARCHAR(16777216)')
            column_defs.append(f'"{col}" {snowflake_type}')
        
        # Crear tabla
        create_table_sql = f'''
        CREATE OR REPLACE TABLE {tabla_nombre} (
            {', '.join(column_defs)}
        )
        '''
        cursor.execute(create_table_sql)
        st.info(f"📊 Tabla '{tabla_nombre}' creada")
        
        # Cargar datos
        success, nchunks, nrows, _ = write_pandas(
            conn=conn,
            df=df_pandas,
            table_name=tabla_nombre,
            schema=conn.schema,
            database=conn.database
        )
        
        if success:
            st.success(f"✅ Datos cargados en '{tabla_nombre}': {nrows} filas")
        else:
            st.warning(f"⚠️ Posible problema cargando '{tabla_nombre}'")
            
    except Exception as e:
        st.error(f"❌ Error en tabla '{tabla_nombre}': {e}")

def cargar_datos_desde_archivos(archivos):
    """Cargar datos desde archivos locales"""
    datos_dict = {}
    
    for archivo in archivos:
        try:
            if archivo.name.endswith('.csv'):
                df = pl.read_csv(archivo)
            elif archivo.name.endswith(('.xlsx', '.xls')):
                df = pl.read_excel(archivo)
            else:
                st.warning(f"Formato no soportado: {archivo.name}")
                continue
            
            # Usar nombre del archivo como nombre de tabla
            tabla_nombre = archivo.name.split('.')[0].upper()
            datos_dict[tabla_nombre] = df
            st.success(f"📁 {archivo.name} cargado: {len(df)} filas")
            
        except Exception as e:
            st.error(f"❌ Error cargando {archivo.name}: {e}")
    
    return datos_dict

def main():
    st.title("🚀 Migración a Snowflake - Crear Base de Datos Completa")
    st.markdown("Carga tus archivos y crea una base de datos completa en Snowflake")
    
    # Configuración de Snowflake
    st.sidebar.header("⚙️ Configuración Snowflake")
    
    with st.sidebar.expander("🔐 Credenciales Snowflake"):
        account = st.text_input("Account", placeholder="abc12345.us-east-1")
        user = st.text_input("User", placeholder="tu_usuario")
        password = st.text_input("Password", type="password")
        database = st.text_input("Database Name", placeholder="MI_BASE_DATOS")
        schema = st.text_input("Schema", value="PUBLIC")
        warehouse = st.text_input("Warehouse", value="COMPUTE_WH")
    
    # Cargar archivos
    st.header("📁 Cargar Archivos")
    archivos_cargados = st.file_uploader(
        "Selecciona archivos CSV o Excel",
        type=['csv', 'xlsx', 'xls'],
        accept_multiple_files=True,
        help="Cada archivo se convertirá en una tabla en Snowflake"
    )
    
    # Mostrar preview de datos
    if archivos_cargados:
        st.subheader("👀 Vista Previa de Datos")
        
        for archivo in archivos_cargados:
            with st.expander(f"📊 {archivo.name}"):
                try:
                    if archivo.name.endswith('.csv'):
                        df = pl.read_csv(archivo)
                    else:
                        df = pl.read_excel(archivo)
                    
                    st.write(f"**Filas:** {len(df)} | **Columnas:** {len(df.columns)}")
                    st.dataframe(df.head(), use_container_width=True)
                    
                    # Mostrar esquema
                    st.write("**Esquema:**")
                    for col, dtype in df.schema.items():
                        st.write(f"- {col}: {dtype}")
                        
                except Exception as e:
                    st.error(f"Error leyendo {archivo.name}: {e}")
    
    # Botón para crear base de datos
    if archivos_cargados and st.button("🚀 Crear Base de Datos en Snowflake", type="primary"):
        if not all([account, user, password, database]):
            st.error("❌ Completa todas las credenciales de Snowflake")
            return
        
        # Configuración
        config_snowflake = {
            'account': "QOB68501-GENOMMALAB",
            'user': "OAFONTANA",
            'password': "Familiafontana2025##",
            'database': "of_tablas",
            'schema': "OAFONTANA_ROLE",
            'warehouse': "COMPUTE_WH"
        }

        #account = "QOB68501-GENOMMALAB"
        #user = "OAFONTANA"
        #authenticator = "externalbrowser"
        #role = "PUBLIC"
        #warehouse = "<none selected>"
        #database = "<none selected>"
        #schema = "<none selected>"
        # Cargar datos
        with st.spinner("📥 Cargando datos desde archivos..."):
            datos_dict = cargar_datos_desde_archivos(archivos_cargados)
        
        if datos_dict:
            # Crear base de datos en Snowflake
            with st.spinner("🏗️ Creando base de datos en Snowflake..."):
                crear_base_datos_snowflake_desde_cero(datos_dict, config_snowflake)
            
            # Mostrar resumen
            st.balloons()
            st.success("🎉 ¡Migración completada!")
            
            # Generar queries de ejemplo
            st.subheader("🔍 Queries de Ejemplo")
            for tabla in datos_dict.keys():
                st.code(f"SELECT * FROM {database}.{schema}.{tabla} LIMIT 10;", language="sql")

if __name__ == "__main__":
    main()