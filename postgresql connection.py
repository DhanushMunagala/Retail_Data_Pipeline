import pandas as pd
from sqlalchemy import create_engine, URL

url = URL.create(
    drivername="********",
    username="*******",
    password="*******",
    host="******",
    port=****,
    database="postgres"
)

engine = create_engine(url)

with engine.connect() as connection:
    print("Successfully connected to PostgreSQL!")
