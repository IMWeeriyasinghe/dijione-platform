from app.db.base import Base
from app.models.application import Application
from app.models.audit_outbox import AuditOutbox
from app.models.candidate import Candidate
from app.models.client import Client
from app.models.document import Document
from app.models.interview import Interview
from app.models.magic_link_grant import MagicLinkGrant
from app.models.message import Message
from app.models.portal_auth_rate_event import PortalAuthRateEvent
from app.models.portal_otp_challenge import PortalOtpChallenge
from app.models.posting_client_mapping import PostingClientMapping
from app.models.recruitment_posting_ref import RecruitmentPostingRef
from app.models.recruitment_reconcile_run import RecruitmentReconcileRun
from app.models.talent_request import TalentRequest

__all__ = [
    "Base",
    "Application",
    "AuditOutbox",
    "Candidate",
    "Client",
    "Document",
    "Interview",
    "MagicLinkGrant",
    "Message",
    "PortalAuthRateEvent",
    "PortalOtpChallenge",
    "PostingClientMapping",
    "RecruitmentPostingRef",
    "RecruitmentReconcileRun",
    "TalentRequest",
]
