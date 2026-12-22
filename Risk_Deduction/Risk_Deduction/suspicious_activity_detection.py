
import pandas as pd
import numpy as np
import os
from math import radians, sin, cos, asin, sqrt

# =====================================================
# MEMBER 4 - SUSPICIOUS ACTIVITY DETECTION ENGINE
# =====================================================

# CONFIGURABLE THRESHOLDS
HIGH_VALUE_LIMIT = 50000
RAPID_TIME_LIMIT = 10
DAILY_TRANSACTION_LIMIT = 10
DISTANCE_LIMIT_KM = 300
DISTANCE_TIME_LIMIT = 60
FAILED_TRANSACTION_LIMIT = 3
FAILED_SUCCESS_TIME_LIMIT = 30
UNUSUAL_DEBIT_MULTIPLIER = 3
MINIMUM_HISTORY = 5

# File locations
TRANSACTION_FILE = "data/cleaned_transactions.csv"
ACCOUNT_FILE = "data/cleaned_accounts.csv"
OUTPUT_FOLDER = "output"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# =====================================================
# STEP 1: LOAD DATA
# =====================================================

print("\nLoading banking datasets...")

transactions = pd.read_csv(TRANSACTION_FILE)
accounts = pd.read_csv(ACCOUNT_FILE)

print("Transactions loaded:", len(transactions))
print("Accounts loaded:", len(accounts))

# Check required columns
transaction_columns = [
    "transaction_id",
    "account_id",
    "transaction_date",
    "transaction_time",
    "transaction_type",
    "transaction_amount",
    "transaction_location",
    "transaction_status"
]

account_columns = [
    "account_id",
    "account_status"
]

missing_t = set(transaction_columns) - set(transactions.columns)
missing_a = set(account_columns) - set(accounts.columns)

if missing_t or missing_a:
    raise ValueError(
        f"Missing transaction columns: {missing_t}; "
        f"Missing account columns: {missing_a}"
    )

# =====================================================
# STEP 2: PREPARE DATA
# =====================================================

transactions["transaction_amount"] = pd.to_numeric(
    transactions["transaction_amount"],
    errors="coerce"
)

transactions["timestamp"] = pd.to_datetime(
    transactions["transaction_date"].astype(str) + " " +
    transactions["transaction_time"].astype(str),
    errors="coerce"
)

for column in [
    "transaction_type",
    "transaction_status",
    "transaction_location"
]:
    transactions[column] = (
        transactions[column].astype("string").str.strip()
    )

transactions["transaction_type"] = (
    transactions["transaction_type"].str.title()
)

transactions["transaction_status"] = (
    transactions["transaction_status"].str.title()
)

accounts["account_status"] = (
    accounts["account_status"].astype("string").str.strip().str.title()
)

# Remove rows that cannot be evaluated reliably
transactions = transactions.dropna(
    subset=["account_id", "timestamp", "transaction_amount"]
).copy()

# Merge account status into transaction data
df = transactions.merge(
    accounts[["account_id", "account_status"]],
    on="account_id",
    how="left",
    validate="many_to_one"
)

df = df.sort_values(
    ["account_id", "timestamp", "transaction_id"]
).reset_index(drop=True)

df["transaction_day"] = df["timestamp"].dt.date

print("Prepared transactions:", len(df))

# =====================================================
# STEP 3: ALERT STORAGE
# =====================================================

alerts = []

def add_alert(row, rule, risk, reason):
    alerts.append({
        "transaction_id": row["transaction_id"],
        "account_id": row["account_id"],
        "transaction_date": row["transaction_date"],
        "transaction_time": row["transaction_time"],
        "transaction_amount": row["transaction_amount"],
        "transaction_type": row["transaction_type"],
        "transaction_location": row["transaction_location"],
        "detection_rule": rule,
        "risk_category": risk,
        "reason": reason
    })

# =====================================================
# RULE R01: HIGH VALUE TRANSACTION
# =====================================================

print("Running R01...")

high_value = df[
    df["transaction_amount"] > HIGH_VALUE_LIMIT
]

for _, row in high_value.iterrows():
    add_alert(
        row,
        "R01",
        "Medium Risk",
        "Transaction amount exceeds Rs. 50,000"
    )

# =====================================================
# RULE R02: RAPID TRANSACTIONS
# =====================================================

print("Running R02...")

df["previous_timestamp"] = (
    df.groupby("account_id")["timestamp"].shift(1)
)

df["time_difference"] = (
    df["timestamp"] - df["previous_timestamp"]
).dt.total_seconds() / 60

