// DijiOne — Azure WORKLOADS for one environment (DEV / UAT / PROD).
//
//   az deployment group create -g rg-dijione-<env> \
//     -f deploy/bicep/main.bicep -p deploy/bicep/main.<env>.bicepparam \
//     -p imageDigests='{...}'   (or -p imageTag=<gitsha> for a first bring-up)
//
// PREREQUISITES (Amendment 3): deploy/bicep/foundation.bicep has run AND
// deploy/init-secrets.sh has written every Key Vault secret value. This
// template only creates the Container Apps + Jobs; it references the Container
// Apps Environment and Key Vault as existing, and FAILS if a referenced secret
// is missing (correct — that means secret-init was skipped).
//
// Immutable-artifact model (Amendment 4): images are built ONCE and deployed by
// sha256 digest. `imageDigests` maps every deployed service to its digest;
// `imageTag` is retained only for the very first bring-up before the pipeline
// records digests. The SAME digest is promoted DEV -> UAT -> PROD (PROD via
// `az acr import`, see deploy/promote.sh).

targetScope = 'resourceGroup'

@description('dev | uat | prod.')
param environmentName string = 'dev'

@description('Azure region.')
param location string = 'southeastasia'

@description('Registry login server for THIS environment, e.g. crdijionenonprod.azurecr.io (dev/uat) or crdijioneprod.azurecr.io (prod).')
param imageRegistryLoginServer string

@description('Registry name, e.g. crdijionenonprod.')
param imageRegistryName string

@description('Resource group the registry lives in (rg-dijione-shared for dev/uat; rg-dijione-prod for prod).')
param imageRegistryResourceGroup string

@description('service -> sha256 digest, e.g. { "platform-api": "sha256:abc..." }. When set it MUST cover every deployed service.')
param imageDigests object = {}

@description('Fallback tag for a first bring-up only, when imageDigests is empty. A git SHA.')
param imageTag string = ''

@description('Deploy DijiBirthday (people-api, birthday-api, birthday-web, birthday-supplier-web + 2 jobs).')
param deployBirthday bool = true

@description('Deploy the commercial-api skeleton.')
param deployCommercial bool = false

@description('Deploy Diji On-site (onsite-api, onsite-web, migrate + sync jobs). Independently deployable/removable; requires people-api (deployed whenever DijiBirthday or Diji On-site is). See docs/onsite/architecture.md.')
param deployOnsite bool = false

@description('Deploy DijiAtWork (atwork-api, atwork-web, migrate and notification jobs). Independently deployable and removable. Separate authorization required before enabling.')
param deployAtwork bool = false

@description('onsite-api source mode. "mock" = MockOnsiteSource; "live" = SELECT-only Azure SQL onsite.* via the Container App system-assigned managed identity (no SQL password).')
@allowed([ 'mock', 'live' ])
param onsiteIntegrationsMode string = 'mock'

@description('Azure SQL server host name for the Diji On-site source (ingestion plane). Only used when onsiteIntegrationsMode == live.')
param onsiteSqlServer string = ''

@description('Azure SQL database name for the Diji On-site source. Only used when onsiteIntegrationsMode == live.')
param onsiteSqlDatabase string = ''

@description('onsite-sync-job cron (UTC). Every minute in every environment for near-real-time attendance (docs/onsite/deployment.md "Refresh cadence"); the run is single-flight and incremental.')
param onsiteSyncCron string = '* * * * *'

@description('Container size — lean floor by default (Amendment 8).')
param containerCpu string = '0.25'
param containerMemory string = '0.5Gi'

@description('Per-service replica floor. Empty = every service scales to zero (DEV/UAT). PROD sets platform-api + shell-web to 1.')
param minReplicas object = {}

@description('Default replica ceiling and per-service overrides.')
param maxReplicasDefault int = 1
param maxReplicasOverrides object = {}

@description('DEV only: create a Manual bootstrap-identity job that seeds the 5 staff dev-login personas (no business data). UAT/PROD create real users via the Admin Center.')
param seedDevIdentities bool = false

@description('Create a Manual bootstrap-talent-clients job that runs talent-api/scripts/seed.py — it pulls the canonical client directory from platform-api (GET /api/platform/internal/clients) and creates ONLY the talent-api clients extension rows (platform_client_id + name) in this environment, idempotent, no business data. Needed for the governed DTC tag -> Client resolution.')
param seedTalentClientExtensions bool = false

@description('Internal identity mode for platform-api. "dev" = the passwordless persona switcher; "entra" = real Microsoft Entra ID OIDC (Authorization Code + PKCE). "entra" also requires entraTenantId, entraClientId, publicBaseUrl, and the entra-client-secret-<env> Key Vault secret.')
@allowed([ 'dev', 'entra' ])
param authMode string = 'dev'

@description('Delegated application access administration (docs/platform/delegated-access.md): appointments and the /api/access endpoints. Off by default. Turning it off is always a safe rollback: existing suspensions stay enforced.')
param delegatedAccessEnabled bool = false

@description('Entra directory (tenant) id. Only used when authMode == entra.')
param entraTenantId string = ''

@description('Comma-separated email domains of internal employees. Empty disables default module access.')
param entraInternalEmailDomains string = ''

@description('Application (client) id of the per-environment DijiOne Entra app registration. Only used when authMode == entra.')
param entraClientId string = ''

@description('Public HTTPS origin of shell-web for this environment, e.g. https://shell-web.<env-domain>. Backs the Entra redirect URI and the front-channel logout redirect.')
param publicBaseUrl string = ''

@description('Base URL of the TalentFlow client portal, used to build access links. Empty leaves the app default, which only works locally.')
param externalPortalBaseUrl string = ''

@description('recruitment-api provider mode. "mock" = MockLeverClient; "live" = the GET-only LiveLeverClient, which also needs the lever-api-key-<env> Key Vault secret. Lever is READ-ONLY by construction (CLAUDE.md §60).')
@allowed([ 'mock', 'live' ])
param recruitmentIntegrationsMode string = 'mock'

@description('people-api provider mode. "mock" = MockBambooHrClient; "live" = the read-only live client, which also needs the bamboohr-api-key-<env> Key Vault secret and bamboohrSubdomain. Never writes to BambooHR.')
@allowed([ 'mock', 'live' ])
param peopleIntegrationsMode string = 'mock'

