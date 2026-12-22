
CREATE DATABASE Banking_Transaction_System;

USE Banking_Transaction_System;

CREATE TABLE Customers (
    customer_id VARCHAR(30) PRIMARY KEY,
    customer_name VARCHAR(100),
    email VARCHAR(100),
    phone_number VARCHAR(20),
    city VARCHAR(50),
    state VARCHAR(50),
    registration_date DATE
);

CREATE TABLE Branches (
    branch_id VARCHAR(30) PRIMARY KEY,
    branch_name VARCHAR(100),
    city VARCHAR(50),
    state VARCHAR(50),
    branch_manager VARCHAR(100)
);

CREATE TABLE Accounts (
    account_id VARCHAR(30) PRIMARY KEY,
    customer_id VARCHAR(30) NOT NULL,
    branch_id VARCHAR(30) NOT NULL,
    account_type ENUM('Savings','Current'),
    account_open_date DATE,
    account_status ENUM('Active','Inactive','Blocked'),
    available_balance DECIMAL(15,2),
    FOREIGN KEY (customer_id) REFERENCES Customers(customer_id),
    FOREIGN KEY (branch_id) REFERENCES Branches(branch_id)
);

CREATE TABLE Transactions (
    transaction_id VARCHAR(30) PRIMARY KEY,
    account_id VARCHAR(30) NOT NULL,
    transaction_date DATE NOT NULL,
    transaction_time TIME NOT NULL,
    transaction_type ENUM('Credit','Debit') NOT NULL,
    transaction_amount DECIMAL(15,2) NOT NULL,
    transaction_mode ENUM('UPI','ATM','NEFT','IMPS','Card') NOT NULL,
    merchant_name VARCHAR(100),
    transaction_location VARCHAR(100),
    transaction_status ENUM('Success','Failed','Pending') NOT NULL,
    CHECK (transaction_amount > 0),
    FOREIGN KEY (account_id) REFERENCES Accounts(account_id)
);

CREATE TABLE Accounts_Staging (
    account_id VARCHAR(30),
    customer_id VARCHAR(30),
    account_type VARCHAR(30),
    branch_name VARCHAR(100),
    account_open_date DATE,
    account_status VARCHAR(30),
    available_balance DECIMAL(15,2)
);

INSERT INTO Accounts (
    account_id, customer_id, branch_id, account_type,
    account_open_date, account_status, available_balance
)
SELECT
    a.account_id, a.customer_id, b.branch_id, a.account_type,
    a.account_open_date, a.account_status, a.available_balance
FROM Accounts_Staging a
JOIN Branches b ON a.branch_name = b.branch_name;

CREATE TABLE Transactions_Staging (
    transaction_id VARCHAR(30),
    account_id VARCHAR(30),
    transaction_date DATE,
    transaction_time TIME,
    transaction_type VARCHAR(20),
    transaction_amount DECIMAL(15,2),
    transaction_mode VARCHAR(20),
    merchant_name VARCHAR(100),
    transaction_location VARCHAR(100),
    transaction_status VARCHAR(20)
);

LOAD DATA LOCAL INFILE
'C:/Users/91833/Downloads/cleaned_data/cleaned_data/transactions_cleaned.csv'
INTO TABLE Transactions_Staging
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

INSERT IGNORE INTO Transactions
SELECT * FROM Transactions_Staging;

SELECT COUNT(*) FROM Customers;
SELECT COUNT(*) FROM Branches;
SELECT COUNT(*) FROM Accounts;
SELECT COUNT(*) FROM Transactions;

CREATE INDEX idx_account_date
ON Transactions(account_id, transaction_date, transaction_time);

CREATE INDEX idx_transaction_date
ON Transactions(transaction_date);

CREATE INDEX idx_transaction_status
ON Transactions(transaction_status);

SHOW INDEX FROM Transactions;

SELECT *
FROM Accounts
WHERE customer_id NOT IN (SELECT customer_id FROM Customers);

SELECT *
FROM Accounts
WHERE branch_id NOT IN (SELECT branch_id FROM Branches);

SELECT *
FROM Transactions
WHERE account_id NOT IN (SELECT account_id FROM Accounts);

SELECT transaction_id, COUNT(*)
FROM Transactions
GROUP BY transaction_id
HAVING COUNT(*) > 1;

SELECT *
FROM Transactions
WHERE transaction_amount <= 0;

SHOW TABLES;

DESC Customers;
DESC Branches;
DESC Accounts;
DESC Transactions;
