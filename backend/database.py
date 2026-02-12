"""
SQLite database setup, initialization, and mock data seeding.
All queries use parameterized statements to prevent SQL injection.
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from config import DATABASE_PATH, AUDIT_TRUNCATE_LENGTH


# ── Connection helper ────────────────────────────────────────────────────────
def get_connection() -> sqlite3.Connection:
    """Return a new SQLite connection with row-factory enabled."""
    conn = sqlite3.connect(str(DATABASE_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


# ── Schema creation ──────────────────────────────────────────────────────────
def init_database() -> None:
    """Create all tables if they don't exist, then seed mock data."""
    conn = get_connection()
    cursor = conn.cursor()

    # Customers table — bank's internal records
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            national_id         TEXT UNIQUE NOT NULL,
            full_name           TEXT NOT NULL,
            email               TEXT DEFAULT '',
            monthly_income      REAL DEFAULT 0.0,
            employment_status   TEXT DEFAULT 'Unknown',
            employer_name       TEXT DEFAULT '',
            credit_score        INTEGER DEFAULT 0,
            previous_defaults   INTEGER DEFAULT 0,
            existing_loans      INTEGER DEFAULT 0,
            avg_account_balance REAL DEFAULT 0.0,
            years_with_bank     INTEGER DEFAULT 0,
            created_at          TEXT DEFAULT (datetime('now'))
        )
    """)

    # Loans history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS loans_history (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            national_id     TEXT NOT NULL,
            loan_amount     REAL NOT NULL,
            repayment_status TEXT NOT NULL CHECK(repayment_status IN ('paid','active','defaulted')),
            issued_date     TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (national_id) REFERENCES customers(national_id)
        )
    """)

    # Audit logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp           TEXT NOT NULL,
            agent_name          TEXT NOT NULL,
            action              TEXT NOT NULL,
            input_summary       TEXT DEFAULT '',
            output_summary      TEXT DEFAULT '',
            decision_reference  TEXT DEFAULT ''
        )
    """)

    # Loan applications — stores each processed application
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS loan_applications (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            national_id         TEXT NOT NULL,
            applicant_name      TEXT NOT NULL,
            email               TEXT NOT NULL,
            requested_amount    REAL NOT NULL,
            monthly_income      REAL NOT NULL,
            credit_score        INTEGER NOT NULL,
            risk_score          INTEGER,
            risk_level          TEXT,
            decision            TEXT,
            compliance_status   TEXT,
            compliance_issues   TEXT DEFAULT '',
            explanation         TEXT DEFAULT '',
            email_sent          INTEGER DEFAULT 0,
            created_at          TEXT DEFAULT (datetime('now'))
        )
    """)

    conn.commit()

    # Seed mock data only if customers table is empty
    _seed_mock_data(conn)
    conn.close()


# ── Mock data ────────────────────────────────────────────────────────────────
def _seed_mock_data(conn: sqlite3.Connection) -> None:
    """Insert realistic mock customers and loan history for testing."""
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM customers")
    if cursor.fetchone()[0] > 0:
        return  # Already seeded

    customers = [
        ("AB123456", "Ahmed Benali",       "ahmed.benali@email.com",   25000.0, "Employed",      "OCP Group",         750, 0, 1, 45000.0, 8),
        ("CD789012", "Fatima Zahra Alami", "fatima.alami@email.com",   15000.0, "Self-employed", "Alami Consulting",  520, 1, 2, 12000.0, 3),
        ("EF345678", "Youssef El Mansouri","youssef.mansouri@email.com",55000.0,"Employed",      "BMCE Bank",         810, 0, 1, 78000.0, 12),
        ("GH901234", "Khadija Bouzid",     "khadija.bouzid@email.com", 8000.0,  "Employed",      "Marjane Holding",   380, 2, 3, 5000.0,  1),
        ("IJ567890", "Omar Tazi",          "omar.tazi@email.com",      35000.0, "Employed",      "Renault Maroc",     690, 0, 1, 32000.0, 6),
        ("KL234567", "Salma Chraibi",      "salma.chraibi@email.com",  42000.0, "Employed",      "Royal Air Maroc",   780, 0, 0, 61000.0, 9),
        ("MN890123", "Hassan Idrissi",     "hassan.idrissi@email.com", 12000.0, "Self-employed", "Idrissi Transport", 450, 3, 4, 3000.0,  2),
        ("OP456789", "Amina Kettani",      "amina.kettani@email.com",  28000.0, "Employed",      "Inwi Telecom",      710, 0, 1, 38000.0, 5),
        ("QR012345", "Rachid Bennani",     "rachid.bennani@email.com", 65000.0, "Employed",      "CDG Capital",       830, 0, 0, 95000.0, 15),
        ("ST678901", "Nadia El Fassi",     "nadia.elfassi@email.com",  9500.0,  "Unemployed",    "",                  290, 1, 2, 2000.0,  1),
    ]
    cursor.executemany(
        "INSERT INTO customers (national_id, full_name, email, monthly_income, "
        "employment_status, employer_name, credit_score, previous_defaults, "
        "existing_loans, avg_account_balance, years_with_bank) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        customers,
    )

    loans = [
        ("AB123456", 150000.0, "paid"),
        ("AB123456", 200000.0, "active"),
        ("CD789012", 80000.0,  "defaulted"),
        ("CD789012", 50000.0,  "active"),
        ("EF345678", 500000.0, "paid"),
        ("EF345678", 300000.0, "active"),
        ("GH901234", 30000.0,  "defaulted"),
        ("GH901234", 20000.0,  "defaulted"),
        ("GH901234", 15000.0,  "active"),
        ("IJ567890", 100000.0, "paid"),
        ("IJ567890", 80000.0,  "active"),
        ("KL234567", 250000.0, "paid"),
        ("MN890123", 40000.0,  "defaulted"),
        ("MN890123", 25000.0,  "defaulted"),
        ("MN890123", 35000.0,  "defaulted"),
        ("MN890123", 20000.0,  "active"),
        ("OP456789", 120000.0, "paid"),
        ("OP456789", 90000.0,  "active"),
        ("QR012345", 800000.0, "paid"),
        ("QR012345", 400000.0, "paid"),
        ("ST678901", 50000.0,  "defaulted"),
        ("ST678901", 30000.0,  "active"),
    ]
    cursor.executemany(
        "INSERT INTO loans_history (national_id, loan_amount, repayment_status) "
        "VALUES (?, ?, ?)",
        loans,
    )

    conn.commit()
    print(f"[DB] Mock data seeded: {len(customers)} customers, {len(loans)} loan records.")


