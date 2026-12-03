"""DijiTalentFlow portal verification email, rendered with the shared DijiOne
email layout (``mail_client_py.templates``). The subject is fixed by the
approved requirement and never contains the code."""

from __future__ import annotations

from mail_client_py.templates import EmailContent, EmailItem, render_email

OTP_SUBJECT = "DijiTalentFlow – Your verification code"


def otp_verification_email(otp_code: str, contact_name: str, validity_minutes: int) -> tuple[str, str]:
    greeting = f"Hello {contact_name}," if contact_name else "Hello,"
    rendered = render_email(
        EmailContent(
            application_name="DijiTalentFlow",
            heading="Your verification code",
            paragraphs=[
                greeting,
                "Use the code below to open your Client Talent Review Workspace.",
                f"The code expires in {validity_minutes} minutes and can be used once. "
                "Requesting a new code cancels this one.",
            ],
            items=[EmailItem(label=otp_code, detail="verification code")],
            footer_note=(
                "Dijital Team will never ask you for this code. Do not share it or forward this email. "
                "If you did not try to open a DijiTalentFlow link, ignore this message — "
                "nobody can access the workspace without the code."
            ),
        )
    )
    return OTP_SUBJECT, rendered.html
