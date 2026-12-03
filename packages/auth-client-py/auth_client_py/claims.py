"""Verifies the signed authorization claims Platform Core embeds in every
access token (see ``apps/platform-api/app/services/claims_service.py``) and
exposes them as typed, immutable objects.

talent-api / birthday-api / spark-api use this instead of a database
join or a synchronous call back to Platform Core on every request — the
whole point of Phase 2.5's claims-based auth (CR §19-20). The trade-off is
staleness: a permission change in the Admin Center takes effect the next
time the affected user's token refreshes, not instantly. That trade-off is
made once here, not re-decided per service.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from jose import JWTError, jwt


class InvalidTokenError(Exception):
    pass


@dataclass(frozen=True)
class ModuleRoleClaims:
    role: str
    client_id: int | None
    client_ids: list[int] | None  # None == unrestricted (ALL_CLIENTS)
    permissions: frozenset[str] = field(default_factory=frozenset)
    # Durable client scope — a platform-owned ``Client.public_id`` (str),
    # stable across reseeds. ``client_id``/``client_ids`` above are the
    # legacy integer form kept for one migration cycle. ``None`` on
    # ``client_public_ids`` means unrestricted (ALL_CLIENTS); both default
    # to ``None`` when decoding a token minted before this field existed.
    client_public_id: str | None = None
    client_public_ids: list[str] | None = None

    def has(self, permission_key: str) -> bool:
        return permission_key in self.permissions


@dataclass(frozen=True)
class SupplierClaims:
    """Phase-Next §5 — carried alongside module_roles for
    BIRTHDAY_SUPPLIER users. ``supplier_id`` is resolved server-side at
    token-issuance time from the caller's own identity (Entra B2B guest
    ``oid`` -> SupplierUser -> supplier_id, or the dev persona provider
    doing the same lookup) — it is never a client-supplied value, and
    downstream authorization code must never accept a ``supplier_id``
    parameter from the request instead of this claim."""

    supplier_id: int
    supplier_user_id: int
    # Internal-admin read-only impersonation (DijiBirthday §C): when True
    # the token was minted for a staff member previewing the portal as this
    # supplier user — it carries only ``birthday.portal.access``, so every
    # mutating route 403s. ``impersonated_by`` is the staff user id.
    read_only: bool = False
    impersonated_by: int | None = None


@dataclass(frozen=True)
class ExternalClaims:
    """DijiTalentFlow magic-link external client/prospect sessions —
    carried alongside module_roles, parallel to ``SupplierClaims``.
    ``grant_id`` is the only thing this claim carries; every other fact
    about the session (which client, whether the grant is still valid) is
    resolved server-side from the ``MagicLinkGrant`` row it points at, on
    every request — never trusted from the claim or any request
    parameter. This claim exists only on tokens signed with talent-api's
    separate external-session signing secret (see
    ``get_talent_external_scope`` in ``apps/talent-api/app/api/deps.py``);
    it is never present on, and must never be honoured from, a token
    verified against the internal staff signing secret.

    ``otp_verified=True`` is set only by the /verify-otp endpoint after
    successful OTP confirmation.  Protected routes gate on this claim:
    a session minted at /redeem without OTP carries ``otp_verified=False``
    and is rejected on any protected endpoint when the grant has a
    contact_email (C.10)."""

    grant_id: int
    otp_verified: bool = False


@dataclass(frozen=True)
class ViewAsClaims:
    """Present on a read-only View-as token: a SUPER_ADMIN (``actor_id``) is looking at the
    application exactly as the employee named by the token's ``sub`` does. ``actor_av`` is the
    administrator's own access version when the session began."""

    session_id: str
    actor_id: int
    actor_name: str = ""
    actor_av: int = 0


@dataclass(frozen=True)
class AuthClaims:
    user_id: int
    is_active: bool
    full_name: str
    email: str
    platform_role: str
    platform_permissions: frozenset[str]
    module_roles: dict[str, ModuleRoleClaims]
    supplier: SupplierClaims | None = None
    external: ExternalClaims | None = None
    # The user's ``access_version`` when the session was issued; a token from before
    # the claim existed reads as 0.
    access_version: int = 0
    # Set for a View-as token. A token that says ``actor_type = view_as`` always yields a value here, even
    # if its detail claim is missing or malformed, so enforcement can never be skipped by omission.
    view_as: ViewAsClaims | None = None

    def module(self, module_key: str) -> ModuleRoleClaims | None:
        return self.module_roles.get(module_key)

    def has_platform_permission(self, permission_key: str) -> bool:
        return permission_key in self.platform_permissions


def decode_claims(
    token: str, *, secret: str, algorithm: str = "HS256", issuer: str = "dijione-dev-identity"
) -> AuthClaims:
    """Verify the token's signature and shape it into ``AuthClaims``.

    Raises ``InvalidTokenError`` for a bad signature, expired token, wrong
    issuer, or a payload missing the claims Platform Core is expected to
    have embedded (a token from before Phase 2.5, or from a
    misconfigured/EntraAuthProvider issuer, should fail loudly here rather
    than silently granting no access).
    """
    try:
        payload = jwt.decode(token, secret, algorithms=[algorithm], issuer=issuer)
    except JWTError as exc:
        raise InvalidTokenError(str(exc)) from exc

    try:
        user_id = int(payload["sub"])
        module_roles = {
            module_key: ModuleRoleClaims(
                role=claim["role"],
                client_id=claim.get("client_id"),
                client_ids=claim.get("client_ids"),
                permissions=frozenset(claim.get("permissions", [])),
                client_public_id=claim.get("client_public_id"),
                client_public_ids=claim.get("client_public_ids"),
            )
            for module_key, claim in payload.get("module_roles", {}).items()
        }
        supplier_claim_raw = payload.get("supplier")
        supplier_claim = (
            SupplierClaims(
                supplier_id=int(supplier_claim_raw["supplier_id"]),
                supplier_user_id=int(supplier_claim_raw["supplier_user_id"]),
                read_only=bool(supplier_claim_raw.get("read_only", False)),
                impersonated_by=supplier_claim_raw.get("impersonated_by"),
            )
            if supplier_claim_raw
            else None
        )
        external_claim_raw = payload.get("external")
        external_claim = (
            ExternalClaims(
                grant_id=int(external_claim_raw["grant_id"]),
                otp_verified=bool(external_claim_raw.get("otp_verified", False)),
            )
            if external_claim_raw
            else None
        )

        view_as_raw = payload.get("view_as")
        view_as_claim = None
        if view_as_raw is not None or payload.get("actor_type") == "view_as":
            raw = view_as_raw if isinstance(view_as_raw, dict) else {}
            try:
                view_as_claim = ViewAsClaims(
                    session_id=str(raw.get("session_id", "")), actor_id=int(raw.get("actor_id", 0)),
                    actor_name=str(raw.get("actor_name", "")), actor_av=int(raw.get("actor_av", 0)),
                )
            except (TypeError, ValueError):
                view_as_claim = ViewAsClaims(session_id="", actor_id=0)

        return AuthClaims(
            user_id=user_id,
            is_active=bool(payload.get("is_active", True)),
            full_name=payload.get("full_name", ""),
            email=payload.get("email", ""),
            platform_role=payload.get("platform_role", "PLATFORM_USER"),
            platform_permissions=frozenset(payload.get("platform_permissions", [])),
            module_roles=module_roles,
            supplier=supplier_claim,
            external=external_claim,
            access_version=int(payload.get("av", 0)),
            view_as=view_as_claim,
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidTokenError(f"Token is missing expected Phase 2.5 claims: {exc}") from exc
