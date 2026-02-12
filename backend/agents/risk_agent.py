"""
Risk Assessment Agent — Deterministic scoring + optional LLM explanation.
"""

from models import ApplicantData, RiskResult
from database import insert_audit_log
from services.llama_service import invoke_llm
from config import RISK_LOW_THRESHOLD, RISK_MEDIUM_THRESHOLD


def assess_risk(applicant: ApplicantData) -> RiskResult:
    """
    Run deterministic risk scoring using the enriched applicant profile
    (PDF data + bank database records).

    Scoring rules (max 100):
        - Credit score > 700           → +30
        - Monthly income > 10,000      → +15
        - No previous defaults         → +15
        - Existing loans < 2           → +10
        - Loan < 10x income            → +10
        - Years with bank >= 5         → +10
        - Client found in bank records → +10

    Args:
        applicant: Enriched applicant data (PDF + DB).

    Returns:
        RiskResult with score, decision, level, and explanation.
    """
    score = 0
    breakdown: dict[str, int] = {}

    # ── Scoring rules ───────────────────────────────────────────────────
    # 1. Credit score (from DB)
    if applicant.credit_score > 700:
        score += 30
        breakdown["credit_score_above_700"] = 30
    elif applicant.credit_score > 500:
        score += 15
        breakdown["credit_score_above_500"] = 15
    else:
        breakdown["credit_score_low"] = 0

    # 2. Monthly income (from DB)
    if applicant.monthly_income > 10_000:
        score += 15
        breakdown["monthly_income_above_10k"] = 15
    elif applicant.monthly_income > 5_000:
        score += 8
        breakdown["monthly_income_above_5k"] = 8
    else:
        breakdown["monthly_income_low"] = 0

    # 3. Previous defaults (from DB)
    if applicant.previous_defaults == 0:
        score += 15
        breakdown["no_previous_defaults"] = 15
    else:
        deduction = min(applicant.previous_defaults * 10, 15)
        breakdown[f"previous_defaults_{applicant.previous_defaults}"] = -deduction
        score -= deduction

    # 4. Existing loans (from DB)
    if applicant.existing_loans < 2:
        score += 10
        breakdown["existing_loans_under_2"] = 10
    else:
        breakdown[f"existing_loans_{applicant.existing_loans}"] = 0

    # 5. Loan-to-income ratio
    if applicant.monthly_income > 0 and applicant.requested_loan_amount < applicant.monthly_income * 10:
        score += 10
        breakdown["loan_within_10x_income"] = 10
    else:
        breakdown["loan_exceeds_10x_income"] = 0

    # 6. Banking relationship (from DB)
    if applicant.years_with_bank >= 5:
        score += 10
        breakdown["long_banking_relationship"] = 10
    elif applicant.years_with_bank >= 2:
        score += 5
        breakdown["moderate_banking_relationship"] = 5
    else:
        breakdown["short_banking_relationship"] = 0

    # 7. Client known to bank
    if applicant.client_found_in_db:
        score += 10
        breakdown["known_client"] = 10
    else:
        breakdown["unknown_client"] = 0

    # Clamp score
    score = max(0, min(100, score))

    # ── Decision ────────────────────────────────────────────────────────
    if score >= RISK_LOW_THRESHOLD:
        decision = "Approved"
        risk_level = "LOW"
    elif score >= RISK_MEDIUM_THRESHOLD:
        decision = "Manual Review"
        risk_level = "MEDIUM"
    else:
        decision = "Rejected"
        risk_level = "HIGH"

    # ── LLM-generated explanation ───────────────────────────────────────
    explanation = _generate_explanation(applicant, score, decision, risk_level, breakdown)

    result = RiskResult(
        score=score,
        decision=decision,
        risk_level=risk_level,
        explanation=explanation,
        scoring_breakdown=breakdown,
    )

    # ── Audit log ───────────────────────────────────────────────────────
    insert_audit_log(
        agent_name="RiskAgent",
        action="RISK_ASSESSMENT_COMPLETE",
        input_summary=f"Applicant: {applicant.full_name}, Credit: {applicant.credit_score}",
        output_summary=f"Score: {score}, Decision: {decision}, Level: {risk_level}",
        decision_reference=decision,
    )

    return result


def _generate_explanation(
    applicant: ApplicantData,
    score: int,
    decision: str,
    risk_level: str,
    breakdown: dict,
) -> str:
    """Use Llama 3.2 to generate a human-readable risk explanation.
    Falls back to deterministic text immediately if LLM is slow/fails."""
    try:
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            future = pool.submit(_call_llm_explanation, applicant, score, decision, risk_level, breakdown)
            return future.result(timeout=60)  # 60s max for explanation
    except Exception:
        # Fallback to deterministic explanation
        return (
            f"Risk score: {score}/100 ({risk_level} risk). "
            f"Decision: {decision}. "
            f"Credit score: {applicant.credit_score}, "
            f"Income: {applicant.monthly_income:,.0f} MAD, "
            f"Requested: {applicant.requested_loan_amount:,.0f} MAD. "
            f"Breakdown: {breakdown}"
        )


def _call_llm_explanation(
    applicant: ApplicantData,
    score: int,
    decision: str,
    risk_level: str,
    breakdown: dict,
) -> str:
    """Actual LLM call for explanation — separated for timeout wrapping."""
    # Build readable breakdown
    positive = [k for k, v in breakdown.items() if v > 0]
    negative = [k for k, v in breakdown.items() if v <= 0]

    system_prompt = (
        "You are a senior credit risk analyst at Attijariwafa Bank. "
        "Write a 3-4 sentence professional explanation of the loan decision below. "
        "Reference specific data points from the bank database records. "
        "Be factual and consistent with the data provided. "
        "IMPORTANT: A higher risk score means LOWER risk. "
        "100/100 is the BEST possible score (lowest risk). "
        "0/100 is the WORST possible score (highest risk). "
        "Do NOT contradict the score or decision."
    )

    db_status = "KNOWN CLIENT (found in bank records)" if applicant.client_found_in_db else "UNKNOWN CLIENT (not in bank records)"

    user_prompt = (
        f"Applicant: {applicant.full_name}\n"
        f"Database Status: {db_status}\n"
        f"Credit Score: {applicant.credit_score} (above 700 is excellent)\n"
        f"Monthly Income: {applicant.monthly_income:,.0f} MAD\n"
        f"Employment: {applicant.employment_status}"
        f"{' at ' + applicant.employer_name if applicant.employer_name else ''}\n"
        f"Requested Loan: {applicant.requested_loan_amount:,.0f} MAD\n"
        f"Loan-to-Income Ratio: {applicant.requested_loan_amount / max(applicant.monthly_income, 1):.1f}x\n"
        f"Years with Bank: {applicant.years_with_bank}\n"
        f"Avg Account Balance: {applicant.avg_account_balance:,.0f} MAD\n"
        f"Existing Loans: {applicant.existing_loans}\n"
        f"Previous Defaults: {applicant.previous_defaults}\n"
        f"Total Borrowed (historical): {applicant.total_amount_borrowed:,.0f} MAD\n"
        f"Current Active Debt: {applicant.current_active_debt:,.0f} MAD\n"
        f"Risk Score: {score}/100 (higher = better)\n"
        f"Risk Level: {risk_level}\n"
        f"Decision: {decision}\n"
        f"Strengths: {', '.join(positive) if positive else 'None'}\n"
        f"Weaknesses: {', '.join(negative) if negative else 'None'}"
    )
    return invoke_llm(system_prompt, user_prompt)
