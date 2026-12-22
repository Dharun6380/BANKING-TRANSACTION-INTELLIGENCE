BANKING TRANSACTION INTELLIGENCE - SYNTHETIC DATASET

Files:
- customers.csv: 500 customer master records
- accounts.csv: 750 account master records
- branches.csv: 10 branch master records
- transactions.csv: 25,028 transaction log records

Date range: 2025-10-01 through 2025-12-30 (with controlled test cases).
All names, email addresses, phone numbers, accounts and transactions are synthetic.
Do not treat this dataset as real banking/customer information.

Important implementation notes:
1. Use all four CSVs as the common source for all five team members.
2. Accounts.csv contains branch_name, matching the project source structure.
   For a normalized MySQL schema with branch_id, map branch_name to branches.csv.
3. transaction_amount is always positive; transaction_type identifies Debit or Credit.
4. Keep Failed and Pending transactions. They are needed for investigation rules.
5. The dataset includes controlled scenarios to test:
   R01 high value, R02 rapid transactions, R03 high daily frequency,
   R04 distant locations, R05 repeated failures then success,
   R06 inactive/blocked account activity, and R07 historical debit deviation.
6. Some normal transactions may also satisfy broad thresholds. Review alert reasons
   and test the dedicated examples rather than assuming every alert is fraud.
7. Do not remove duplicate IDs or invalid rows by blindly dropping them; create
   validation and quarantine outputs if you later add data-quality test cases.
