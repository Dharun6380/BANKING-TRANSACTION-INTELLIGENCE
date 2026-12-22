
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# FILE LOCATIONS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_FILE = BASE_DIR / "test_cases.csv"
REPORT_FILE = BASE_DIR / "output" / "suspicious_activity_report.csv"

# --------------------------------------------------
# CHECK FILES
# --------------------------------------------------

if not TEST_FILE.exists():
    raise FileNotFoundError(f"Test file not found: {TEST_FILE}")

if not REPORT_FILE.exists():
    raise FileNotFoundError(f"Suspicious activity report not found: {REPORT_FILE}")

# Read every column as text to prevent ID data type errors
tests = pd.read_csv(TEST_FILE, dtype=str).fillna("")
report = pd.read_csv(REPORT_FILE, dtype=str).fillna("")

# --------------------------------------------------
# CHECK REQUIRED COLUMNS
# --------------------------------------------------

required_test_columns = [
    "test_id",
    "test_description",
    "transaction_id",
    "account_id",
    "expected_result",
    "actual_result",
    "status"
]

missing = [col for col in required_test_columns if col not in tests.columns]

if missing:
    raise ValueError(f"Missing columns in test_cases.csv: {missing}")

required_report_columns = ["transaction_id", "account_id"]

missing = [col for col in required_report_columns if col not in report.columns]

if missing:
    raise ValueError(f"Missing columns in suspicious_activity_report.csv: {missing}")

# --------------------------------------------------
# MAP TEST CASES TO DETECTION RULES
# --------------------------------------------------

rule_keywords = {
    "TC01": ["R01", "HIGH VALUE", "HIGH-VALUE"],
    "TC02": ["R02", "RAPID"],
    "TC03": ["R03", "EXCESSIVE DAILY", "DAILY TRANSACTION"],
    "TC04": ["R04", "DISTANT LOCATION", "DISTANCE"],
    "TC05": ["R05", "FAILED TRANSACTION", "FAILED FOLLOWED"],
    "TC06": ["R06", "INACTIVE", "BLOCKED"],
    "TC07": ["R07", "UNUSUAL DEBIT", "HISTORICAL AVERAGE"]
}

# Possible names of the rule-description column
rule_columns = [
    "rule_id",
    "rule_code",
    "rule_name",
    "rule",
    "detection_rule",
    "alert_rule",
    "suspicious_activity"
]

available_rule_columns = [
    col for col in rule_columns if col in report.columns
]

# --------------------------------------------------
# FIND A MATCHING ALERT FOR EACH TEST
# --------------------------------------------------

for index, test in tests.iterrows():

    test_id = test["test_id"].strip()
    keywords = rule_keywords.get(test_id, [])

    if not keywords:
        tests.at[index, "actual_result"] = "Review Required"
        tests.at[index, "status"] = "REVIEW"
        continue

    matching_rows = pd.DataFrame()

    # First try to match the rule column
    if available_rule_columns:
        rule_text = report[available_rule_columns].astype(str).agg(
            " ".join, axis=1
        ).str.upper()

        mask = rule_text.apply(
            lambda value: any(keyword in value for keyword in keywords)
        )

        matching_rows = report[mask]

    # If no rule column match, search the full row text
    if matching_rows.empty:
        row_text = report.astype(str).agg(" ".join, axis=1).str.upper()

        mask = row_text.apply(
            lambda value: any(keyword in value for keyword in keywords)
        )

        matching_rows = report[mask]

    # Update test case
    if not matching_rows.empty:

        selected = matching_rows.iloc[0]

        tests.at[index, "transaction_id"] = str(
            selected["transaction_id"]
        )

        tests.at[index, "account_id"] = str(
            selected["account_id"]
        )

        tests.at[index, "actual_result"] = "Flagged"

    else:
        tests.at[index, "actual_result"] = "Not Flagged"

    # Compare expected and actual results
    expected = tests.at[index, "expected_result"].strip().lower()
    actual = tests.at[index, "actual_result"].strip().lower()

    if actual == "flagged" and expected == "flagged":
        tests.at[index, "status"] = "PASS"

    elif actual == "not flagged" and expected == "not flagged":
        tests.at[index, "status"] = "PASS"

    elif actual == "review required":
        tests.at[index, "status"] = "REVIEW"

    else:
        tests.at[index, "status"] = "FAIL"

# --------------------------------------------------
# SAVE UPDATED TEST CASES
# --------------------------------------------------

tests.to_csv(TEST_FILE, index=False)

# --------------------------------------------------
# DISPLAY SUMMARY
# --------------------------------------------------

print("\n--------------------------------")
print("TEST CASE VALIDATION SUMMARY")
print("--------------------------------")

print(tests[
    [
        "test_id",
        "transaction_id",
        "account_id",
        "expected_result",
        "actual_result",
        "status"
    ]
].to_string(index=False))

print("\nTotal tests:", len(tests))
print("Passed:", (tests["status"] == "PASS").sum())
print("Failed:", (tests["status"] == "FAIL").sum())
print("Review required:", (tests["status"] == "REVIEW").sum())

print("\nUpdated test_cases.csv successfully!")