rapid = df[
    df["time_difference"].between(0, RAPID_TIME_LIMIT)
]

for _, row in rapid.iterrows():
    add_alert(
        row,
        "R02",
        "Low Risk",
        "Transaction occurred within 10 minutes of previous account transaction"
    )

# =====================================================
# RULE R03: EXCESSIVE DAILY TRANSACTIONS
# =====================================================

print("Running R03...")

df["daily_count"] = df.groupby(
    ["account_id", "transaction_day"]
)["transaction_id"].transform("count")

excessive = df[
    df["daily_count"] > DAILY_TRANSACTION_LIMIT
]

for _, row in excessive.iterrows():
    add_alert(
        row,
        "R03",
        "Medium Risk",
        "Account exceeded 10 transactions in one day"
    )

# =====================================================
# RULE R04: DISTANT LOCATION TRANSACTIONS
# =====================================================

print("Running R04...")

# Approximate city-centre coordinates
locations = {
    "Bengaluru": (12.9716, 77.5946),
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Chennai": (13.0827, 80.2707),
    "Hyderabad": (17.3850, 78.4867),
    "Kolkata": (22.5726, 88.3639),
    "Pune": (18.5204, 73.8567),
    "Kochi": (9.9312, 76.2673),
    "Ahmedabad": (23.0225, 72.5714),
    "Jaipur": (26.9124, 75.7873)
}

def calculate_distance(city1, city2):
    if pd.isna(city1) or pd.isna(city2):
        return None

    city1 = str(city1).strip()
    city2 = str(city2).strip()

    if city1 not in locations or city2 not in locations:
        return None

    lat1, lon1 = map(radians, locations[city1])
    lat2, lon2 = map(radians, locations[city2])

    a = (
        sin((lat2 - lat1) / 2) ** 2
        + cos(lat1) * cos(lat2)
        * sin((lon2 - lon1) / 2) ** 2
    )

    return 6371 * 2 * asin(sqrt(min(1, a)))

df["previous_location"] = (
    df.groupby("account_id")["transaction_location"].shift(1)
)

df["distance_km"] = df.apply(
    lambda row: calculate_distance(
        row["previous_location"],
        row["transaction_location"]
    ),
    axis=1
)

distant = df[
    (df["distance_km"] > DISTANCE_LIMIT_KM)
    & (df["time_difference"].between(0, DISTANCE_TIME_LIMIT))
]

for _, row in distant.iterrows():
    add_alert(
        row,
        "R04",
        "High Risk",
        "Transactions occurred more than 300 km apart within 60 minutes"
    )

# =====================================================
# RULE R05: FAILED TRANSACTIONS FOLLOWED BY SUCCESS
# =====================================================

print("Running R05...")

for account_id, group in df.groupby("account_id", sort=False):

    failed_times = []

    for _, row in group.iterrows():

        status = row["transaction_status"]

        if status == "Failed":
            failed_times.append(row["timestamp"])

        elif status == "Success":

            if len(failed_times) >= FAILED_TRANSACTION_LIMIT:

                last_three = failed_times[-3:]

                elapsed = (
                    row["timestamp"] - last_three[0]
                ).total_seconds() / 60

                if 0 <= elapsed <= FAILED_SUCCESS_TIME_LIMIT:
                    add_alert(
                        row,
                        "R05",
                        "High Risk",
                        "Three consecutive failed transactions followed by success within 30 minutes"
                    )

            failed_times = []

        else:
            failed_times = []

# =====================================================
# RULE R06: INACTIVE OR BLOCKED ACCOUNT
# =====================================================

print("Running R06...")

blocked = df[
    df["account_status"].isin(["Inactive", "Blocked"])
]

for _, row in blocked.iterrows():
    add_alert(
        row,
        "R06",
        "High Risk",
        "Transaction belongs to an inactive or blocked account"
    )

# =====================================================
# RULE R07: UNUSUAL DEBIT TRANSACTION
# =====================================================

print("Running R07...")

debits = df[
    (df["transaction_type"] == "Debit")
    & (df["transaction_status"] == "Success")
].copy()

debits = debits.sort_values(
    ["account_id", "timestamp", "transaction_id"]
)

debits["historical_average"] = (
    debits.groupby("account_id")["transaction_amount"]
    .transform(
        lambda values: values.shift(1).expanding(
            min_periods=MINIMUM_HISTORY
        ).mean()
    )
)

unusual = debits[
    (debits["historical_average"] > 0)
    & (
        debits["transaction_amount"]
        > UNUSUAL_DEBIT_MULTIPLIER
        * debits["historical_average"]
    )
]