# ── Query helpers ────────────────────────────────────────────────────────────
def get_customer_by_national_id(national_id: str) -> dict | None:
    """Fetch customer record by national ID."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM customers WHERE national_id = ?", (national_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_loans_by_national_id(national_id: str) -> list[dict]:
    """Fetch all loan history records for a given national ID."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM loans_history WHERE national_id = ?", (national_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_full_client_profile(national_id: str) -> dict | None:
    """
    Fetch the complete client profile: customer record + loan history.
    Returns None if customer is not found in the bank's database.
    """
    customer = get_customer_by_national_id(national_id)
    if not customer:
        return None

    loans = get_loans_by_national_id(national_id)

    # Compute summary stats from loan history
    total_loans = len(loans)
    active_loans = [l for l in loans if l["repayment_status"] == "active"]
    defaulted_loans = [l for l in loans if l["repayment_status"] == "defaulted"]
    paid_loans = [l for l in loans if l["repayment_status"] == "paid"]
    total_borrowed = sum(l["loan_amount"] for l in loans)
    active_debt = sum(l["loan_amount"] for l in active_loans)

    return {
        # Core identity
        "national_id": customer["national_id"],
        "full_name": customer["full_name"],
        "email": customer["email"],
        # Financial profile from bank records
        "monthly_income": customer["monthly_income"],
        "credit_score": customer["credit_score"],
        "employment_status": customer["employment_status"],
        "employer_name": customer["employer_name"],
        "avg_account_balance": customer["avg_account_balance"],
        "years_with_bank": customer["years_with_bank"],
        # Loan history stats
        "existing_loans": customer["existing_loans"],
        "previous_defaults": customer["previous_defaults"],
        "total_loans_taken": total_loans,
        "active_loans_count": len(active_loans),
        "defaulted_loans_count": len(defaulted_loans),
        "paid_loans_count": len(paid_loans),
        "total_amount_borrowed": total_borrowed,
        "current_active_debt": active_debt,
        # Raw loan records
        "loan_history": loans,
    }


def insert_audit_log(
    agent_name: str,
    action: str,
    input_summary: str = "",
    output_summary: str = "",
    decision_reference: str = "",
) -> None:
    """Insert a row into the audit_logs table (UTC timestamp)."""
    conn = get_connection()
    conn.execute(
        "INSERT INTO audit_logs (timestamp, agent_name, action, "
        "input_summary, output_summary, decision_reference) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            datetime.now(timezone.utc).isoformat(),
            agent_name,
            action,
            input_summary[:AUDIT_TRUNCATE_LENGTH],
            output_summary[:AUDIT_TRUNCATE_LENGTH],
            decision_reference,
        ),
    )
    conn.commit()
    conn.close()


def save_loan_application(data: dict) -> int:
    """Persist a completed loan application and return its ID."""
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO loan_applications "
        "(national_id, applicant_name, email, requested_amount, monthly_income, "
        "credit_score, risk_score, risk_level, decision, compliance_status, "
        "compliance_issues, explanation, email_sent) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            data["national_id"],
            data["applicant_name"],
            data["email"],
            data["requested_amount"],
            data["monthly_income"],
            data["credit_score"],
            data.get("risk_score"),
            data.get("risk_level"),
            data.get("decision"),
            data.get("compliance_status"),
            data.get("compliance_issues", ""),
            data.get("explanation", ""),
            data.get("email_sent", 0),
        ),
    )
    app_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return app_id
