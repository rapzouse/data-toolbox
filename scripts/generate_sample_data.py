"""One-off script to (re)generate the sample files used for manual testing.

Not part of the app itself - run directly if you need to regenerate
sample_data/sample_data.csv or sample_data.xlsx.
"""

import pandas as pd

customers = pd.DataFrame(
    {
        "customer_id": [1, 2, 3, 4, 5, 6, 1],
        "name": ["Alice Dupont", "Bruno Martin", "Chloe Bernard", "David Petit", "Emma Roux", None, "Alice Dupont"],
        "city": ["Paris", "Lyon", "Marseille", None, "Nice", "Lille", "Paris"],
        "signup_date": [
            "2024-01-15",
            "2024-02-03",
            "2024-02-20",
            "2024-03-01",
            "2024-03-18",
            "2024-04-02",
            "2024-01-15",
        ],
        "total_spent": [120.50, 89.90, None, 45.00, 310.25, 76.10, 120.50],
    }
)

orders = pd.DataFrame(
    {
        "order_id": [101, 102, 103, 104, 105],
        "customer_id": [1, 2, 3, 3, 5],
        "amount": [59.99, 12.00, None, 34.50, 210.00],
        "status": ["paid", "paid", "pending", "cancelled", "paid"],
    }
)

# Downloadable example dataset (sample_data.csv) - deliberately messy so it
# visibly demonstrates the cleaning tools: leading/trailing whitespace,
# inconsistent capitalization, human-readable column names with spaces,
# a duplicate row, and missing values.
example_csv_customers = pd.DataFrame(
    {
        "Customer ID": [1, 2, 3, 4, 5, 6, 1],
        "Name": ["  Alice Dupont ", "BRUNO MARTIN", "chloe bernard", "David Petit", " emma roux", None, "  Alice Dupont "],
        "City": ["Paris", " Lyon", "Marseille  ", None, "NICE", "lille", "Paris"],
        "Signup Date": [
            "2024-01-15",
            "2024-02-03",
            "2024-02-20",
            "2024-03-01",
            "2024-03-18",
            "2024-04-02",
            "2024-01-15",
        ],
        "Total Spent": [120.50, 89.90, None, 45.00, 310.25, 76.10, 120.50],
    }
)

# CSV: semicolon separator + latin-1 encoding, to exercise the auto-detection logic.
example_csv_customers.to_csv("sample_data/sample_data.csv", sep=";", encoding="latin-1", index=False)

# Excel: two sheets, to exercise the sheet selector.
with pd.ExcelWriter("sample_data/sample_data.xlsx", engine="openpyxl") as writer:
    customers.to_excel(writer, sheet_name="Customers", index=False)
    orders.to_excel(writer, sheet_name="Orders", index=False)

print("Sample files written to sample_data/")