for _, row in unusual.iterrows():
    add_alert(
        row,
        "R07",
        "Medium Risk",
        "Successful debit exceeds three times its historical average"
    )

# =====================================================
# STEP 4: CREATE SUSPICIOUS ACTIVITY REPORT
# =====================================================

print("\nGenerating reports...")

report_columns = [
    "transaction_id",
    "account_id",
    "transaction_date",
    "transaction_time",
    "transaction_amount",
    "transaction_type",
    "transaction_location",
    "detection_rule",
    "risk_category",
    "reason"
]

report = pd.DataFrame(alerts, columns=report_columns)

if not report.empty:
    report = report.drop_duplicates(
        subset=["transaction_id", "detection_rule"]
    )

    report = report.sort_values(
        ["account_id", "transaction_id"]
    )

report.to_csv(
    os.path.join(
        OUTPUT_FOLDER,
        "suspicious_activity_report.csv"
    ),
    index=False
)

# =====================================================
# STEP 5: TRANSACTION RISK REPORT
# =====================================================

risk_values = {
    "Low Risk": 1,
    "Medium Risk": 2,
    "High Risk": 3
}

if not report.empty:
    report["risk_score"] = report["risk_category"].map(risk_values)

    transaction_risk = report.groupby(
        "transaction_id"
    ).agg(
        risk_score=("risk_score", "max"),
        alert_count=("detection_rule", "count")
    ).reset_index()

else:
    transaction_risk = pd.DataFrame(
        columns=["transaction_id", "risk_score", "alert_count"]
    )

transaction_risk["risk_category"] = (
    transaction_risk["risk_score"].map({
        1: "Low Risk",
        2: "Medium Risk",
        3: "High Risk"
    })
)

# Include all transactions, even those with no alert
transaction_risk = df[
    ["transaction_id", "account_id"]
].merge(
    transaction_risk,
    on="transaction_id",
    how="left"
)

transaction_risk["risk_category"] = (
    transaction_risk["risk_category"].fillna("No Alert")
)

transaction_risk["risk_score"] = (
    transaction_risk["risk_score"].fillna(0).astype(int)
)

transaction_risk["alert_count"] = (
    transaction_risk["alert_count"].fillna(0).astype(int)
)

transaction_risk.to_csv(
    os.path.join(OUTPUT_FOLDER, "transaction_risk.csv"),
    index=False
)

# =====================================================
# STEP 6: ACCOUNT RISK REPORT
# =====================================================

if not report.empty:

    account_risk = report.groupby("account_id").agg(
        total_alerts=("detection_rule", "count"),
        suspicious_transactions=("transaction_id", "nunique"),
        risk_score=("risk_score", "max")
    ).reset_index()

else:
    account_risk = pd.DataFrame(
        columns=[
            "account_id",
            "total_alerts",
            "suspicious_transactions",
            "risk_score"
        ]
    )

# Include all accounts, including those with no alerts
account_risk = accounts[["account_id"]].merge(
    account_risk,
    on="account_id",
    how="left"
)

account_risk["total_alerts"] = (
    account_risk["total_alerts"].fillna(0).astype(int)
)

account_risk["suspicious_transactions"] = (
    account_risk["suspicious_transactions"].fillna(0).astype(int)
)

account_risk["risk_score"] = (
    account_risk["risk_score"].fillna(0).astype(int)
)

account_risk["risk_category"] = (
    account_risk["risk_score"].map({
        0: "No Alert",
        1: "Low Risk",
        2: "Medium Risk",
        3: "High Risk"
    })
)

account_risk.to_csv(
    os.path.join(OUTPUT_FOLDER, "account_risk_report.csv"),
    index=False
)

# =====================================================
# STEP 7: DISPLAY RESULTS
# =====================================================

print("\n======================================")
print("SUSPICIOUS ACTIVITY DETECTION COMPLETE")
print("======================================")

print("Total transactions analysed:", len(df))
print("Total accounts:", len(accounts))
print("Total alerts generated:", len(report))
print(
    "Unique suspicious transactions:",
    report["transaction_id"].nunique()
)

print("\nAlerts by detection rule:")

if not report.empty:
    print(report["detection_rule"].value_counts().sort_index())

print("\nRisk categories:")

print(transaction_risk["risk_category"].value_counts())

print("\nOutput files saved successfully:")
print("1. output/suspicious_activity_report.csv")
print("2. output/transaction_risk.csv")
print("3. output/account_risk_report.csv")

print("\nDetection engine finished!")
