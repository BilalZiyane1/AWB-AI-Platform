"""
Audit Logger Agent — Wraps structured audit logging for all agents.
All entries use UTC timestamps and truncated summaries.
"""

from database import insert_audit_log
from models import AuditLogEntry


def log_audit(entry: AuditLogEntry) -> None:
    """
    Persist an audit log entry to the SQLite database.

    Args:
        entry: Structured audit log data.
    """
    insert_audit_log(
        agent_name=entry.agent_name,
        action=entry.action,
        input_summary=entry.input_summary,
        output_summary=entry.output_summary,
        decision_reference=entry.decision_reference,
    )


def log_pipeline_start(filename: str) -> None:
    """Log the start of a loan analysis pipeline."""
    insert_audit_log(
        agent_name="PipelineOrchestrator",
        action="PIPELINE_STARTED",
        input_summary=f"File: {filename}",
        output_summary="Loan analysis pipeline initiated.",
    )


def log_pipeline_end(
    applicant_name: str,
    decision: str,
    email_sent: bool,
) -> None:
    """Log the completion of a loan analysis pipeline."""
    insert_audit_log(
        agent_name="PipelineOrchestrator",
        action="PIPELINE_COMPLETED",
        input_summary=f"Applicant: {applicant_name}",
        output_summary=f"Decision: {decision}, Email sent: {email_sent}",
        decision_reference=decision,
    )


def log_pipeline_error(filename: str, error: str) -> None:
    """Log a pipeline-level failure."""
    insert_audit_log(
        agent_name="PipelineOrchestrator",
        action="PIPELINE_FAILED",
        input_summary=f"File: {filename}",
        output_summary=f"Error: {error[:400]}",
    )
