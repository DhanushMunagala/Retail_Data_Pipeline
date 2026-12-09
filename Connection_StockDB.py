import pandas as pd
from sqlalchemy import create_engine, URL

url = URL.create(
    drivername="postgresql+psycopg",
    username="****",
    password="****",
    host="**********",
    port=*****,
    database="StocksDB"
)

engine = create_engine(url)

df = pd.read_sql_query(
    "SELECT * FROM endeavour.stocks_lookup",
    engine
)

print(df)
