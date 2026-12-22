
import pandas as pd
from pathlib import Path

CLEAN_DIR = Path("cleaned_data")
REPORT_DIR = Path("reports")

files = {
    "customers": "customers_cleaned.csv",
    "accounts": "accounts_cleaned.csv",
    "transactions": "transactions_cleaned.csv",
    "branches": "branches_cleaned.csv"
}

expected_columns = {
    "customers": [
        "customer_id", "customer_name", "email",
        "phone_number", "city", "state", "registration_date"
    ],
    "accounts": [
        "account_id", "customer_id", "account_type",
        "branch_name", "account_open_date",
        "account_status", "available_balance"
    ],
    "transactions": [
        "transaction_id", "account_id", "transaction_date",
        "transaction_time", "transaction_type",
        "transaction_amount", "transaction_mode",
        "merchant_name", "transaction_location",
        "transaction_status"
    ],
    "branches": [
        "branch_id", "branch_name", "city",
        "state", "branch_manager"
    ]
}

results = []

for name, filename in files.items():

    path = CLEAN_DIR / filename
    df = pd.read_csv(path)

    columns_match = df.columns.tolist() == expected_columns[name]

    results.append({
        "dataset": name,
        "file_exists": path.exists(),
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns_match_expected": columns_match,
        "missing_values": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum())
    })

    print("\nDataset:", name)
    print("Rows:", len(df))
    print("Columns:", len(df.columns))
    print("Expected columns match:", columns_match)
    print("Missing values:", df.isna().sum().sum())
    print("Duplicate rows:", df.duplicated().sum())

validation_df = pd.DataFrame(results)

validation_df.to_csv(
    REPORT_DIR / "final_etl_validation.csv",
    index=False
)

print("\nFINAL VALIDATION REPORT SAVED")
print(validation_df)
