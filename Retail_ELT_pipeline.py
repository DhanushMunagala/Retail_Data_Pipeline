import sqlite3
import pandas as pd


# STEP 1: CONNECT TO SQLITE AND EXTRACT DATA

conn = sqlite3.connect("sqlite_orders_pipeline.db")

csv_orders = pd.read_csv("orders.csv")
json_orders = pd.read_json("orders.json", dtype=False)
excel_orders = pd.read_excel("orders.xlsx")

csv_orders["source_file"] = "orders.csv"
json_orders["source_file"] = "orders.json"
excel_orders["source_file"] = "orders.xlsx"


# STEP 2: SAVE RAW DATA INTO SQLITE

csv_orders.to_sql("raw_csv_orders", conn, if_exists="replace", index=False)
json_orders.to_sql("raw_json_orders", conn, if_exists="replace", index=False)
excel_orders.to_sql("raw_excel_orders", conn, if_exists="replace", index=False)

print("Raw data saved into SQLite!")


# STEP 3: READ RAW DATA FROM SQLITE INTO DATAFRAMES

csv_orders = pd.read_sql_query("SELECT * FROM raw_csv_orders ORDER BY rowid", conn)
json_orders = pd.read_sql_query("SELECT * FROM raw_json_orders ORDER BY rowid", conn)
excel_orders = pd.read_sql_query("SELECT * FROM raw_excel_orders ORDER BY rowid", conn)

for source in [csv_orders, json_orders, excel_orders]:
    source.columns = source.columns.str.strip().str.lower().str.replace(" ", "_")

orders = pd.concat([csv_orders, json_orders, excel_orders], ignore_index=True)

print("Number of orders before cleaning:", len(orders))


# STEP 4: DATA CLEANING AND PREPROCESSING

clean = orders.copy()

clean["order_id"] = clean["order_id"].astype("string").str.strip().str.upper()
clean["product"] = clean["product"].astype("string").str.strip().str.lower()
clean["order_date"] = pd.to_datetime(
    clean["order_date"], format="%Y-%m-%d", errors="coerce"
)
clean["quantity"] = pd.to_numeric(clean["quantity"], errors="coerce")
clean["unit_price"] = pd.to_numeric(clean["unit_price"], errors="coerce")

required = ["order_id", "product", "order_date", "quantity", "unit_price"]
clean = clean.replace("", pd.NA).dropna(subset=required)

clean = clean[
    (clean["quantity"] > 0)
    & (clean["quantity"] % 1 == 0)
    & (clean["unit_price"] >= 0)
    & (clean["unit_price"] < float("inf"))
]

clean = clean.drop_duplicates(subset=["order_id"]).copy()
clean["quantity"] = clean["quantity"].astype(int)

rejected = orders.loc[~orders.index.isin(clean.index)]

print("Number of orders after cleaning:", len(clean))
print("Number of rejected orders:", len(rejected))


# STEP 5: DATA TRANSFORMATION

clean["revenue"] = (clean["quantity"] * clean["unit_price"]).round(2)

summary = clean.groupby("product", as_index=False).agg(
    order_count=("order_id", "count"),
    units_sold=("quantity", "sum"),
    total_revenue=("revenue", "sum"),
)


# STEP 6: SAVE RESULT FILES AND CURATED TABLES INTO SQLITE

clean.to_csv("sqlite_clean_orders.csv", index=False)
rejected.to_csv("sqlite_rejected_orders.csv", index=False)
summary.to_csv("sqlite_product_sales_summary.csv", index=False)

clean.to_sql("curated_orders", conn, if_exists="replace", index=False)
summary.to_sql("product_sales_summary", conn, if_exists="replace", index=False)

result = pd.read_sql_query(
    "SELECT * FROM product_sales_summary ORDER BY product", conn
)

conn.close()

print("Final Product Sales Summary from SQLite:")
print(result)