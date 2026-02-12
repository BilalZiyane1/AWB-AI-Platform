"""
Pydantic models for the Loan Risk Analyzer.
Defines data contracts used across all agents.
"""

from pydantic import BaseModel, Field, EmailStr
from typing import Optional
from datetime import datetime


# ── Extracted applicant data (from PDF only — basic application info) ────────
class PDFApplicationData(BaseModel):
    """Fields extracted from the loan application PDF itself."""
    full_name: str = Field(..., description="Full legal name of the applicant")
    email: str = Field(..., description="Applicant email address")
    national_id: str = Field(..., description="National ID / CIN number")
    requested_loan_amount: float = Field(..., gt=0, description="Requested loan in MAD")


# ── Full applicant profile (PDF data enriched with bank DB records) ──────────
class ApplicantData(BaseModel):
    """Complete applicant profile: PDF application + bank database records."""
    full_name: str = Field(..., description="Full legal name of the applicant")
    email: str = Field(..., description="Applicant email address")
    national_id: str = Field(..., description="National ID / CIN number")
    monthly_income: float = Field(..., ge=0, description="Monthly income in MAD")
    requested_loan_amount: float = Field(..., gt=0, description="Requested loan in MAD")
    employment_status: str = Field(..., description="e.g. Employed, Self-employed, Unemployed")
    employer_name: Optional[str] = Field(None, description="Current employer name")
    existing_loans: int = Field(0, ge=0, description="Number of existing active loans")
    credit_score: int = Field(..., ge=0, le=900, description="Credit score (0-900)")
    # Bank-sourced enrichment fields
    years_with_bank: int = Field(0, ge=0, description="Years as a bank client")
    avg_account_balance: float = Field(0.0, ge=0, description="Average account balance in MAD")
    previous_defaults: int = Field(0, ge=0, description="Number of previous loan defaults")
    total_amount_borrowed: float = Field(0.0, ge=0, description="Total historical borrowing in MAD")
    current_active_debt: float = Field(0.0, ge=0, description="Current outstanding debt in MAD")
    client_found_in_db: bool = Field(False, description="Whether client was found in bank records")


# ── Risk assessment result ──────────────────────────────────────────────────
class RiskResult(BaseModel):
    """Output of the Risk Assessment Agent."""
    score: int = Field(..., ge=0, le=100)
    decision: str = Field(..., description="Approved / Manual Review / Rejected")
    risk_level: str = Field(..., description="LOW / MEDIUM / HIGH")
    explanation: str = Field("", description="Human-readable explanation")
    scoring_breakdown: dict = Field(default_factory=dict)


# ── Compliance result ───────────────────────────────────────────────────────
class ComplianceResult(BaseModel):
    """Output of the Compliance Agent."""
    compliance_status: str = Field(..., description="PASS or FAIL")
    issues: list[str] = Field(default_factory=list)
    final_decision: str = Field(..., description="May override risk decision")


# ── Audit log entry ────────────────────────────────────────────────────────
class AuditLogEntry(BaseModel):
    """Single audit trail record."""
    agent_name: str
    action: str
    input_summary: str = ""
    output_summary: str = ""
    decision_reference: str = ""


# ── Final API response ──────────────────────────────────────────────────────
class LoanAnalysisResponse(BaseModel):
    """Full response returned by POST /analyze-loan."""
    applicant: str
    email: str
    national_id: str
    risk_score: int
    risk_level: str
    decision: str
    compliance_status: str
    compliance_issues: list[str] = []
    explanation: str
    email_sent: bool
    email_error: Optional[str] = None
    processing_time_seconds: float = 0.0
    # Enrichment info
    client_found_in_db: bool = False
    credit_score: int = 0
    monthly_income: float = 0.0
    employment_status: str = "Unknown"
    employer_name: Optional[str] = None
    years_with_bank: int = 0
    existing_loans: int = 0
    previous_defaults: int = 0
    current_active_debt: float = 0.0