@description('BambooHR company subdomain (the <sub> in api.bamboohr.com/api/gateway.php/<sub>/v1). Only used when peopleIntegrationsMode == live.')
param bamboohrSubdomain string = ''

@description('birthday-api People-source mode. "mock" = MockEmployeeSource; "live" = PeopleApiEmployeeSource (consumes people-api over HTTP; birthday-api still holds NO BambooHR credential and no employee mirror). EMAIL_SENDING_MODE stays mock regardless (Phase 1 §1.9).')
@allowed([ 'mock', 'live' ])
param birthdayIntegrationsMode string = 'mock'

@description('Birthday Supplier Portal auth. "dev" = the seeded SupplierUser persona picker; "entra" = real Microsoft Entra ID B2B guest sign-in (Auth Code + PKCE) via birthday-api, which also needs the birthday-supplier-entra-secret-<env> Key Vault secret. Independent of the internal DijiOne authMode.')
@allowed([ 'dev', 'entra' ])
param supplierAuthMode string = 'dev'

@description('Entra directory (tenant) id for supplier B2B guest sign-in. Only used when supplierAuthMode == entra. Same directory as the internal tenant.')
param supplierEntraTenantId string = ''

@description('Application (client) id of the per-environment dijione-birthday-supplier Entra app registration. Only used when supplierAuthMode == entra.')
param supplierEntraClientId string = ''

@description('Public HTTPS origin of birthday-supplier-web, e.g. https://birthday-supplier-web.<env-domain>. Backs the supplier Entra redirect URI.')
param supplierPublicBaseUrl string = ''

// People / Workforce is a shared source domain: deployed whenever any
// consumer is (DijiBirthday's Employee contract, Diji On-site's Workforce
// Directory), never tied to one application module.
var deployPeople = deployBirthday || deployOnsite

// ---- DijiBirthday outbound mail (birthday-api only) ------------------------
// Previously set ad hoc with `az containerapp update --set-env-vars`, which a
// full main.bicep run silently wiped (env is desired-state). Empty transport
// = emit nothing = the app's fail-closed defaults (null transport, disabled
// policy). See docs/platform/email-architecture.md, docs/birthday/email-safety.md.
@description('birthday-api MAIL_TRANSPORT. "" = not set (app default "null"); "null" = simulated, never sends; "graph" = Microsoft Graph sendMail via birthday-api\'s own system-assigned managed identity.')
@allowed([ '', 'null', 'graph' ])
param birthdayMailTransport string = ''

@description('birthday-api MAIL_POLICY. "disabled" fails closed; "internal_allowlist" = DEV/UAT Email Safety allowlist only (never PROD); "production" = real supplier recipients.')
@allowed([ '', 'disabled', 'internal_allowlist', 'production' ])
param birthdayMailPolicy string = ''

@description('birthday-api MAIL_SHARED_MAILBOX — the one mailbox the managed identity sends as (Exchange RBAC-scoped). Required when birthdayMailTransport == "graph".')
param birthdayMailSharedMailbox string = ''

// ---- DijiAtWork outbound mail (atwork-api only) ----------------------------
// Same pattern as birthday-api and platform-api: empty transport = fail-closed defaults
// (null transport, internal_allowlist policy, nothing sent). atwork-api uses its OWN
// system-assigned managed identity and Exchange RBAC scope.
// deploy/mail-config-guard.sh must be extended to guard this service before UAT/PROD.
@description('atwork-api MAIL_TRANSPORT. "" = not set (app default "null"); "null" = simulated; "graph" = Microsoft Graph sendMail via atwork-api\'s system-assigned managed identity.')
@allowed([ '', 'null', 'graph' ])
param atworkMailTransport string = ''

@description('atwork-api MAIL_POLICY. "disabled" fails closed; "internal_allowlist" = DEV/UAT allowlist only (never PROD); "production" = real employee recipients.')
@allowed([ '', 'disabled', 'internal_allowlist', 'production' ])
param atworkMailPolicy string = ''

@description('atwork-api MAIL_SHARED_MAILBOX — mailbox the managed identity sends as. Required when atworkMailTransport == "graph".')
param atworkMailSharedMailbox string = ''

@description('Comma-separated email addresses or @domain entries allowed to receive atwork-api emails in DEV/UAT. Only honoured when atworkMailPolicy == "internal_allowlist".')
param atworkMailAllowlist string = ''

@description('Public base URL of the DijiAtWork application, e.g. https://shell-web.<env-domain>. Used as the base for email action links. Empty leaves the app default (localhost:3005 — links in emails will be broken).')
param atworkAppUrl string = ''

// ---- DijiOne access-notification mail (platform-api only) -------------------
// Same contract as birthday-api's: empty transport = emit nothing = the app's fail-closed
// defaults (null transport -> SIMULATED rows, nothing sent). platform-api uses its OWN
// system-assigned managed identity and its OWN Exchange RBAC scope (never birthday-api's).
// deploy/mail-config-guard.sh stops a deployment that would change the live values.
// See docs/platform/email-notifications.md.
@description('platform-api MAIL_TRANSPORT. "" = not set (app default "null"); "null" = simulated; "graph" = Microsoft Graph sendMail via platform-api\'s own system-assigned managed identity.')
@allowed([ '', 'null', 'graph' ])
param platformMailTransport string = ''

@description('platform-api MAIL_POLICY. "disabled" fails closed; "internal_allowlist" = Admin > Notifications test recipients only (DEV/UAT, never PROD); "production" = honoured by the app only when APP_ENV=prod.')
@allowed([ '', 'disabled', 'internal_allowlist', 'production' ])
param platformMailPolicy string = ''

@description('platform-api MAIL_SHARED_MAILBOX — the mailbox platform-api sends as (Exchange RBAC-scoped). Required when platformMailTransport == "graph".')
param platformMailSharedMailbox string = ''

// ---- DijiTalentFlow portal OTP mail (talent-api only) ----------------------
// Same contract as atwork-api: empty transport = not set = app default "null"
// (null transport → OTP emails silenced, portal login blocked in that env).
// PROD requires Exchange RBAC provisioning for talent-api's managed identity
// before this is set to "graph". See docs/talent/email-otp-deployment.md.
@description('talent-api MAIL_TRANSPORT. "" = not set (app default "null"); "null" = silenced; "graph" = Microsoft Graph sendMail via talent-api\'s system-assigned managed identity.')
@allowed([ '', 'null', 'graph' ])
param talentMailTransport string = ''

