using './main.bicep'

// DijiOne DEV workloads. Run AFTER foundation.dev + init-secrets.sh.
// `imageDigests` is injected at deploy time from the build record; `imageTag`
// is only for a first bring-up before the pipeline records digests.
param environmentName = 'dev'
param location = 'southeastasia'

// Shared non-prod registry (DEV + UAT), lives in rg-dijione-shared.
param imageRegistryLoginServer = 'crdijionenonprod.azurecr.io'
param imageRegistryName = 'crdijionenonprod'
param imageRegistryResourceGroup = 'rg-dijione-shared'

// Digest-first. Leave empty + pass imageTag for the very first bring-up.
param imageDigests = {}
param imageTag = 'REPLACED_AT_DEPLOY'

param deployBirthday = true
param deployCommercial = false

// DijiAtWork is live in DEV (deployed PR #205 ad73175, 2026-11-25).
param deployAtwork = true

// Diji On-site (docs/onsite/architecture.md). Reads the ONE shared Diji On-site Attendance source
// (rg-diji-onsite-attendance), exactly like UAT and PROD (deploy/bicep/onsite-release.bicep).
param deployOnsite = true
param onsiteIntegrationsMode = 'live'
param onsiteSqlServer = 'sql-diji-onsite-attendance.database.windows.net'
param onsiteSqlDatabase = 'sqldb-diji-onsite-attendance'

// Lean DEV (Amendment 8): smallest container size; every service scales to
// zero except the floors below; ceiling of 1. Cold start is acceptable in DEV.
param containerCpu = '0.25'
param containerMemory = '0.5Gi'
// recruitment-api keeps one warm replica in DEV — equals live DEV
// (min 1 / max 1, verified 2026-11-13). Declared so a full main.bicep run
// does not silently scale it back to zero.
param minReplicas = {
  'recruitment-api': 1
}
param maxReplicasDefault = 1
param maxReplicasOverrides = {}
param seedDevIdentities = true
// Populate talent_dev.clients extension rows from the canonical directory so
// the governed DTC tags resolve (PostingClientMapping VERIFIED).
param seedTalentClientExtensions = true

// Phase 4: real Microsoft Entra ID internal authentication for hosted DEV.
// authMode=entra disables the passwordless persona switcher (platform-api
// /api/auth/dev-* -> 404) and turns on the OIDC Authorization Code + PKCE
// flow. Requires the `entra-client-secret-dev` Key Vault secret (client
// secret of the `dijione-dev` app registration, appId below). The dev
// personas stay in the database for an explicit fallback: flip authMode
// back to 'dev' and redeploy.
param authMode = 'entra'
param entraTenantId = '2abce006-6ea2-4675-b39d-33e0a54c46c7'
param entraInternalEmailDomains = 'dijitalteam.com'
// Delegated application access administration: on in DEV since 2026-11-18 (docs/platform/delegated-access.md).
param delegatedAccessEnabled = true
param entraClientId = '2ea7f6b8-d3c2-4dda-b806-32549efeadb6'
// Custom domain — equals live DEV platform-api ENTRA_REDIRECT_URI/PUBLIC_BASE_URL.
param publicBaseUrl = 'https://dijione-dev.dijitalteam.com'

// Phase 4: controlled read-only source integrations. Flip a service to
// 'live' ONLY after its Key Vault key exists:
//   recruitment-api  -> lever-api-key-dev        (Lever, GET-only)
//   people-api       -> bamboohr-api-key-dev  + bamboohrSubdomain (read-only)
// Left 'mock' until the DEV provider credentials are provisioned.
param recruitmentIntegrationsMode = 'live'
param peopleIntegrationsMode = 'live'
// Phase 1 §1.9: birthday-api consumes live People data (via people-api) in DEV.
// EMAIL_SENDING_MODE stays mock — real Graph email is a UAT gate.
param birthdayIntegrationsMode = 'live'
param bamboohrSubdomain = 'dijitalteam'

