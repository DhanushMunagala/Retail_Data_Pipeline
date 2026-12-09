import pandas as pd
from sqlalchemy import create_engine, URL

url = URL.create(
    drivername="postgresql+psycopg",
    username="***********",
    password="*********",
    host="*********",
    port=*******,
    database="CrudDB"
)

engine = create_engine(url)

df = pd.read_sql_query(
    "SELECT * FROM endeavour_test_area.orders",
    engine
)

print(df)