@description('talent-api MAIL_POLICY. "disabled" fails closed; "internal_allowlist" = UAT allowlist only (never PROD); "production" = real recipients.')
@allowed([ '', 'disabled', 'internal_allowlist', 'production' ])
param talentMailPolicy string = ''

@description('talent-api MAIL_SHARED_MAILBOX — mailbox talent-api sends OTP emails as. Required when talentMailTransport == "graph".')
param talentMailSharedMailbox string = ''

@description('Comma-separated email addresses or @domain entries allowed to receive talent-api OTP emails in UAT. Only honoured when talentMailPolicy == "internal_allowlist".')
param talentMailAllowlist string = ''

// ---- per-app runtime RELEASE_DATE (docs/platform/versioning.md) -----------
@description('Per-service runtime RELEASE_DATE, keyed by service name. NEVER hand-edit in a .bicepparam: deploy/deploy.sh and deploy/promote.sh build it with deploy/release-dates.sh, which carries every live value forward and stamps only the apps named in RELEASE_APPS. A service absent from the map gets no RELEASE_DATE.')
param releaseDates object = {}

@description('Custom-domain ingress bindings per service name: { \'shell-web\': [{ name: \'dijione.example.com\', certificateName: \'mc-...\' }] }. The certificate is an existing managed certificate on this environment\'s Container Apps Environment (created when the DNS-validated domain was first bound). Declared here because ACA ingress is desired-state: a deployment that omits a live binding REMOVES it, which would break Entra sign-in redirects and the supplier portal hostname.')
param customDomains object = {}

@description('Override the Key Vault Secrets User role-assignment name that modules/identity.bicep creates — only needed when that (scope, role, principal) grant already exists in this environment under a different assignment id (created out-of-band before this template first ran here). Leave empty (the default) for a normal deployment.')
param existingIdentityKvSecretsUserRoleAssignmentName string = ''

@description('Same override, for the bootstrap identity AcrPull role assignment (modules/acr-pull.bicep). Leave empty (the default) for a normal deployment.')
param existingIdentityAcrPullRoleAssignmentName string = ''

var tags = {
  platform: 'dijione'
  env: environmentName
  managedBy: 'bicep'
}

var kvName = 'kv-dijione-${environmentName}'
var caeName = 'cae-dijione-${environmentName}'
var uamiName = 'id-dijione-${environmentName}'

resource cae 'Microsoft.App/managedEnvironments@2024-03-01' existing = {
  name: caeName
}
resource kv 'Microsoft.KeyVault/vaults@2023-07-01' existing = {
  name: kvName
}
var kvUri = kv.properties.vaultUri

// ---- bootstrap resource-access identity (breaks the ACA first-revision
// deadlock — see modules/identity.bicep). Created, and granted BOTH data-plane
// roles, before any Container App / Job.
module identity 'modules/identity.bicep' = {
  name: 'identity'
  params: {
    name: uamiName
    location: location
    tags: tags
    keyVaultName: kvName
    existingKvSecretsUserRoleAssignmentName: existingIdentityKvSecretsUserRoleAssignmentName
  }
}

// The single AcrPull grant for that identity, in the registry's resource group.
module uamiAcrPull 'modules/acr-pull.bicep' = {
  name: 'acrpull-${uamiName}'
  scope: resourceGroup(imageRegistryResourceGroup)
  params: {
    acrName: imageRegistryName
    granteeName: uamiName
    principalId: identity.outputs.principalId
    existingAcrPullRoleAssignmentName: existingIdentityAcrPullRoleAssignmentName
  }
}

// ---- service catalogue ---------------------------------------------------
// `db` is a LOGICAL domain key (e.g. 'platform'), never a physical,
// environment-baked database name. It is used only to build the
// environment-NEUTRAL Key Vault secret name 'database-url-<key>' below
// (_apiSecretRefs/_dbFor) — the secret's VALUE, written by
// init-secrets.sh, is what actually points at this environment's real
// '<key>_${environmentName}' database. Previously this field held a
// literal '<key>_dev' string regardless of environmentName, which is the
// root cause of UAT/PROD deployments resolving DEV-named databases.
var coreServices = [
  { name: 'platform-api', kind: 'api', db: 'platform', external: false }
  { name: 'admin-api', kind: 'api', db: '', external: false }
  { name: 'talent-api', kind: 'api', db: 'talent', external: false }
  { name: 'recruitment-api', kind: 'api', db: 'recruitment', external: false }
  { name: 'shell-web', kind: 'web', db: '', external: true }
  { name: 'admin-web', kind: 'web', db: '', external: false }
  { name: 'talent-web', kind: 'web', db: '', external: false }
  { name: 'talentflow-portal-web', kind: 'web', db: '', external: true }
]
var peopleServices = [
  { name: 'people-api', kind: 'api', db: 'people', external: false }
]
var birthdayServices = [
  { name: 'birthday-api', kind: 'api', db: 'birthday', external: false }
  { name: 'birthday-web', kind: 'web', db: '', external: false }
  { name: 'birthday-supplier-web', kind: 'web', db: '', external: true }
]
var commercialServices = [
  { name: 'commercial-api', kind: 'api', db: 'commercial', external: false }
]
var onsiteServices = [
  { name: 'onsite-api', kind: 'api', db: 'onsite', external: false }
  { name: 'onsite-web', kind: 'web', db: '', external: false }
]
var atworkServices = [
  { name: 'atwork-api', kind: 'api', db: 'atwork', external: false }
  { name: 'atwork-web', kind: 'web', db: '', external: false }
]
var services = concat(
  coreServices,
  deployPeople ? peopleServices : [],
  deployBirthday ? birthdayServices : [],
  deployCommercial ? commercialServices : [],
  deployOnsite ? onsiteServices : [],
  deployAtwork ? atworkServices : []
)

// ---- image ref helper (digest first, tag only for first bring-up) --------
func imageRef(svc string, registry string, digests object, tag string) string =>
  empty(digests) ? '${registry}/dijione/${svc}:${tag}' : '${registry}/dijione/${svc}@${digests[svc]}'

