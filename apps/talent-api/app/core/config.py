from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite:///./talent.db"

    # Lever is owned by the Recruitment Source domain (recruitment-api) —
    # talent-api holds NO Lever key. It consumes postings/candidacies over
    # the recruitment-api HTTP contract. HubSpot moved to the Commercial/CRM
    # domain skeleton (commercial-api) — talent-api holds no HubSpot key
    # either (Architecture Completion Plan Wave F).
    integrations_mode: str = "mock"
    recruitment_api_url: str = "http://localhost:8005"

    azure_storage_connection_string: str = ""

    api_cors_origins: str = (
        "http://localhost:3000,http://localhost:3001,http://localhost:3002,"
        "http://127.0.0.1:3000,http://127.0.0.1:3001,http://127.0.0.1:3002"
    )

    # Must match platform-api's PLATFORM_JWT_SECRET — talent-api verifies tokens
    # locally from claims, it never calls Platform Core to authenticate a
    # request (see packages/auth-client-py).
    platform_jwt_secret: str = "dev-only-insecure-secret-change-me"
    jwt_algorithm: str = "HS256"

    platform_api_url: str = "http://localhost:8000"
    # Must match platform-api's INTERNAL_SERVICE_SECRET.
    internal_service_secret: str = "dev-only-internal-secret-change-me"

    # DijiTalentFlow magic-link external client sessions — a DELIBERATELY
    # SEPARATE signing secret + issuer from platform_jwt_secret/
    # "dijione-dev-identity" (approved security amendment). An
    # internally-signed staff token must never verify against this secret,
    # and an externally-signed session must never verify against
    # platform_jwt_secret — see get_talent_external_scope in app/api/deps.py.
    # Local-dev-only default; production provisioning is a future,
    # separate cloud task, not something this value needs to anticipate.
    external_session_jwt_secret: str = "dev-only-external-session-secret-change-me"
    external_session_jwt_issuer: str = "dijitalent-external"
    # Short-lived by design: an external session cannot be refreshed — the
    # SPA silently re-redeems the stored raw token for a fresh session
    # while the grant is still valid (revoke/expiry then stops it within
    # this window). Kept inside the plan's 30–60 min band.
    external_session_jwt_ttl_minutes: int = 45
    # Origin of the Client Talent Review Workspace (talentflow-portal).
    # Used only to build the one-time access URL a TA copies —
    # ``<base>/access#<token>`` (token in the fragment, never the path or
    # query). Local dev default; the real hostname is future cloud config.
    external_portal_base_url: str = "http://localhost:3100"
    # Default grant lifetime when a TA does not specify one (plan B.5).
    external_grant_default_expiry_days: int = 14

    # Portal OTP challenge settings (Enhancement 1).
    portal_otp_validity_minutes: int = 5
    portal_otp_max_attempts: int = 5
    portal_otp_resend_cooldown_seconds: int = 60
    # HMAC key for OTP code storage — dedicated KV secret (C.3).
    # Dev default is insecure; production must inject a 32-byte random value.
    portal_otp_hmac_secret: str = "dev-only-otp-hmac-secret-change-me"
    # Dedicated Fernet encryption key for recoverable token storage (Copy Link).
    # Production: a 32-byte random value stored in Key Vault (C.9).
    token_encryption_secret: str = "dev-only-token-encryption-secret-change-me"

    # Mail transport for talent-api (OTP emails to portal users).
    # Same pattern as atwork-api: "null" | "graph".
    mail_transport: str = "null"
    # Policy: "disabled" | "internal_allowlist" | "production"
    mail_policy: str = "disabled"
    mail_shared_mailbox: str = "appassistant@dijitalteam.com"
    # Comma-separated allowlist for internal_allowlist policy (UAT only).
    mail_allowlist: str = ""
    graph_base_url: str = "https://graph.microsoft.com/v1.0"

    @model_validator(mode="after")
    def _reject_insecure_secrets_when_deployed(self) -> "Settings":
        # Every hosted environment uses a server database; SQLite is local/CI
        # only. A dev-only default reaching a hosted environment must stop
        # the process rather than silently sign or encrypt with a known key.
        if self.is_sqlite or self.app_env == "test":
            return self
        insecure = [
            name
            for name in (
                "platform_jwt_secret",
                "internal_service_secret",
                "external_session_jwt_secret",
                "portal_otp_hmac_secret",
                "token_encryption_secret",
            )
            if getattr(self, name).startswith("dev-only")
        ]
        insecure += [
            name
            for name in ("portal_otp_hmac_secret", "token_encryption_secret")
            if name not in insecure and len(getattr(self, name)) < 32
        ]
        if insecure:
            raise ValueError(f"Insecure or missing secrets for a deployed database: {', '.join(insecure)}")
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.api_cors_origins.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
