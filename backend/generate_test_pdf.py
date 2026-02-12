"""
Generate a sample loan application PDF for testing the analyzer pipeline.
Run: python generate_test_pdf.py
"""

from fpdf import FPDF
from pathlib import Path


def create_sample_loan_pdf(output_path: str = "sample_loan_application.pdf") -> str:
    """Generate a realistic-looking loan application PDF."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # ── Header ──────────────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, "ATTIJARIWAFA BANK", ln=True, align="C")
    pdf.set_font("Helvetica", "", 12)
    pdf.cell(0, 8, "Loan Application Form", ln=True, align="C")
    pdf.ln(5)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(8)

    # ── Personal Information ────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "1. Personal Information", ln=True)
    pdf.ln(3)

    fields = [
        ("Full Name", "Ahmed Benali"),
        ("Email", "ahmed.benali@email.com"),
        ("National ID (CIN)", "AB123456"),
        ("Date of Birth", "1985-03-15"),
        ("Phone Number", "+212 6 12 34 56 78"),
        ("Address", "123 Boulevard Mohamed V, Casablanca, Morocco"),
    ]
    _add_fields(pdf, fields)

    # ── Employment Information ──────────────────────────────────────────
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "2. Employment Information", ln=True)
    pdf.ln(3)

    fields = [
        ("Employment Status", "Employed"),
        ("Employer Name", "OCP Group"),
        ("Position", "Senior Financial Analyst"),
        ("Years at Current Employer", "6"),
        ("Monthly Income (MAD)", "25,000"),
    ]
    _add_fields(pdf, fields)

    # ── Loan Details ────────────────────────────────────────────────────
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "3. Loan Request Details", ln=True)
    pdf.ln(3)

    fields = [
        ("Requested Loan Amount (MAD)", "200,000"),
        ("Loan Purpose", "Home Renovation"),
        ("Desired Term", "60 months"),
        ("Existing Active Loans", "1"),
    ]
    _add_fields(pdf, fields)

    # ── Financial Information ───────────────────────────────────────────
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "4. Financial Information", ln=True)
    pdf.ln(3)

    fields = [
        ("Credit Score", "750"),
        ("Monthly Expenses (MAD)", "8,000"),
        ("Savings Account Balance (MAD)", "120,000"),
        ("Other Income Sources", "None"),
    ]
    _add_fields(pdf, fields)

    # ── Declaration ─────────────────────────────────────────────────────
    pdf.ln(8)
    pdf.set_font("Helvetica", "I", 10)
    pdf.multi_cell(
        0, 5,
        "I hereby declare that the information provided above is true and "
        "accurate to the best of my knowledge. I authorize Attijariwafa Bank "
        "to verify the information and check my credit history."
    )
    pdf.ln(10)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 6, "Signature: _______________________", ln=True)
    pdf.cell(0, 6, "Date: 2026-02-10", ln=True)

    # ── Save ────────────────────────────────────────────────────────────
    pdf.output(output_path)
    print(f"[OK] Sample PDF created: {Path(output_path).resolve()}")
    return output_path


def _add_fields(pdf: FPDF, fields: list[tuple[str, str]]) -> None:
    """Helper to render label: value field pairs."""
    for label, value in fields:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(70, 7, f"{label}:", align="R")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(5, 7, "")
        pdf.cell(0, 7, value, ln=True)


if __name__ == "__main__":
    create_sample_loan_pdf()
