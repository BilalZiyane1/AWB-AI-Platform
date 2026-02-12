"""
Compliance Agent — Post-risk regulatory and consistency checks.
Can override the risk decision if compliance fails.
"""

from models import ApplicantData, RiskResult, ComplianceResult
from database import insert_audit_log
from config import MAX_LOAN_AMOUNT_CAP, MIN_INCOME_RATIO, MAX_DEBT_TO_INCOME


def check_compliance(
    applicant: ApplicantData,
    risk: RiskResult,
) -> ComplianceResult:
    """
    Run mandatory compliance checks after risk assessment.

    Checks performed:
        1. Loan amount vs regulatory cap
        2. Income documentation (employment + income > 0)
        3. HIGH RISK approved inconsistency
        4. Debt-to-income ratio
        5. Data consistency (suspicious patterns)

    If any check fails → compliance_status = "FAIL"
    and final_decision may be overridden to "Manual Compliance Review".

    Args:
        applicant: Validated applicant data.
        risk: The risk assessment result.

    Returns:
        ComplianceResult with status, issues, and final decision.
    """
    issues: list[str] = []

    # ── Check 1: Regulatory loan cap ────────────────────────────────────
    if applicant.requested_loan_amount > MAX_LOAN_AMOUNT_CAP:
        issues.append(
            f"Requested amount ({applicant.requested_loan_amount:,.0f} MAD) "
            f"exceeds regulatory cap ({MAX_LOAN_AMOUNT_CAP:,.0f} MAD)."
        )

    # ── Check 2: Income documentation ──────────────────────────────────
    if applicant.monthly_income <= 0:
        issues.append("Monthly income is zero or missing — documentation required.")

    if applicant.employment_status.lower() in ("unemployed", "unknown", ""):
        issues.append(
            f"Employment status is '{applicant.employment_status}' — "
            "income source verification required."
        )

    # ── Check 3: HIGH RISK but approved ────────────────────────────────
    if risk.risk_level == "HIGH" and risk.decision == "Approved":
        issues.append(
            "CRITICAL: HIGH RISK applicant marked as Approved — "
            "this must be reviewed manually."
        )

    # ── Check 4: Debt-to-income ratio ─────────────────────────────────
    if applicant.monthly_income > 0:
        # Estimate monthly payment as loan / 60 months (5-year term)
        estimated_monthly_payment = applicant.requested_loan_amount / 60
        debt_ratio = estimated_monthly_payment / applicant.monthly_income
        if debt_ratio > MAX_DEBT_TO_INCOME:
            issues.append(
                f"Estimated debt-to-income ratio ({debt_ratio:.1%}) exceeds "
                f"ceiling ({MAX_DEBT_TO_INCOME:.0%})."
            )

    # ── Check 5: Suspicious inconsistencies ────────────────────────────
    # Very high loan with very low credit score
    if applicant.credit_score < 400 and applicant.requested_loan_amount > 500_000:
        issues.append(
            "Suspicious: Very low credit score with high loan request — "
            "possible fraud flag."
        )

    # Self-employed with no employer name
    if (
        applicant.employment_status.lower() == "employed"
        and not applicant.employer_name
    ):
        issues.append(
            "Employed status declared but no employer name provided."
        )

    # ── Determine final status ─────────────────────────────────────────
    if issues:
        compliance_status = "FAIL"
        final_decision = "Manual Compliance Review"
    else:
        compliance_status = "PASS"
        final_decision = risk.decision  # Keep original risk decision

    result = ComplianceResult(
        compliance_status=compliance_status,
        issues=issues,
        final_decision=final_decision,
    )

    # ── Audit log ───────────────────────────────────────────────────────
    insert_audit_log(
        agent_name="ComplianceAgent",
        action="COMPLIANCE_CHECK_COMPLETE",
        input_summary=(
            f"Applicant: {applicant.full_name}, "
            f"Risk: {risk.risk_level}, Decision: {risk.decision}"
        ),
        output_summary=(
            f"Status: {compliance_status}, "
            f"Issues: {len(issues)}, "
            f"Final: {final_decision}"
        ),
        decision_reference=final_decision,
    )

    return result
