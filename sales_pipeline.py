import pandas as pd


def load_orders():
    csv_orders = pd.read_csv("orders.csv")
    json_orders = pd.read_json("orders.json", dtype=False)
    excel_orders = pd.read_excel("orders.xlsx")

    for orders, filename in [
        (csv_orders, "orders.csv"),
        (json_orders, "orders.json"),
        (excel_orders, "orders.xlsx"),
    ]:
        orders.columns = (
            orders.columns.str.strip().str.lower().str.replace(" ", "_")
        )
        orders["source_file"] = filename

    return pd.concat(
        [csv_orders, json_orders, excel_orders], ignore_index=True
    )


def clean_orders(orders):
    cleaned = orders.copy()

    # Standardize text and turn empty strings into missing values.
    cleaned["order_id"] = (
        cleaned["order_id"].astype("string").str.strip().str.upper()
        .replace("", pd.NA)
    )
    cleaned["product"] = (
        cleaned["product"].astype("string").str.strip().str.lower()
        .replace("", pd.NA)
    )

    # Unreadable values become missing values.
    cleaned["order_date"] = pd.to_datetime(
        cleaned["order_date"], format="%Y-%m-%d", errors="coerce"
    )
    for column in ["quantity", "unit_price"]:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")

    # Record the first reason each row fails.
    reason = pd.Series("", index=cleaned.index, dtype="string")
    checks = [
        (cleaned["order_id"].isna(), "Missing order ID"),
        (cleaned["product"].isna(), "Missing product"),
        (cleaned["order_date"].isna(), "Missing or invalid order date"),
        (cleaned["quantity"].isna(), "Missing or invalid quantity"),
        (cleaned["quantity"].le(0) | cleaned["quantity"].mod(1).ne(0),
         "Quantity must be a positive whole number"),
        (cleaned["unit_price"].isna(), "Missing or invalid unit price"),
        (cleaned["unit_price"].lt(0) | cleaned["unit_price"].eq(float("inf")),
         "Unit price must be finite and nonnegative"),
    ]

    for failed, message in checks:
        reason.loc[reason.eq("") & failed] = message

    # Among valid rows, keep the first occurrence of each order ID.
    valid = cleaned.loc[reason.eq("")]
    duplicate_rows = valid.index[valid.duplicated(subset="order_id")]
    reason.loc[duplicate_rows] = "Duplicate order ID"

    clean = cleaned.loc[reason.eq("")].copy()
    clean["quantity"] = clean["quantity"].astype(int)

    # Preserve the original input values for troubleshooting.
    rejected = orders.loc[reason.ne("")].copy()
    rejected["rejection_reason"] = reason.loc[rejected.index]

    return clean, rejected


def transform_orders(clean):
    clean["revenue"] = (clean["quantity"] * clean["unit_price"]).round(2)

    summary = clean.groupby("product", as_index=False).agg(
        order_count=("order_id", "count"),
        units_sold=("quantity", "sum"),
        total_revenue=("revenue", "sum"),
    )

    return summary


def main():
    orders = load_orders()
    clean, rejected = clean_orders(orders)
    summary = transform_orders(clean)

    clean.to_csv("clean_orders.csv", index=False, float_format="%.2f")
    rejected.to_csv("rejected_orders.csv", index=False)
    summary.to_csv("product_sales_summary.csv", index=False, float_format="%.2f")

    print("Input rows:", len(orders))
    print("Clean rows:", len(clean))
    print("Rejected rows:", len(rejected))
    print()
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()