// Deterministic external FQDNs so API_CORS_ORIGINS is set in one pass.
var envDomain = cae.properties.defaultDomain
var corsOrigins = join([
  'https://shell-web.${envDomain}'
  'https://talentflow-portal-web.${envDomain}'
  deployBirthday ? 'https://birthday-supplier-web.${envDomain}' : ''
], ',')

// INTEGRATIONS_MODE is per-service (see _perServiceEnv): recruitment-api and
// people-api can be flipped to "live" independently; every other API stays
// "mock". EMAIL_SENDING_MODE stays mock platform-wide for Phase 4.
var commonApiEnv = [
  { name: 'APP_ENV', value: environmentName == 'dev' ? 'development' : environmentName }
  { name: 'EMAIL_SENDING_MODE', value: 'mock' }
  { name: 'API_CORS_ORIGINS', value: corsOrigins }
]

// Fail-closed guards evaluated at deployment time: PROD must never run the
// DEV/UAT Email Safety allowlist, and graph transport needs its mailbox.
var _mailPolicyForEnv = environmentName == 'prod' && birthdayMailPolicy == 'internal_allowlist' ? int('PROD must not use birthdayMailPolicy=internal_allowlist') : 0
var _mailMailboxPresent = birthdayMailTransport == 'graph' && empty(birthdayMailSharedMailbox) ? int('birthdayMailTransport=graph requires birthdayMailSharedMailbox') : 0

var _platformMailPolicyForEnv = environmentName == 'prod' && platformMailPolicy == 'internal_allowlist' ? int('PROD must not use platformMailPolicy=internal_allowlist') : 0
var _platformMailPolicyNonProd = environmentName != 'prod' && platformMailPolicy == 'production' ? int('platformMailPolicy=production is for PROD only') : 0
var _platformMailMailboxPresent = platformMailTransport == 'graph' && empty(platformMailSharedMailbox) ? int('platformMailTransport=graph requires platformMailSharedMailbox') : 0

var platformApiMailEnv = (_platformMailPolicyForEnv + _platformMailPolicyNonProd + _platformMailMailboxPresent) != 0 || empty(platformMailTransport) ? [] : concat(
  [ { name: 'MAIL_TRANSPORT', value: platformMailTransport } ],
  empty(platformMailPolicy) ? [] : [ { name: 'MAIL_POLICY', value: platformMailPolicy } ],
  empty(platformMailSharedMailbox) ? [] : [ { name: 'MAIL_SHARED_MAILBOX', value: platformMailSharedMailbox } ]
)

var birthdayApiMailEnv = (_mailPolicyForEnv + _mailMailboxPresent) != 0 || empty(birthdayMailTransport) ? [] : concat(
  [ { name: 'MAIL_TRANSPORT', value: birthdayMailTransport } ],
  empty(birthdayMailPolicy) ? [] : [ { name: 'MAIL_POLICY', value: birthdayMailPolicy } ],
  empty(birthdayMailSharedMailbox) ? [] : [ { name: 'MAIL_SHARED_MAILBOX', value: birthdayMailSharedMailbox } ]
)

// DijiAtWork outbound mail guards — same pattern as birthday-api.
var _atworkMailPolicyForEnv = environmentName == 'prod' && atworkMailPolicy == 'internal_allowlist' ? int('PROD must not use atworkMailPolicy=internal_allowlist') : 0
var _atworkMailMailboxPresent = atworkMailTransport == 'graph' && empty(atworkMailSharedMailbox) ? int('atworkMailTransport=graph requires atworkMailSharedMailbox') : 0

var atworkApiMailEnv = (_atworkMailPolicyForEnv + _atworkMailMailboxPresent) != 0 || empty(atworkMailTransport) ? [] : concat(
  [ { name: 'MAIL_TRANSPORT', value: atworkMailTransport } ],
  empty(atworkMailPolicy) ? [] : [ { name: 'MAIL_POLICY', value: atworkMailPolicy } ],
  empty(atworkMailSharedMailbox) ? [] : [ { name: 'MAIL_SHARED_MAILBOX', value: atworkMailSharedMailbox } ],
  empty(atworkMailAllowlist) ? [] : [ { name: 'MAIL_ALLOWLIST', value: atworkMailAllowlist } ],
  empty(atworkAppUrl) ? [] : [ { name: 'ATWORK_APP_URL', value: atworkAppUrl } ]
)

// talent-api OTP mail guards + env array.
var _talentMailPolicyForEnv = environmentName == 'prod' && talentMailPolicy == 'internal_allowlist' ? int('PROD must not use talentMailPolicy=internal_allowlist') : 0
var _talentMailMailboxPresent = talentMailTransport == 'graph' && empty(talentMailSharedMailbox) ? int('talentMailTransport=graph requires talentMailSharedMailbox') : 0

var talentApiMailEnv = (_talentMailPolicyForEnv + _talentMailMailboxPresent) != 0 || empty(talentMailTransport) ? [] : concat(
  [ { name: 'MAIL_TRANSPORT', value: talentMailTransport } ],
  empty(talentMailPolicy) ? [] : [ { name: 'MAIL_POLICY', value: talentMailPolicy } ],
  empty(talentMailSharedMailbox) ? [] : [ { name: 'MAIL_SHARED_MAILBOX', value: talentMailSharedMailbox } ],
  empty(talentMailAllowlist) ? [] : [ { name: 'MAIL_ALLOWLIST', value: talentMailAllowlist } ]
)

// Web apps don't get commonApiEnv. birthday-web reads APP_ENV (its
// /birthday/api/meta is_production flag hides the non-prod Email Safety nav),
// so it gets APP_ENV explicitly. Other web apps don't read it, so they're unchanged.
var birthdayWebEnv = [
  { name: 'APP_ENV', value: environmentName == 'dev' ? 'development' : environmentName }
]

