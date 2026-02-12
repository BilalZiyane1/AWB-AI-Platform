"""
Notification Agent — Sends REAL email to applicant via SMTP/TLS.
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM
from database import insert_audit_log


def send_decision_email(
    to_email: str,
    applicant_name: str,
    risk_score: int,
    decision: str,
    explanation: str,
    compliance_status: str,
    compliance_issues: list[str] | None = None,
) -> tuple[bool, str]:
    """
    Send a real email to the applicant with the loan decision.

    Args:
        to_email: Recipient email address.
        applicant_name: Full name of the applicant.
        risk_score: Numeric risk score (0-100).
        decision: Final decision string.
        explanation: Human-readable explanation.
        compliance_status: PASS or FAIL.
        compliance_issues: List of compliance issues (if any).

    Returns:
        Tuple of (success: bool, error_message: str).
    """
    # ── Validate SMTP config ────────────────────────────────────────────
    if not SMTP_USER or not SMTP_PASSWORD:
        msg = "SMTP credentials not configured (set SMTP_USER and SMTP_PASSWORD env vars)."
        insert_audit_log(
            agent_name="NotificationAgent",
            action="EMAIL_SKIPPED",
            input_summary=f"To: {to_email}",
            output_summary=msg,
        )
        return False, msg

    # ── Build email ─────────────────────────────────────────────────────
    subject = f"AWB Loan Application Decision — {decision}"
    body = _build_email_body(
        applicant_name, risk_score, decision,
        explanation, compliance_status, compliance_issues or [],
    )

    message = MIMEMultipart("alternative")
    message["From"] = SMTP_FROM
    message["To"] = to_email
    message["Subject"] = subject
    message.attach(MIMEText(body, "plain", "utf-8"))
    message.attach(MIMEText(_build_html_body(
        applicant_name, risk_score, decision,
        explanation, compliance_status, compliance_issues or [],
    ), "html", "utf-8"))

    # ── Send via SMTP/TLS ───────────────────────────────────────────────
    try:
        # Try SMTP+STARTTLS on port 587 first, fall back to SMTP_SSL on 465
        if SMTP_PORT == 465:
            import ssl
            ctx = ssl.create_default_context()
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=5, context=ctx) as server:
                server.login(SMTP_USER, SMTP_PASSWORD)
                server.sendmail(SMTP_FROM, to_email, message.as_string())
        else:
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=5) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(SMTP_USER, SMTP_PASSWORD)
                server.sendmail(SMTP_FROM, to_email, message.as_string())

        insert_audit_log(
            agent_name="NotificationAgent",
            action="EMAIL_SENT",
            input_summary=f"To: {to_email}",
            output_summary=f"Decision: {decision}, Subject: {subject}",
        )
        return True, ""

    except smtplib.SMTPAuthenticationError as e:
        error = f"SMTP authentication failed: {e}"
    except smtplib.SMTPConnectError as e:
        error = f"SMTP connection failed: {e}"
    except smtplib.SMTPException as e:
        error = f"SMTP error: {e}"
    except Exception as e:
        error = f"Email sending failed: {e}"

    insert_audit_log(
        agent_name="NotificationAgent",
        action="EMAIL_FAILED",
        input_summary=f"To: {to_email}",
        output_summary=error[:400],
    )
    return False, error


# ── Email body builders ──────────────────────────────────────────────────────

def _build_email_body(
    name: str,
    score: int,
    decision: str,
    explanation: str,
    compliance: str,
    issues: list[str],
) -> str:
    """Plain-text email body."""
    lines = [
        f"Dear {name},",
        "",
        "Thank you for your loan application with Attijariwafa Bank.",
        "",
        "═══ APPLICATION DECISION ═══",
        "",
        f"  Risk Score    : {score} / 100",
        f"  Decision      : {decision}",
        f"  Compliance    : {compliance}",
        "",
        "═══ EXPLANATION ═══",
        "",
        explanation,
    ]

    if issues:
        lines += [
            "",
            "═══ COMPLIANCE NOTES ═══",
            "",
        ]
        for issue in issues:
            lines.append(f"  • {issue}")

    lines += [
        "",
        "If you have questions, please contact your branch advisor.",
        "",
        "Best regards,",
        "AWB Credit Assessment Team",
        "Attijariwafa Bank",
    ]
    return "\n".join(lines)


def _build_html_body(
    name: str,
    score: int,
    decision: str,
    explanation: str,
    compliance: str,
    issues: list[str],
) -> str:
    """HTML email body with AWB branding."""
    # Decision color
    if decision == "Approved":
        badge_color = "#22c55e"
    elif decision == "Rejected":
        badge_color = "#DA291C"
    else:
        badge_color = "#D4A017"

    issues_html = ""
    if issues:
        items = "".join(f"<li style='margin:4px 0;'>{i}</li>" for i in issues)
        issues_html = f"""
        <div style="margin-top:20px;padding:15px;background:#fef3c7;border-radius:8px;">
            <strong style="color:#92400e;">⚠ Compliance Notes:</strong>
            <ul style="margin:8px 0 0 0;padding-left:20px;color:#78350f;">{items}</ul>
        </div>
        """

    return f"""
    <div style="font-family:'Segoe UI',Arial,sans-serif;max-width:600px;margin:0 auto;">
        <!-- Header -->
        <div style="background:linear-gradient(135deg,#D4A017,#DA291C);padding:25px;border-radius:12px 12px 0 0;">
            <h1 style="color:white;margin:0;font-size:22px;">Attijariwafa Bank</h1>
            <p style="color:rgba(255,255,255,0.9);margin:5px 0 0;font-size:13px;">Loan Application Decision</p>
        </div>

        <!-- Body -->
        <div style="background:white;padding:30px;border:1px solid #e5e7eb;border-top:none;">
            <p style="color:#374151;font-size:15px;">Dear <strong>{name}</strong>,</p>
            <p style="color:#6b7280;font-size:14px;">Thank you for your loan application. Here is your assessment result:</p>

            <!-- Decision card -->
            <div style="background:#f9fafb;border-radius:10px;padding:20px;margin:20px 0;text-align:center;">
                <div style="font-size:36px;font-weight:700;color:#111827;">{score}<span style="font-size:18px;color:#9ca3af;">/100</span></div>
                <div style="margin-top:10px;">
                    <span style="background:{badge_color};color:white;padding:6px 20px;border-radius:20px;font-size:14px;font-weight:600;">
                        {decision}
                    </span>
                </div>
                <div style="margin-top:8px;font-size:12px;color:#6b7280;">Compliance: {compliance}</div>
            </div>

            <!-- Explanation -->
            <div style="padding:15px;background:#f3f4f6;border-radius:8px;color:#374151;font-size:14px;line-height:1.6;">
                {explanation}
            </div>

            {issues_html}

            <hr style="border:none;border-top:1px solid #e5e7eb;margin:25px 0;">
            <p style="color:#9ca3af;font-size:12px;">
                If you have questions, contact your branch advisor.<br>
                This is an automated assessment and may be subject to further review.
            </p>
        </div>

        <!-- Footer -->
        <div style="background:#1f2937;padding:15px;border-radius:0 0 12px 12px;text-align:center;">
            <p style="color:#9ca3af;margin:0;font-size:11px;">© {__import__('datetime').datetime.now().year} Attijariwafa Bank — All rights reserved</p>
        </div>
    </div>
    """
