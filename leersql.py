import streamlit as st
#import pandas as pd
import polars as pl
from urllib.parse import quote_plus
import pyodbc
from datetime import datetime
from sqlalchemy import create_engine
#import io
##import base64
#from io import BytesIO
#import os
#import matplotlib.pyplot as plt
#import matplotlib.dates as mdates
#import plotly.graph_objects as go
#from plotly.subplots import make_subplots
#import plotly.express as px
#import calendar
#import time
import locale
import pandas as pd

locale.setlocale(locale.LC_ALL, 'es_ES.UTF-8')

username = "rdgp"
password = "P3muGP@386x"  
server = r"IBMSQLN1\DynamicsChile"
database = "GPCPR"
encoded_password = quote_plus(password)
driver = "ODBC Driver 17 for SQL Server"
params = {
    "DRIVER": driver,
    "SERVER": r"IBMSQLN1\DynamicsChile",
    "DATABASE": database,
    "UID": username,
    "PWD": encoded_password,
    "TrustServerCertificate": "YES",
}

odbc_str = ";".join(f"{k}={v}" for k)
# Codificamos la contraseña para que sea segura en una URI

query="SELECT TOP 1000 * FROM dbo.movRegistroCompra"
#uri1 = f"mssql://{username}:{encoded_password}@{server}/{database}?encrypt=true&trust_server_certificate=true"
uri = f"mssql+pyodbc://{username}:{encoded_password}@{server}/{database}?driver=ODBC+Driver+17+for+SQL+Server"
#df=pl.read_database_uri(query, uri1)
df1=pd.read_sql(query,uri)
df1 = pl.from_pandas(df1)
st.subheader(f"📋Resultados Filtrados {len(df1)}")

st.dataframe(df1)
#print(df.head())

