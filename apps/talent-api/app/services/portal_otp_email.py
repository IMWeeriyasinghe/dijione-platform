"""Branded HTML email templates for DijiTalentFlow portal OTP verification.

Inline CSS only — no external stylesheets — so they render correctly in
Outlook and other clients that strip <head> styles.
"""

from __future__ import annotations

from html import escape

_BRAND = "#E85D04"
_TEXT = "#1A1A1A"
_TEXT_SEC = "#6B6B6B"
_BG = "#F9F5F0"
_WHITE = "#FFFFFF"
_BORDER = "#E5DDD5"


def _base_html(title: str, body_content: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title></head>
<body style="margin:0;padding:0;background:{_BG};font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:{_BG};padding:32px 16px;">
    <tr><td align="center">
      <table width="100%" cellpadding="0" cellspacing="0"
        style="max-width:560px;background:{_WHITE};border-radius:12px;border:1px solid {_BORDER};overflow:hidden;">
        <tr><td style="background:{_BRAND};padding:20px 32px;">
          <span style="color:{_WHITE};font-size:18px;font-weight:700;letter-spacing:-0.3px;">DijiTalentFlow</span>
          <span style="color:rgba(255,255,255,0.7);font-size:13px;margin-left:8px;">by Dijital Team</span>
        </td></tr>
        <tr><td style="padding:32px;">
          {body_content}
        </td></tr>
        <tr><td style="padding:16px 32px 24px;border-top:1px solid {_BORDER};">
          <p style="margin:0;font-size:12px;color:{_TEXT_SEC};">This verification code was requested for
the DijiTalentFlow Client Talent Review Workspace.
If you did not request access, you can safely ignore this message.</p>
        </td></tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""


def otp_verification_email(otp_code: str, contact_name: str, validity_minutes: int) -> tuple[str, str]:
    """Return (subject, html_body) for the portal OTP email."""
    name_safe = escape(contact_name) if contact_name else "there"
    subject = f"Your DijiTalentFlow verification code: {otp_code}"
    body = f"""
      <p style="margin:0 0 8px;font-size:16px;font-weight:600;color:{_TEXT};">Hello {name_safe},</p>
      <p style="margin:0 0 24px;font-size:14px;color:{_TEXT_SEC};">
        Use the verification code below to access your Client Talent Review Workspace.
        This code expires in {validity_minutes} minutes.
      </p>
      <div style="text-align:center;margin:0 0 24px;">
        <div style="display:inline-block;background:#F3ECE4;border-radius:10px;padding:20px 36px;">
          <span style="font-size:36px;font-weight:700;letter-spacing:8px;color:{_TEXT};font-family:monospace;">{otp_code}</span>
        </div>
      </div>
      <p style="margin:0;font-size:13px;color:{_TEXT_SEC};">
        Do not share this code with anyone. Dijital Team will never ask you for this code.
      </p>"""
    return subject, _base_html("DijiTalentFlow — Verify your access", body)
