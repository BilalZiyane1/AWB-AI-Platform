"""
AWB AI Platform — FastAPI Backend
  • Chat: Streams responses from local Llama 3.2 via Ollama + LangChain.
  • Loan Risk Analyzer: Multi-agent credit assessment pipeline.
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
import json
import asyncio
import time
import os
import shutil
from pathlib import Path

# Loan analyzer imports
from config import ALLOWED_UPLOAD_TYPES, MAX_UPLOAD_SIZE_MB, UPLOAD_DIR
from database import init_database, save_loan_application, get_full_client_profile, insert_audit_log
from models import LoanAnalysisResponse, ApplicantData
from agents.extractor_agent import extract_applicant_data
from agents.risk_agent import assess_risk
from agents.compliance_agent import check_compliance
from agents.audit_agent import log_pipeline_start, log_pipeline_end, log_pipeline_error
from agents.notification_agent import send_decision_email

# ── App setup ────────────────────────────────────────────────────────────────
app = FastAPI(title="AWB AI Platform", version="2.0.0")

# ── Initialize database on startup ──────────────────────────────────────────
@app.on_event("startup")
def startup():
    init_database()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── LLM configuration ───────────────────────────────────────────────────────
SYSTEM_PROMPT = (
    "You are an AI assistant for Attijariwafa Bank (AWB). "
    "You are helpful, professional, and provide clear, accurate answers. "
    "When appropriate, format your responses using Markdown (headings, "
    "bullet points, code blocks, bold, etc.). Always be courteous."
)

llm = ChatOllama(
    model="llama3.2",
    base_url="http://localhost:11434",
    temperature=0.7,
)


# ── Request / Response models ───────────────────────────────────────────────
class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    prompt: str
    history: list[ChatMessage] = []


# ── Helpers ──────────────────────────────────────────────────────────────────
def _build_messages(request: ChatRequest) -> list:
    """Convert the chat history + new prompt into LangChain message objects."""
    messages: list = [SystemMessage(content=SYSTEM_PROMPT)]
    for msg in request.history:
        if msg.role == "user":
            messages.append(HumanMessage(content=msg.content))
        else:
            messages.append(AIMessage(content=msg.content))
    messages.append(HumanMessage(content=request.prompt))
    return messages


async def _stream_response(request: ChatRequest):
    """Yield Server-Sent Events with token chunks from the LLM."""
    messages = _build_messages(request)
    try:
        async for chunk in llm.astream(messages):
            token = chunk.content
            if token:
                data = json.dumps({"token": token})
                yield f"data: {data}\n\n"
        yield "data: [DONE]\n\n"
    except Exception as exc:
        error = json.dumps({"error": str(exc)})
        yield f"data: {error}\n\n"


# ── Routes ───────────────────────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/chat")
async def chat(request: ChatRequest):
    """Stream an AI response for the given prompt + history."""
    return StreamingResponse(
        _stream_response(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ══════════════════════════════════════════════════════════════════════════════
# LOAN RISK ANALYZER — Multi-Agent Pipeline
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/analyze-loan", response_model=LoanAnalysisResponse)
async def analyze_loan(file: UploadFile = File(...)):
    """
    Full loan analysis pipeline:
      1. Validate uploaded PDF
      2. Extractor Agent   → structured applicant data
      3. Risk Agent        → deterministic scoring + LLM explanation
      4. Compliance Agent  → regulatory checks
      5. Audit Agent       → logs every step
      6. Notification Agent→ sends real email with decision
    """
    start_time = time.time()

    # ── Step 0: Validate file ───────────────────────────────────────────
    if file.content_type not in ALLOWED_UPLOAD_TYPES:
        raise HTTPException(400, f"Invalid file type: {file.content_type}. Only PDF is allowed.")

    # Save uploaded file to disk
    filename = file.filename or "upload.pdf"
    safe_name = f"{int(time.time())}_{filename}"
    file_path = UPLOAD_DIR / safe_name

    try:
        with open(file_path, "wb") as f:
            content = await file.read()
            if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
                raise HTTPException(400, f"File too large. Max {MAX_UPLOAD_SIZE_MB}MB.")
            f.write(content)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to save file: {e}")

    # ── Pipeline execution ──────────────────────────────────────────────
    try:
        log_pipeline_start(filename)

        # Run the sync pipeline in a thread to avoid blocking the event loop
        result = await asyncio.to_thread(
            _run_pipeline, str(file_path), filename
        )

        result["processing_time_seconds"] = round(time.time() - start_time, 2)
        return LoanAnalysisResponse(**result)

    except ValueError as e:
        log_pipeline_error(filename, str(e))
        raise HTTPException(422, detail=str(e))
    except Exception as e:
        log_pipeline_error(filename, str(e))
        raise HTTPException(500, detail=f"Pipeline error: {e}")
    finally:
        # Clean up uploaded file
        if file_path.exists():
            file_path.unlink(missing_ok=True)


def _run_pipeline(file_path: str, filename: str) -> dict:
    """Synchronous pipeline — runs in a thread via asyncio.to_thread."""
    # Agent 1: Extract basic applicant data from PDF (name, ID, email, loan amount)
    pdf_data = extract_applicant_data(file_path)

    # Step 2: Enrich with bank database records
    client_profile = get_full_client_profile(pdf_data.national_id)

    if client_profile:
        # Client found — merge PDF request with bank records
        applicant = ApplicantData(
            full_name=pdf_data.full_name,
            email=pdf_data.email,
            national_id=pdf_data.national_id,
            requested_loan_amount=pdf_data.requested_loan_amount,
            # All below from bank DB
            monthly_income=client_profile["monthly_income"],
            employment_status=client_profile["employment_status"],
            employer_name=client_profile["employer_name"],
            credit_score=client_profile["credit_score"],
            existing_loans=client_profile["existing_loans"],
            years_with_bank=client_profile["years_with_bank"],
            avg_account_balance=client_profile["avg_account_balance"],
            previous_defaults=client_profile["previous_defaults"],
            total_amount_borrowed=client_profile["total_amount_borrowed"],
            current_active_debt=client_profile["current_active_debt"],
            client_found_in_db=True,
        )
        insert_audit_log(
            agent_name="DatabaseEnrichment",
            action="CLIENT_FOUND",
            input_summary=f"National ID: {pdf_data.national_id}",
            output_summary=(
                f"Client: {client_profile['full_name']}, "
                f"Credit: {client_profile['credit_score']}, "
                f"Income: {client_profile['monthly_income']:,.0f} MAD, "
                f"Defaults: {client_profile['previous_defaults']}, "
                f"Years: {client_profile['years_with_bank']}, "
                f"Active debt: {client_profile['current_active_debt']:,.0f} MAD"
            ),
        )
    else:
        # Client NOT in bank records — flag as unknown, use conservative defaults
        applicant = ApplicantData(
            full_name=pdf_data.full_name,
            email=pdf_data.email,
            national_id=pdf_data.national_id,
            requested_loan_amount=pdf_data.requested_loan_amount,
            monthly_income=0.0,
            employment_status="Unknown",
            employer_name=None,
            credit_score=0,
            existing_loans=0,
            years_with_bank=0,
            avg_account_balance=0.0,
            previous_defaults=0,
            total_amount_borrowed=0.0,
            current_active_debt=0.0,
            client_found_in_db=False,
        )
        insert_audit_log(
            agent_name="DatabaseEnrichment",
            action="CLIENT_NOT_FOUND",
            input_summary=f"National ID: {pdf_data.national_id}",
            output_summary="Client not found in bank database. Using conservative defaults.",
        )

    # Agent 3: Risk assessment (deterministic + LLM explanation with timeout)
    risk = assess_risk(applicant)

    # Agent 3: Compliance checks (pure logic, instant)
    compliance = check_compliance(applicant, risk)

    # Agent 4: Send email notification
    # Override recipient for testing — always send to our test email
    recipient_email = "bilal.ziyane1@gmail.com"
    email_sent, email_error = send_decision_email(
        to_email=recipient_email,
        applicant_name=applicant.full_name,
        risk_score=risk.score,
        decision=compliance.final_decision,
        explanation=risk.explanation,
        compliance_status=compliance.compliance_status,
        compliance_issues=compliance.issues,
    )

    # Save to DB
    save_loan_application({
        "national_id": applicant.national_id,
        "applicant_name": applicant.full_name,
        "email": applicant.email,
        "requested_amount": applicant.requested_loan_amount,
        "monthly_income": applicant.monthly_income,
        "credit_score": applicant.credit_score,
        "risk_score": risk.score,
        "risk_level": risk.risk_level,
        "decision": compliance.final_decision,
        "compliance_status": compliance.compliance_status,
        "compliance_issues": "; ".join(compliance.issues),
        "explanation": risk.explanation,
        "email_sent": 1 if email_sent else 0,
    })

    log_pipeline_end(applicant.full_name, compliance.final_decision, email_sent)

    return {
        "applicant": applicant.full_name,
        "email": applicant.email,
        "national_id": applicant.national_id,
        "risk_score": risk.score,
        "risk_level": risk.risk_level,
        "decision": compliance.final_decision,
        "compliance_status": compliance.compliance_status,
        "compliance_issues": compliance.issues,
        "explanation": risk.explanation,
        "email_sent": email_sent,
        "email_error": email_error if not email_sent else None,
        # Enrichment data
        "client_found_in_db": applicant.client_found_in_db,
        "credit_score": applicant.credit_score,
        "monthly_income": applicant.monthly_income,
        "employment_status": applicant.employment_status,
        "employer_name": applicant.employer_name,
        "years_with_bank": applicant.years_with_bank,
        "existing_loans": applicant.existing_loans,
        "previous_defaults": applicant.previous_defaults,
        "current_active_debt": applicant.current_active_debt,
    }


# ── Audit logs viewer (for debugging) ────────────────────────────────────────
@app.get("/audit-logs")
async def get_audit_logs(limit: int = 50):
    """Retrieve recent audit log entries."""
    from database import get_connection
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