// Post-completion DEV improvement: real Microsoft Entra ID B2B guest sign-in
// for the Birthday Supplier Portal. supplierAuthMode=entra 404s the
// dev persona routes (/api/birthday/internal/dev/supplier-*). Requires the
// `birthday-supplier-entra-secret-dev` Key Vault secret (client secret of
// the `dijione-birthday-supplier-dev` app registration, appId below). A
// verified guest still gets NO access without an ACTIVE Birthday
// SupplierUser. Flip back to 'dev' + redeploy to restore the persona picker.
param supplierAuthMode = 'entra'
param supplierEntraTenantId = '2abce006-6ea2-4675-b39d-33e0a54c46c7'
param supplierEntraClientId = '30e36193-f0e4-40d5-875b-db1ef6a3f2b0'
// Custom domain — equals live DEV birthday-api SUPPLIER_ENTRA_REDIRECT_URI/SUPPLIER_PUBLIC_BASE_URL.
param supplierPublicBaseUrl = 'https://supplierportal-dev.dijitalteam.com'

// Custom-domain ingress bindings that exist live (DNS + managed certificate
// created out-of-band). Declared so a main.bicep run keeps them instead of
// silently removing them (ACA ingress is desired-state).
param customDomains = {
  'shell-web': [ { name: 'dijione-dev.dijitalteam.com', certificateName: 'mc-cae-dijione-de-dijione-dev-diji-9506' } ]
  'birthday-supplier-web': [ { name: 'supplierportal-dev.dijitalteam.com', certificateName: 'mc-cae-dijione-de-supplierportal-d-3863' } ]
}

// DijiBirthday outbound mail — equals live DEV birthday-api env (previously
// set ad hoc). DEV sends real mail ONLY to active Email Safety recipients (docs/birthday/email-safety.md).
param birthdayMailTransport = 'graph'
param birthdayMailPolicy = 'internal_allowlist'
param birthdayMailSharedMailbox = 'appassistant@dijitalteam.com'

// DijiOne platform-api access notifications — DEV desired state. Real Graph mail ONLY to the
// individual Admin > Notifications test recipients (internal_allowlist). Applied to live DEV
// only after the Exchange grant verifies (deploy/runbooks/exchange-mail-rbac/README.md); until
// then mail-config-guard.sh reports this as an intended null -> graph change.
param platformMailTransport = 'graph'
param platformMailPolicy = 'internal_allowlist'
param platformMailSharedMailbox = 'appassistant@dijitalteam.com'

// DijiAtWork outbound mail — Exchange RBAC for Applications (DijiAtWork-Dev-MailSend)
// provisioned 2026-11-26, scoped to DijiApps-AppAssistant-Mailbox-Scope.
param atworkMailTransport = 'graph'
param atworkMailPolicy = 'internal_allowlist'
param atworkMailSharedMailbox = 'appassistant@dijitalteam.com'
// Named testers only, never a whole domain: the reminder job runs every 15 minutes against
// real staff attendance records. Empty = every recipient is blocked (in-app still works).
param atworkMailAllowlist = ''
param atworkAppUrl = 'https://shell-web.livelypebble-890e141a.southeastasia.azurecontainerapps.io'

// DijiTalentFlow portal OTP mail (talent-api). DEV: internal_allowlist (send
// only to allow-listed addresses) — Exchange RBAC provisioned alongside atwork.
// OTP emails are silenced until an allowed recipient is added to talentMailAllowlist.
// PROD: talentMailTransport='graph' + talentMailPolicy='production' pending
// Exchange RBAC provisioning for talent-api's managed identity (APPROVAL GATE).
param talentMailTransport = 'graph'
param talentMailPolicy = 'internal_allowlist'
param talentMailSharedMailbox = 'appassistant@dijitalteam.com'
param talentMailAllowlist = ''

// External DijiTalentFlow client portal origin used by talent-api for portal
// links (EXTERNAL_PORTAL_BASE_URL). Equals live DEV talent-api (verified
// 2026-11-13); omitting it made a full main.bicep run remove the variable.
param externalPortalBaseUrl = 'https://talentflow-portal-web.livelypebble-890e141a.southeastasia.azurecontainerapps.io'