// Per-service configuration — internal service URLs (ACA internal DNS is
// http://<app-name>) + module modes. Declarative here so a redeploy does not
// wipe them (Bicep env is desired-state, not a merge). `AUTH_MODE=dev` on
// platform-api = the dev-login identity provider (no real Entra in DEV).
func _perServiceEnv(svc string, authMode string, entraTenantId string, entraClientId string, internalEmailDomains string, publicBaseUrl string, recruitmentMode string, peopleMode string, bamboohrSubdomain string, supplierAuthMode string, supplierEntraTenantId string, supplierEntraClientId string, supplierPublicBaseUrl string, birthdayMode string, onsiteMode string, onsiteSqlServer string, onsiteSqlDatabase string, externalPortalBaseUrl string) array =>
  svc == 'shell-web' ? [
    { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
    { name: 'ADMIN_API_URL', value: 'http://admin-api' }
    { name: 'TALENT_API_URL', value: 'http://talent-api' }
    { name: 'BIRTHDAY_API_URL', value: 'http://birthday-api' }
    { name: 'SPARK_API_URL', value: 'http://spark-api' }
    { name: 'ADMIN_WEB_URL', value: 'http://admin-web' }
    { name: 'TALENT_WEB_URL', value: 'http://talent-web' }
    { name: 'BIRTHDAY_WEB_URL', value: 'http://birthday-web' }
    { name: 'ONSITE_API_URL', value: 'http://onsite-api' }
    { name: 'ONSITE_WEB_URL', value: 'http://onsite-web' }
    { name: 'ATWORK_API_URL', value: 'http://atwork-api' }
    { name: 'ATWORK_WEB_URL', value: 'http://atwork-web' }
    { name: 'PUBLIC_BASE_URL', value: publicBaseUrl }
  ]
  : svc == 'platform-api' ? concat(
      [
        { name: 'INTEGRATIONS_MODE', value: 'mock' }
        { name: 'AUTH_MODE', value: authMode }
        { name: 'TALENT_API_URL', value: 'http://talent-api' }
        // View-as User V1 (docs/platform/view-as.md). Enforcement of read-only in every user-token API
        // does not depend on this; it only allows starting a session. Enabled only after talent, birthday,
        // onsite and atwork APIs run the enforcing library (release 2026-11-16).
        { name: 'VIEW_AS_ENABLED', value: 'true' }
        // Entra directory read (search, profile, photo, group memberships) with this app's own
        // system-assigned managed identity: read-only Graph application permissions User.Read.All and
        // GroupMember.Read.All, granted outside bicep (deploy/README.md, "Directory read"). No secret.
        { name: 'DIRECTORY_MODE', value: 'graph' }
        // BambooHR employee records through the People domain (internal ingress, INTERNAL_SERVICE_SECRET).
        { name: 'PEOPLE_API_URL', value: 'http://people-api' }
      ],
      authMode == 'entra' ? [
        { name: 'ENTRA_TENANT_ID', value: entraTenantId }
        { name: 'ENTRA_INTERNAL_EMAIL_DOMAINS', value: internalEmailDomains }
        { name: 'ENTRA_CLIENT_ID', value: entraClientId }
        { name: 'ENTRA_REDIRECT_URI', value: '${publicBaseUrl}/api/auth/callback' }
        { name: 'PUBLIC_BASE_URL', value: publicBaseUrl }
      ] : [
        { name: 'DEV_IDENTITY_MODE', value: 'true' }
      ]
    )
  : svc == 'admin-api' ? [
      { name: 'INTEGRATIONS_MODE', value: 'mock' }
      { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
      { name: 'TALENT_API_URL', value: 'http://talent-api' }
    ]
  : svc == 'talent-api' ? concat([
      { name: 'INTEGRATIONS_MODE', value: 'mock' }
      { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
      { name: 'RECRUITMENT_API_URL', value: 'http://recruitment-api' }
      // Session revocation from platform-api's access-version snapshot (docs/platform/release-candidate-access-management.md).
      { name: 'REVOCATION_ENABLED', value: 'true' }
    ], empty(externalPortalBaseUrl) ? [] : [
      { name: 'EXTERNAL_PORTAL_BASE_URL', value: externalPortalBaseUrl }
    ])
  : svc == 'recruitment-api' ? [
      { name: 'INTEGRATIONS_MODE', value: recruitmentMode }
      { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
      { name: 'OPPORTUNITY_SYNC_LIMIT', value: '200' }
    ]
  : svc == 'people-api' ? concat(
      [
        { name: 'INTEGRATIONS_MODE', value: peopleMode }
        { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
      ],
      peopleMode == 'live' && !empty(bamboohrSubdomain) ? [
        { name: 'BAMBOOHR_SUBDOMAIN', value: bamboohrSubdomain }
      ] : []
    )
  : svc == 'birthday-api' ? concat(
      [
        { name: 'INTEGRATIONS_MODE', value: birthdayMode }
        { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
        { name: 'PEOPLE_API_URL', value: 'http://people-api' }
        // Phase 1.6 §9: people-api scales to zero in DEV; a measured cold
        // start took 23s. Deployment-visible, not a buried code constant.
        { name: 'PEOPLE_API_TIMEOUT_SECONDS', value: '30' }
        { name: 'SUPPLIER_AUTH_MODE', value: supplierAuthMode }
        // Deep links in internal P&C supplier-activity alert emails.
        { name: 'BIRTHDAY_INTERNAL_BASE_URL', value: publicBaseUrl }
        { name: 'REVOCATION_ENABLED', value: 'true' }
      ],
      supplierAuthMode == 'entra' ? [
        { name: 'SUPPLIER_ENTRA_TENANT_ID', value: supplierEntraTenantId }
        { name: 'SUPPLIER_ENTRA_CLIENT_ID', value: supplierEntraClientId }
        { name: 'SUPPLIER_ENTRA_REDIRECT_URI', value: '${supplierPublicBaseUrl}/api/auth/callback' }
        { name: 'SUPPLIER_PUBLIC_BASE_URL', value: supplierPublicBaseUrl }
      ] : []
    )
  : svc == 'admin-web' ? [
      { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
      { name: 'ADMIN_API_URL', value: 'http://admin-api' }
    ]
  : svc == 'talent-web' ? [
      { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
      { name: 'TALENT_API_URL', value: 'http://talent-api' }
    ]
  : svc == 'birthday-web' ? [
      { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
      { name: 'BIRTHDAY_API_URL', value: 'http://birthday-api' }
    ]
  : svc == 'birthday-supplier-web' ? [
      { name: 'BIRTHDAY_API_URL', value: 'http://birthday-api' }
      { name: 'SUPPLIER_PUBLIC_BASE_URL', value: supplierPublicBaseUrl }
    ]
  : svc == 'talentflow-portal-web' ? [
      { name: 'TALENT_API_URL', value: 'http://talent-api' }
    ]
  : svc == 'onsite-api' ? concat(
      [
        { name: 'INTEGRATIONS_MODE', value: onsiteMode }
        { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
        { name: 'PEOPLE_API_URL', value: 'http://people-api' }
        { name: 'PEOPLE_API_TIMEOUT_SECONDS', value: '30' }
        { name: 'REVOCATION_ENABLED', value: 'true' }
      ],
      onsiteMode == 'live' ? [
        { name: 'ONSITE_SQL_SERVER', value: onsiteSqlServer }
        { name: 'ONSITE_SQL_DATABASE', value: onsiteSqlDatabase }
      ] : []
    )
  : svc == 'atwork-api' ? [
      { name: 'INTEGRATIONS_MODE', value: 'mock' }
      { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
      { name: 'PEOPLE_API_URL', value: 'http://people-api' }
      { name: 'PEOPLE_API_TIMEOUT_SECONDS', value: '30' }
      { name: 'REVOCATION_ENABLED', value: 'true' }
    ]
  : svc == 'atwork-web' ? [
      { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
      { name: 'ATWORK_API_URL', value: 'http://atwork-api' }
    ]
  : svc == 'onsite-web' ? [
      { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
      { name: 'ONSITE_API_URL', value: 'http://onsite-api' }
    ]
  : []

// KV secret wiring per API: shared trust anchors + this service's own db url.
func _apiSecretRefs(svc string, db string, uri string, authMode string, env string, recruitmentMode string, peopleMode string, supplierAuthMode string) array => concat(
  [
    // jwt-<env>-secret: the Key Vault secret NAME is environment-specific
    // (each environment gets its own independently-generated signing
    // secret) — but the container env var name it's injected as
    // (PLATFORM_JWT_SECRET) is a fixed application-code constant across every
    // environment, read by every service's Settings.platform_jwt_secret field.
    { name: 'jwt-${env}-secret', keyVaultUrl: '${uri}secrets/jwt-${env}-secret', envName: 'PLATFORM_JWT_SECRET' }
    { name: 'internal-service-secret', keyVaultUrl: '${uri}secrets/internal-service-secret', envName: 'INTERNAL_SERVICE_SECRET' }
  ],
  svc == 'talent-api' ? [
    { name: 'external-session-jwt-secret', keyVaultUrl: '${uri}secrets/external-session-jwt-secret', envName: 'EXTERNAL_SESSION_JWT_SECRET' }
    // C.9: dedicated Key Vault key for Fernet token encryption (separate from JWT signing key).
    { name: 'token-encryption-secret', keyVaultUrl: '${uri}secrets/token-encryption-secret', envName: 'TOKEN_ENCRYPTION_SECRET' }
    // C.3: dedicated HMAC-SHA256 key for OTP hash storage (never the JWT secret).
    { name: 'portal-otp-hmac-secret', keyVaultUrl: '${uri}secrets/portal-otp-hmac-secret', envName: 'PORTAL_OTP_HMAC_SECRET' }
  ] : [],
  (svc == 'platform-api' && authMode == 'entra') ? [
    { name: 'entra-client-secret-${env}', keyVaultUrl: '${uri}secrets/entra-client-secret-${env}', envName: 'ENTRA_CLIENT_SECRET' }
  ] : [],
  (svc == 'recruitment-api' && recruitmentMode == 'live') ? [
    { name: 'lever-api-key-${env}', keyVaultUrl: '${uri}secrets/lever-api-key-${env}', envName: 'LEVER_API_KEY' }
  ] : [],
  (svc == 'people-api' && peopleMode == 'live') ? [
    { name: 'bamboohr-api-key-${env}', keyVaultUrl: '${uri}secrets/bamboohr-api-key-${env}', envName: 'BAMBOOHR_API_KEY' }
  ] : [],
  (svc == 'birthday-api' && supplierAuthMode == 'entra') ? [
    { name: 'birthday-supplier-entra-secret-${env}', keyVaultUrl: '${uri}secrets/birthday-supplier-entra-secret-${env}', envName: 'SUPPLIER_ENTRA_CLIENT_SECRET' }
  ] : [],
  // `db` is already the neutral logical domain key ('platform', 'talent',
  // …) — no environment-suffix replacement needed. The secret NAME stays
  // identical across DEV/UAT/PROD; only its VALUE (written by
  // init-secrets.sh) differs per environment.
  db == '' ? [] : [
    { name: 'database-url-${db}', keyVaultUrl: '${uri}secrets/database-url-${db}', envName: 'DATABASE_URL' }
  ]
)

// ---- the apps --------------------------------------------------------------
@batchSize(4)
module apps 'modules/containerapp.bicep' = [
  for s in services: {
    name: 'app-${s.name}'
    // identity dependency is implied by identity.outputs.id; the AcrPull grant
    // must also be in place before the first revision pulls the image.
    dependsOn: [ uamiAcrPull ]
    params: {
      name: s.name
      image: imageRef(s.name, imageRegistryLoginServer, imageDigests, imageTag)
      managedEnvironmentId: cae.id
      acrLoginServer: imageRegistryLoginServer
      userAssignedIdentityId: identity.outputs.id
      targetPort: s.kind == 'api' ? 8000 : 3000
      isApi: s.kind == 'api'
      external: s.external
      customDomains: customDomains[?s.name] ?? []
      minReplicas: minReplicas[?s.name] ?? 0
      maxReplicas: maxReplicasOverrides[?s.name] ?? maxReplicasDefault
      cpu: containerCpu
      memory: containerMemory
      location: location
      tags: tags
      envVars: concat(s.kind == 'api' ? commonApiEnv : [], s.name == 'birthday-web' ? birthdayWebEnv : [], s.name == 'birthday-api' ? birthdayApiMailEnv : [], s.name == 'platform-api' ? platformApiMailEnv : [], s.name == 'atwork-api' ? atworkApiMailEnv : [], s.name == 'talent-api' ? talentApiMailEnv : [],
        s.name == 'platform-api' ? [ { name: 'DELEGATED_ACCESS_ENABLED', value: delegatedAccessEnabled ? 'true' : 'false' } ] : [], contains(releaseDates, s.name) ? [ { name: 'RELEASE_DATE', value: string(releaseDates[s.name]) } ] : [], _perServiceEnv(s.name, authMode, entraTenantId, entraClientId, entraInternalEmailDomains, publicBaseUrl, recruitmentIntegrationsMode, peopleIntegrationsMode, bamboohrSubdomain, supplierAuthMode, supplierEntraTenantId, supplierEntraClientId, supplierPublicBaseUrl, birthdayIntegrationsMode, onsiteIntegrationsMode, onsiteSqlServer, onsiteSqlDatabase, externalPortalBaseUrl))
      secretRefs: s.kind == 'api' ? _apiSecretRefs(s.name, s.db, kvUri, authMode, environmentName, recruitmentIntegrationsMode, peopleIntegrationsMode, supplierAuthMode) : []
      // ^ lever-api-key-<env> / bamboohr-api-key-<env> attach only when the
      //   matching *IntegrationsMode == 'live'
    }
  }
]

// ---- migration jobs (one per DB-owning service, on its OWN image) --------
var migrateTargets = concat(
  [ 'platform-api', 'talent-api', 'recruitment-api' ],
  deployPeople ? [ 'people-api' ] : [],
  deployBirthday ? [ 'birthday-api' ] : [],
  deployCommercial ? [ 'commercial-api' ] : [],
  deployOnsite ? [ 'onsite-api' ] : [],
  deployAtwork ? [ 'atwork-api' ] : []
)

// Same logical domain keys as the service catalogue's own `db` field above
// — kept as an explicit mapping (not derived from `services`) because
// migrateTargets is service-name-only, but never environment-suffixed;
// _apiSecretRefs's db == '' branch is why platform-api/talent-api/etc.
// can't just reuse `services[].db` directly without an extra lookup.
func _dbFor(svc string) string =>
  svc == 'platform-api' ? 'platform'
    : svc == 'talent-api' ? 'talent'
    : svc == 'recruitment-api' ? 'recruitment'
    : svc == 'people-api' ? 'people'
    : svc == 'birthday-api' ? 'birthday'
    : svc == 'onsite-api' ? 'onsite'
    : svc == 'atwork-api' ? 'atwork'
    : 'commercial'

module migrateJobs 'modules/job.bicep' = [
  for t in migrateTargets: {
    name: 'job-migrate-${t}'
    dependsOn: [ uamiAcrPull ]
    params: {
      name: 'migrate-${t}'
      image: imageRef(t, imageRegistryLoginServer, imageDigests, imageTag)
      managedEnvironmentId: cae.id
      acrLoginServer: imageRegistryLoginServer
      userAssignedIdentityId: identity.outputs.id
      triggerType: 'Manual'
      replicaTimeout: 900
      location: location
      tags: tags
      command: [ '/bin/sh', '-c' ]
      // `alembic` console script — `python -m alembic` is NOT runnable (the
      // package has no __main__). /opt/venv/bin is on PATH in the image.
      args: [ 'alembic upgrade head' ]
      envVars: [ { name: 'APP_ENV', value: environmentName == 'dev' ? 'development' : environmentName } ]
      secretRefs: [
        {
          name: 'database-url-${_dbFor(t)}'
          keyVaultUrl: '${kvUri}secrets/database-url-${_dbFor(t)}'
          envName: 'DATABASE_URL'
        }
      ]
    }
  }
]

// ---- DEV identity bootstrap (Manual) ------------------------------------
// Seeds the 5 staff dev-login personas + their platform/module role
// assignments (platform-api/scripts/seed.py --identity-only). NO business
// data, NO canonical Client set (that is migration-owned). DEV only — UAT/PROD
// create real users via the Admin Center. Run once after migrate-platform-api.
module bootstrapIdentityJob 'modules/job.bicep' = if (seedDevIdentities) {
  name: 'job-bootstrap-identity'
  dependsOn: [ uamiAcrPull ]
  params: {
    name: 'bootstrap-identity'
    image: imageRef('platform-api', imageRegistryLoginServer, imageDigests, imageTag)
    managedEnvironmentId: cae.id
    acrLoginServer: imageRegistryLoginServer
    userAssignedIdentityId: identity.outputs.id
    triggerType: 'Manual'
    replicaTimeout: 600
    location: location
    tags: tags
    command: [ '/bin/sh', '-c' ]
    args: [ 'python scripts/seed.py --identity-only' ]
    envVars: [ { name: 'APP_ENV', value: environmentName == 'dev' ? 'development' : environmentName } ]
    secretRefs: [
      { name: 'database-url-platform', keyVaultUrl: '${kvUri}secrets/database-url-platform', envName: 'DATABASE_URL' }
    ]
  }
}

// ---- TalentFlow client-extension bootstrap (Manual) -------------------
// Runs talent-api/scripts/seed.py: fetches the canonical client directory
// from platform-api and creates ONLY the talent-api clients extension rows
// (platform_client_id + name) in this environment's own talent_${environmentName}
// database. Idempotent, no TalentRequest/Candidate/etc. Enables the governed
// `DTC - <name>` tag to resolve to a Client (PostingClientMapping VERIFIED).
// Run after migrate-talent-api + bootstrap-identity/migrations have
// populated this environment's own platform_${environmentName}.client table.
module bootstrapTalentClientsJob 'modules/job.bicep' = if (seedTalentClientExtensions) {
  name: 'job-bootstrap-talent-clients'
  dependsOn: [ uamiAcrPull ]
  params: {
    name: 'bootstrap-talent-clients'
    image: imageRef('talent-api', imageRegistryLoginServer, imageDigests, imageTag)
    managedEnvironmentId: cae.id
    acrLoginServer: imageRegistryLoginServer
    userAssignedIdentityId: identity.outputs.id
    triggerType: 'Manual'
    replicaTimeout: 600
    location: location
    tags: tags
    command: [ '/bin/sh', '-c' ]
    args: [ 'python scripts/seed.py' ]
    envVars: [
      { name: 'APP_ENV', value: environmentName == 'dev' ? 'development' : environmentName }
      { name: 'PLATFORM_API_URL', value: 'http://platform-api' }
    ]
    secretRefs: [
      { name: 'database-url-talent', keyVaultUrl: '${kvUri}secrets/database-url-talent', envName: 'DATABASE_URL' }
      { name: 'internal-service-secret', keyVaultUrl: '${kvUri}secrets/internal-service-secret', envName: 'INTERNAL_SERVICE_SECRET' }
      { name: 'jwt-${environmentName}-secret', keyVaultUrl: '${kvUri}secrets/jwt-${environmentName}-secret', envName: 'PLATFORM_JWT_SECRET' }
    ]
  }
}

// ---- scheduled source-sync jobs (cron -> authenticated internal POST) ----
var scheduledJobs = concat(
  [
  ],
  deployBirthday ? [
    // ACA Job cron is UTC. These are Asia/Colombo (UTC+5:30) — People
    // refreshes ~00:00 Colombo, detection ~00:30 (right after), the
    // attention digest ~02:00 (Phase 1.5 §B).
    { name: 'people-sync-job', image: 'people-api', cron: '30 18 * * *', url: 'http://people-api/api/people/internal/scheduled-sync', timeout: 1800 }
    { name: 'birthday-scan-job', image: 'birthday-api', cron: '0 19 * * *', url: 'http://birthday-api/api/birthday/internal/run-daily-scan', timeout: 900 }
    // Phase 1 §1.2/§1.3/§1.5: attention/SLA + detection-health digest (daily),
    // and outbound-email backoff retry + inbound supplier-email poll (~10 min).
    { name: 'birthday-attention-job', image: 'birthday-api', cron: '30 20 * * *', url: 'http://birthday-api/api/birthday/internal/run-attention', timeout: 600 }
    { name: 'birthday-comms-job', image: 'birthday-api', cron: '*/10 * * * *', url: 'http://birthday-api/api/birthday/internal/run-comms', timeout: 600 }
  ] : [],
  // Generic People Workforce Directory (docs/platform/workforce-directory.md),
  // 6-hourly per rule 10 — independent of the Birthday people-sync-job above.
  deployPeople ? [
    { name: 'people-workforce-sync-job', image: 'people-api', cron: '15 */6 * * *', url: 'http://people-api/api/people/internal/workforce-directory/scheduled-sync', timeout: 1800 }
  ] : [],
  deployOnsite ? [
    { name: 'onsite-sync-job', image: 'onsite-api', cron: onsiteSyncCron, url: 'http://onsite-api/api/onsite/internal/scheduled-sync', timeout: 120 }
  ] : [],
  deployAtwork ? [
    { name: 'atwork-notifications-job', image: 'atwork-api', cron: '*/15 * * * *', url: 'http://atwork-api/api/atwork/internal/notifications/run', timeout: 300 }
  ] : []
)

module syncJobs 'modules/job.bicep' = [
  for j in scheduledJobs: {
    name: 'job-${j.name}'
    dependsOn: [ uamiAcrPull ]
    params: {
      name: j.name
      image: imageRef(j.image, imageRegistryLoginServer, imageDigests, imageTag)
      managedEnvironmentId: cae.id
      acrLoginServer: imageRegistryLoginServer
      userAssignedIdentityId: identity.outputs.id
      triggerType: 'Schedule'
      cronExpression: j.cron
      replicaTimeout: j.timeout
      location: location
      tags: tags
      command: [ '/bin/sh', '-c' ]
      args: [ 'curl -fsS -X POST -H "X-Internal-Token: $INTERNAL_SERVICE_SECRET" -H "X-Internal-Caller: ${j.name}" ${j.url}' ]
      secretRefs: [
        { name: 'internal-service-secret', keyVaultUrl: '${kvUri}secrets/internal-service-secret', envName: 'INTERNAL_SERVICE_SECRET' }
      ]
    }
  }
]

// ---- Lever source sync + DijiTalentFlow reconcile (run IN the job) -------
// These two used to curl an API that answered 202 and finished in a
// background task; the API then scaled to zero mid-run. They now run the work
// in the job's own container, which stays alive until it completes, with the
// owning service's own env and Key Vault secrets. The reconcile waits for a
// running sync (up to 3 h) before reading it.
var sourceSyncJobs = [
  { name: 'recruitment-sync-job', svc: 'recruitment-api', db: 'recruitment', cron: '0 */6 * * *', module: 'app.jobs.run_sync', timeout: 10800 }
  { name: 'talent-reconcile-job', svc: 'talent-api', db: 'talent', cron: '15 */6 * * *', module: 'app.jobs.run_reconcile', timeout: 16200 }
]

module sourceJobs 'modules/job.bicep' = [
  for j in sourceSyncJobs: {
    name: 'job-${j.name}'
    dependsOn: [ uamiAcrPull ]
    params: {
      name: j.name
      image: imageRef(j.svc, imageRegistryLoginServer, imageDigests, imageTag)
      managedEnvironmentId: cae.id
      acrLoginServer: imageRegistryLoginServer
      userAssignedIdentityId: identity.outputs.id
      triggerType: 'Schedule'
      cronExpression: j.cron
      replicaTimeout: j.timeout
      cpu: '0.5'
      memory: '1Gi'
      location: location
      tags: tags
      command: [ '/bin/sh', '-c' ]
      args: [ 'python -m ${j.module}' ]
      envVars: concat(
        [ { name: 'APP_ENV', value: environmentName == 'dev' ? 'development' : environmentName } ],
        _perServiceEnv(j.svc, authMode, entraTenantId, entraClientId, entraInternalEmailDomains, publicBaseUrl, recruitmentIntegrationsMode, peopleIntegrationsMode, bamboohrSubdomain, supplierAuthMode, supplierEntraTenantId, supplierEntraClientId, supplierPublicBaseUrl, birthdayIntegrationsMode, onsiteIntegrationsMode, onsiteSqlServer, onsiteSqlDatabase, externalPortalBaseUrl)
      )
      secretRefs: _apiSecretRefs(j.svc, j.db, kvUri, authMode, environmentName, recruitmentIntegrationsMode, peopleIntegrationsMode, supplierAuthMode)
    }
  }
]

// ---- outputs ----------------------------------------------------------
output shellWebFqdn string = 'https://shell-web.${envDomain}'
output talentPortalFqdn string = 'https://talentflow-portal-web.${envDomain}'
output supplierPortalFqdn string = deployBirthday ? 'https://birthday-supplier-web.${envDomain}' : ''
