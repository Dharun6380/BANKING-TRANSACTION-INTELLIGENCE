
import csv
import mysql.connector
from getpass import getpass

DATA = r"D:\Risk_Deduction\data"

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password=getpass("Enter MySQL root password: "),
    database="banking_transaction_system"
)
cursor = conn.cursor()

def read_csv(filename):
    with open(DATA + "\\" + filename, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def check_empty(table):
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]
    if count:
        raise Exception(f"{table} already contains {count} rows. Import stopped.")

try:
    # Branches are already imported; use them to map branch names to IDs.
    cursor.execute("SELECT branch_id, branch_name FROM Branches")
    branch_map = {
        name.strip().casefold(): branch_id
        for branch_id, name in cursor.fetchall()
    }

    check_empty("Accounts")
    check_empty("Transactions")

    accounts = read_csv("cleaned_accounts.csv")
    account_rows = []

    for row in accounts:
        branch_name = row["branch_name"].strip().casefold()
        if branch_name not in branch_map:
            raise Exception("Branch not found: " + row["branch_name"])

        account_rows.append((
            row["account_id"],
            row["customer_id"],
            branch_map[branch_name],
            row["account_type"],
            row["account_open_date"] or None,
            row["account_status"],
            row["available_balance"] or None
        ))

    cursor.executemany("""
        INSERT INTO Accounts
        (account_id, customer_id, branch_id, account_type,
         account_open_date, account_status, available_balance)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
    """, account_rows)
    conn.commit()
    print("Accounts imported:", cursor.rowcount)

    transactions = read_csv("cleaned_transactions.csv")
    transaction_rows = [
        (
            r["transaction_id"],
            r["account_id"],
            r["transaction_date"] or None,
            r["transaction_time"] or None,
            r["transaction_type"],
            r["transaction_amount"] or None,
            r["transaction_mode"],
            r["merchant_name"],
            r["transaction_location"],
            r["transaction_status"]
        )
        for r in transactions
    ]

    cursor.executemany("""
        INSERT INTO Transactions
        (transaction_id, account_id, transaction_date, transaction_time,
         transaction_type, transaction_amount, transaction_mode,
         merchant_name, transaction_location, transaction_status)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, transaction_rows)
    conn.commit()
    print("Transactions imported:", cursor.rowcount)

except Exception as e:
    conn.rollback()
    print("IMPORT ERROR:", e)

finally:
    cursor.close()
    conn.close()
