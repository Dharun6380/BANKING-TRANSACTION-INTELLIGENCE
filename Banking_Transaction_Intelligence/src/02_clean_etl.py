
import pandas as pd
from pathlib import Path

# Project folders
RAW_DIR = Path("raw_data")
CLEAN_DIR = Path("cleaned_data")
REPORT_DIR = Path("reports")

CLEAN_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

# Load datasets
customers = pd.read_csv(
    RAW_DIR / "customers.csv",
    dtype={"phone_number": str}
)

accounts = pd.read_csv(RAW_DIR / "accounts.csv")
transactions = pd.read_csv(RAW_DIR / "transactions.csv")
branches = pd.read_csv(RAW_DIR / "branches.csv")

datasets = {
    "customers": customers,
    "accounts": accounts,
    "transactions": transactions,
    "branches": branches
}

quality_report = []


# 1. Basic cleaning
for name, df in datasets.items():

    original_rows = len(df)

    # Remove extra spaces from text columns
    for col in df.select_dtypes(include=["object", "str"]).columns:
        df[col] = df[col].str.strip()

    # Convert empty strings to missing values
    df.replace(r"^\s*$", pd.NA, regex=True, inplace=True)

    quality_report.append({
        "dataset": name,
        "original_rows": original_rows,
        "missing_values_after_cleaning": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum())
    })


# 2. Convert date columns
date_columns = {
    "customers": ["registration_date"],
    "accounts": ["account_open_date"],
    "transactions": ["transaction_date"]
}

for name, columns in date_columns.items():

    df = datasets[name]

    for col in columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")

        invalid_dates = int(df[col].isna().sum())

        print(f"{name} - {col} invalid dates: {invalid_dates}")


# 3. Check duplicate primary IDs
id_columns = {
    "customers": "customer_id",
    "accounts": "account_id",
    "transactions": "transaction_id",
    "branches": "branch_id"
}

for name, id_col in id_columns.items():

    df = datasets[name]

    duplicate_ids = int(df[id_col].duplicated().sum())

    print(f"{name} duplicate IDs: {duplicate_ids}")


# 4. Validate customer-account relationship
invalid_customer_accounts = accounts[
    ~accounts["customer_id"].isin(customers["customer_id"])
]

print(
    "Accounts with unknown customer IDs:",
    len(invalid_customer_accounts)
)


# 5. Validate account-transaction relationship
invalid_transactions = transactions[
    ~transactions["account_id"].isin(accounts["account_id"])
]

print(
    "Transactions with unknown account IDs:",
    len(invalid_transactions)
)


# 6. Validate account-branch relationship
invalid_branches = accounts[
    ~accounts["branch_name"].isin(branches["branch_name"])
]

print(
    "Accounts with unknown branch names:",
    len(invalid_branches)
)


# 7. Flag unusual transaction amounts
negative_transactions = transactions[
    transactions["transaction_amount"] < 0
]

zero_transactions = transactions[
    transactions["transaction_amount"] == 0
]

print("Negative transaction amounts:", len(negative_transactions))
print("Zero transaction amounts:", len(zero_transactions))

# These records are flagged, not deleted.
negative_transactions.to_csv(
    REPORT_DIR / "negative_amounts_review.csv",
    index=False
)


# 8. Save cleaned datasets
for name, df in datasets.items():

    output_file = CLEAN_DIR / f"{name}_cleaned.csv"

    df.to_csv(output_file, index=False)

    print(f"Saved: {output_file}")


# 9. Save quality report
report_df = pd.DataFrame(quality_report)

report_df.to_csv(
    REPORT_DIR / "data_quality_report.csv",
    index=False
)

print("\nETL PROCESS COMPLETED")
print("Cleaned datasets saved in cleaned_data/")
print("Quality report saved in reports/")
