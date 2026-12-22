
import pandas as pd
from pathlib import Path

RAW_DIR = Path("raw_data")

files = [
    "accounts.csv",
    "transactions.csv",
    "branches.csv",
    "customers.csv"
]

for filename in files:
    path = RAW_DIR / filename

    print("\n" + "=" * 60)
    print("DATASET:", filename)

    df = pd.read_csv(path)

    print("\nShape:")
    print(df.shape)

    print("\nColumns:")
    print(df.columns.tolist())

    print("\nData Types:")
    print(df.dtypes)

    print("\nMissing Values:")
    print(df.isnull().sum())

    print("\nDuplicate Rows:")
    print(df.duplicated().sum())

    print("\nSample Data:")
    print(df.head())

print("\nDATA INSPECTION COMPLETED")
