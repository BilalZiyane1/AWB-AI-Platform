"""
Extractor Agent — Parses PDF text via Llama 3.2 into basic application data.
Only extracts what the applicant submitted in the PDF form.
Bank-internal data (credit score, loan history etc.) comes from the database.
"""

from models import PDFApplicationData
from services.pdf_service import extract_text_from_pdf
from services.llama_service import invoke_llm_json
from database import insert_audit_log
from config import AUDIT_TRUNCATE_LENGTH
from pydantic import ValidationError


EXTRACTION_SYSTEM_PROMPT = """You are a data extraction assistant. Extract EXACTLY these 4 fields from the loan application.
Return ONLY a JSON object with these exact keys — no extra text, no markdown:

  full_name  — the applicant's full name (string)
  email  — the applicant's email address (string)
  national_id  — the national ID / CIN number (string)
  requested_loan_amount  — the loan amount requested in MAD (number, no commas)

Example: {"full_name":"Ali Tazi","email":"ali@mail.com","national_id":"XY123456","requested_loan_amount":150000}"""

# Map common LLM field-name variations to our expected keys
_FIELD_ALIASES = {
    "name": "full_name",
    "fullname": "full_name",
    "applicant_name": "full_name",
    "email_address": "email",
    "cin": "national_id",
    "id": "national_id",
    "national_id_cin": "national_id",
    "loan_amount": "requested_loan_amount",
    "amount": "requested_loan_amount",
    "requested_amount": "requested_loan_amount",
    "loan_amount_mad": "requested_loan_amount",
    "requested_loan_amount_mad": "requested_loan_amount",
}


def _normalize_keys(data: dict) -> dict:
    """Map common LLM key variations to expected field names."""
    normalized = {}
    for k, v in data.items():
        key = k.strip().lower().replace(" ", "_")
        canonical = _FIELD_ALIASES.get(key, key)
        normalized[canonical] = v
    # Ensure loan amount is a number (strip commas, currency symbols)
    if "requested_loan_amount" in normalized:
        val = normalized["requested_loan_amount"]
        if isinstance(val, str):
            val = val.replace(",", "").replace("MAD", "").replace("mad", "").strip()
            try:
                normalized["requested_loan_amount"] = float(val)
            except ValueError:
                pass
    return normalized


def extract_applicant_data(pdf_path: str) -> PDFApplicationData:
    """
    Full extraction pipeline: PDF → text → Llama 3.2 → validated PDFApplicationData.

    Only extracts fields present in the application form itself.
    Bank records (credit score, income, defaults) will be fetched separately.

    Args:
        pdf_path: Path to the uploaded PDF file.

    Returns:
        Validated PDFApplicationData model.

    Raises:
        ValueError: If extraction or validation fails.
    """
    # Step 1: Extract text from PDF
    try:
        pdf_text = extract_text_from_pdf(pdf_path)
    except (FileNotFoundError, ValueError) as e:
        insert_audit_log(
            agent_name="ExtractorAgent",
            action="PDF_EXTRACTION_FAILED",
            input_summary=str(pdf_path),
            output_summary=str(e),
        )
        raise ValueError(f"PDF extraction failed: {e}")

    # Step 2: Send to Llama 3.2 for structured extraction
    user_prompt = (
        f"Extract the applicant information from the following loan application:\n\n"
        f"{pdf_text[:4000]}"  # Limit context window usage
    )

    try:
        extracted = invoke_llm_json(EXTRACTION_SYSTEM_PROMPT, user_prompt)
    except ValueError as e:
        insert_audit_log(
            agent_name="ExtractorAgent",
            action="LLM_EXTRACTION_FAILED",
            input_summary=pdf_text[:AUDIT_TRUNCATE_LENGTH],
            output_summary=str(e),
        )
        raise ValueError(f"LLM extraction failed: {e}")

    # Step 3: Normalize keys and validate with Pydantic
    extracted = _normalize_keys(extracted)
    try:
        applicant = PDFApplicationData(**extracted)
    except ValidationError as e:
        insert_audit_log(
            agent_name="ExtractorAgent",
            action="VALIDATION_FAILED",
            input_summary=str(extracted)[:AUDIT_TRUNCATE_LENGTH],
            output_summary=str(e)[:AUDIT_TRUNCATE_LENGTH],
        )
        raise ValueError(f"Extracted data validation failed: {e}")

    # Step 4: Log success
    insert_audit_log(
        agent_name="ExtractorAgent",
        action="EXTRACTION_SUCCESS",
        input_summary=f"PDF: {pdf_path}",
        output_summary=f"Applicant: {applicant.full_name}, ID: {applicant.national_id}",
    )

    return applicant
