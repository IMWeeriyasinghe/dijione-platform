# DijiOne — Azure deployment

**Provisioning of record: Bicep** (`deploy/bicep/`). `deploy/provision.sh` and
`deploy/build-push.sh` are **superseded** — kept for reference only.

> Nothing here runs during planning. These are the Phase 1+ steps for whoever
> owns the Azure subscription + Entra tenant. Every step is gated on explicit
> human approval — see `docs/platform/pre-cloud-handoff.md`.

Approved decisions: region **`southeastasia`**; **PostgreSQL Flexible Server**
(DijiOne standard, all environments); **private DB networking via VNet
integration** from DEV onward; **build once / promote the exact image digest**
DEV→UAT→PROD; first DEV = full platform incl. DijiBirthday; `commercial-api` /
`spark-api` not deployed; **lean cost baseline** — every service scale-to-zero in
DEV/UAT, only `platform-api` + `shell-web` pinned in PROD.

---

## Layout

```
deploy/
  bicep/
    foundation.bicep              network + Log Analytics + Key Vault (EMPTY) + PostgreSQL + ACA environment
    foundation.{dev,uat,prod}.bicepparam
    main.bicep                    Container Apps + Jobs only; deploy by sha256 digest; references cae/kv as existing
    main.{dev,uat,prod}.bicepparam
    modules/
      network.bicep              VNet + snet-aca(/23, ACA-delegated) + snet-postgres(/27, PG-delegated) + Private DNS zone
      observability.bicep        Log Analytics + retention + daily ingest cap
      acr.bicep                  Container Registry (Basic) — deployed once per registry
      keyvault.bicep             Key Vault (RBAC). NO secret values, not even placeholders.
      postgres.bicep             Flexible Server + databases[] + max_connections + public|private + HA mode
      containerapp-env.bicep     the workload-profiles ACA environment (Consumption profile, VNet-integrated)
      containerapp.bicep         ONE reusable Container App + its Key Vault Secrets User grant
      job.bicep                  ONE reusable Job (Schedule|Manual) + its Key Vault Secrets User grant
      acr-pull.bicep             AcrPull grant, deployed at the REGISTRY's resource group (may differ from the workload RG)
  deploy.sh                      operator runbook: foundation -> build once -> assert secrets -> workloads -> migrate -> smoke
  init-secrets.sh                writes the real Key Vault secret values between foundation and workloads
  promote.sh                     promote the exact digest dev->uat (same registry) / uat->prod (az acr import + verify)
  wake-dev.sh / park-dev.sh      cost park/unpark (start/stop PostgreSQL); also -uat wrappers
  Dockerfile.api / Dockerfile.web  one reusable image per kind, build-arg parameterised -> independent images
  provision.sh / build-push.sh   SUPERSEDED (reference only)
```

## Registries

| Registry | Resource group | Environments |
|---|---|---|
| `crdijionenonprod` | `rg-dijione-shared` | DEV + UAT (shared) |
| `crdijioneprod` | `rg-dijione-prod` | PROD (isolated) |

Create each once: `az deployment group create -g <rg> -f deploy/bicep/modules/acr.bicep -p name=<registry>`.

## Per-app version/build footer metadata

Every web image build passes `GIT_SHA` (and legacy `BUILD_DATE`, no longer
shown) build args so each app's footer can show its own version (from that
app's own `package.json`) and commit SHA — never a single shared
DijiOne-wide version. A third, genuinely optional footer line, `Released
<date>`, is sourced at **runtime** from a per-app `RELEASE_DATE` Container
App environment variable, set ad hoc via `az containerapp update
--set-env-vars RELEASE_DATE=<UTC timestamp>` in the same call that deploys
that app's new image (never as a separate revision, and never one value
written identically to every service). Full convention, including the
rule that major version bumps need explicit approval, and why
`RELEASE_DATE` must be read at request time rather than baked in at build
time: `docs/platform/versioning.md`.

**`RELEASE_DATE` is carried by `main.bicep`.** `main.bicep` takes a
`releaseDates` object keyed by service name. `deploy.sh` and `promote.sh`
build it with `deploy/release-dates.sh <rg>`, which reads every live
`RELEASE_DATE` in the target resource group, carries each one forward
unchanged, and stamps the current UTC time only for the apps named in
`RELEASE_APPS` (comma list — the explicit release targets of that run; empty
= nobody's date changes). Never hand-write `releaseDates` in a
`.bicepparam`. An ad hoc `az containerapp update --image` should still set
`RELEASE_DATE` in the same call.

**`APP_ENV` on `birthday-web` and DijiBirthday outbound mail are declared in
Bicep.** `birthday-web` receives `APP_ENV` (its `/birthday/api/meta`
`is_production` flag hides the non-prod Email Safety nav). `birthday-api`
receives `MAIL_TRANSPORT` / `MAIL_POLICY` / `MAIL_SHARED_MAILBOX` from the
`birthdayMail*` params (DEV: graph + internal_allowlist; UAT: unset =
simulated; PROD: graph + production). `main.bicep` refuses
`internal_allowlist` in PROD and `graph` without a mailbox. **Do not** set
these with `--set-env-vars` any more — change the `.bicepparam`.

**Custom domains are declared in Bicep** (`customDomains` param). Container
Apps ingress is desired-state, so a binding missing from the param file is
removed by a deployment. Add new hostnames there after the DNS + managed
certificate exist.

**`az containerapp update --image` on a service does NOT update that
service's `migrate-<service>` job.** They are two separate Container App resources, each with its own
independent `image` field. A full `main.bicep` deploy updates both from
the same `imageDigests` object, so this never bites there — but an
ad-hoc single-resource image swap (used for a DEV-only feature deploy
outside a full environment rollout, as above) only touches the one
resource named. Confirmed live: after updating DEV's `birthday-api` to
the invitation-workflow image and running `migrate-birthday-api`, the job
reported `Succeeded` while silently running the *old* image underneath —
`alembic upgrade head` had nothing new to apply from that old code's own
migration history, so the new `invite_count`/`last_invited_by` columns
were never created despite a clean "Succeeded" job run. **Whenever an
ad-hoc `az containerapp update --image` targets a service that owns a
`migrate-<service>` job, update that job's image with the identical
digest in the same step — never assume a "Succeeded" migration run means
the intended migration actually applied without confirming the job was
running the digest you think it was.**


## Prerequisites (user)

- `az login` on a subscription with spend approved (see
  `docs/platform/azure-subscriptions.md` — only "Dijital Team IT Production"
  exists today; DEV runs there with guardrails, PROD keeps its own boundary).
- `rg-dijione-<env>` and `rg-dijione-shared` created
  (`az group create -n rg-dijione-dev -l southeastasia --tags platform=dijione env=dev`).
- Providers registered: `Microsoft.App`, `Microsoft.DBforPostgreSQL`
  (`Microsoft.Network` already is).
- **No local Docker needed** — images build server-side with `az acr build`.
- An Entra app registration for DijiOne DEV — single-tenant, **Web**, delegated
  `openid profile email`, one client secret. Redirect URI added after `shell-web`
  exists.

## Deploy (one environment)

```bash
# 1. foundation + build + secrets + workloads + migrate + smoke, in order
./deploy/init-secrets.sh dev          # run once foundation exists (deploy.sh runs foundation first)
./deploy/deploy.sh dev <gitsha>
```

`deploy.sh dev <gitsha>` runs: unpark PostgreSQL → **foundation** deployment →
**build each image once** into `crdijionenonprod` as `:<gitsha>` and record its
`sha256:` digest → **assert** every expected Key Vault secret has a real value
(fails loudly, pointing at `init-secrets.sh`) → **workloads** deployment
(`main.dev.bicepparam` `-p imageDigests=<recorded>`) → per-service env
(`az containerapp update` for the internal `http://<name>` URLs) → **run the
per-service `migrate` jobs** → `GET /health/deep` on each backend → print the
three public FQDNs **and the recorded digests**.

`init-secrets.sh dev` generates the 3 trust anchors (only if absent) and writes
one `database-url-<domain>` per DB-owning service from the resolved PostgreSQL
FQDN + the admin password you enter. A secret value is never echoed, never
written to disk, never passed on a command line.

## Promote (never rebuild)

```bash
./deploy/promote.sh dev uat <gitsha>    # same registry, same digests — deploy main.uat
# ...UAT acceptance + MANUAL approval...
./deploy/promote.sh uat prod <gitsha>   # az acr import each digest -> crdijioneprod, verify, deploy main.prod
```

The digests promoted are read from the upstream `dijione-workloads-<gitsha>`
deployment, so what ships downstream is provably the artifact that passed
upstream. Full lifecycle: `docs/platform/release-pipeline.md`.

## PostgreSQL networking — private (VNet integration), all environments

`foundation.bicep` creates, per environment: `vnet-dijione-<env>` (`/21`, no
peering), `snet-aca` (`/23`, delegated `Microsoft.App/environments`),
`snet-postgres` (`/27`, delegated
`Microsoft.DBforPostgreSQL/flexibleServers`), and a Private DNS zone
`psql-dijione-<env>.private.postgres.database.azure.com` linked to the VNet.
The Flexible Server is created with `publicNetworkAccess = Disabled` — **no
public endpoint**. This is *Private access / VNet integration*, **not** Private
Link / Private Endpoint (there is no `privatelink.*` zone and no
`privateEndpoints` resource). The ACA environment is a **workload-profiles**
environment (Consumption profile only — no fixed fee) placed on `snet-aca`; its
VNet is create-time and cannot be toggled later.

`pgNetworkMode = 'public'` remains in `postgres.bicep` as a documented escape
hatch only; every `.bicepparam` uses `'private'`.

## Key Vault bootstrap

Bicep declares the vault, its RBAC, and the expected secret **names**
(`output expectedSecretNames`). It never creates a secret **value** — not even a
placeholder. Order: **foundation** (vault empty) → **`init-secrets.sh`** (real
values) → **workloads** (`main.bicep`; Container App `keyVaultUrl` references now
resolve; a missing secret fails the deploy, which is correct).

## Migration jobs

Migration-execution ownership stays with the schema owner. `main.bicep` creates
one `migrate-<svc>` Job per DB-owning service, each on **that service's own
image**, running `python -m alembic upgrade head` against its own alembic tree
with only its own `DATABASE_URL`. `deploy.sh` / `promote.sh` start them in order
(`platform-api` first). There is no single image that "knows" every service's
migrations.

## Cost control (Amendment 8)

- Every Container App is `minReplicas=0` in DEV/UAT (`main.{dev,uat}.bicepparam`);
  only `platform-api` + `shell-web` are pinned in PROD. Idle Container Apps cost
  $0.
- `./deploy/park-dev.sh` stops `psql-dijione-dev` (storage-only billing, ~$4–5/mo);
  `./deploy/wake-dev.sh` (with `WARM=1` to pre-warm) resumes it. Same for
  `-uat`. A stopped Flexible Server auto-resumes after 7 days — re-run `park` to
  keep it parked.
- DEV target ≈ $20–27/mo running, ≈ $12–16 mostly-parked. Set a budget + alert
  on `rg-dijione-dev`.

## Entra gate + HTTPS

DEV uses the free `*.<region>.azurecontainerapps.io` hostnames (free managed
TLS, no DNS work). After `shell-web` exists:

```bash
FQDN=$(az containerapp show -g rg-dijione-dev -n shell-web --query properties.configuration.ingress.fqdn -o tsv)
# add https://$FQDN/api/auth/callback as a redirect URI on the app registration, then:
az containerapp auth microsoft update -g rg-dijione-dev -n shell-web \
  --client-id <app-client-id> --client-secret <app-client-secret> --tenant-id <tenant-id> --yes
az containerapp auth update -g rg-dijione-dev -n shell-web \
  --unauthenticated-client-action RedirectToLoginPage --redirect-provider azureactivedirectory
```

The two external portals (`talentflow-portal-web`, `birthday-supplier-web`) get
their **own** FQDNs and are **not** gated by Easy Auth — their own magic-link /
supplier-token flow is the gate.

## Data — MIGRATE / IDENTITY / never-business

`deploy.sh` runs `migrate-<svc>` jobs (schema + catalog/reference only,
including the platform-owned 28-client canonical master set — Option A, final).
It does **not** seed business data. Optionally, for a demoable DEV:

```bash
az containerapp exec -g rg-dijione-dev -n platform-api --command "python scripts/seed.py --identity-only"
```

Full detail: `docs/platform/hosted-dev-data.md`.

## Teardown

```bash
az postgres flexible-server stop -g rg-dijione-dev -n psql-dijione-dev   # storage-only
az group delete -g rg-dijione-dev --yes --no-wait                        # full teardown
```

## DijiBirthday outbound email (Managed Identity, packages/mail-client-py)

Full design, the Exchange RBAC runbook, and the future-app-adoption
checklist: `docs/platform/email-architecture.md`.

**Status (2026-11): built.** birthday-api's `MAIL_TRANSPORT`/`MAIL_POLICY`/
`MAIL_SHARED_MAILBOX` are declared in `main.bicep` (`birthdayMail*` parameters,
set in `main.dev.bicepparam` and `main.prod.bicepparam`; deliberately unset in
UAT = null transport). platform-api's access-notification mail has the same
shape (`platformMail*`, unset everywhere until approved —
`docs/platform/email-notifications.md`). Those two services have no
`MAIL_ALLOWLIST` (replaced by DB-backed test recipients). atwork-api still uses
it (`atworkMailAllowlist`): in DEV, list named testers only, never a whole
domain. Empty blocks every recipient.

**Drift guard.** Container Apps `env` arrays are replaced, not merged, by a
deployment, so a param file that disagrees with live would silently switch
email on or off. `deploy/mail-config-guard.sh` runs in `deploy.sh` and
`promote.sh` before the workload deployment: it reads (only) the live
`MAIL_*` env of birthday-api, platform-api and atwork-api (including
atwork-api's `MAIL_ALLOWLIST`), compares it with what the param file will
produce, and stops on any difference. Fix the param file in a
reviewed change, or set `ALLOW_MAIL_CONFIG_CHANGE=1` only when changing live
email is the approved intent of that deployment. Never set mail env vars
ad hoc with `az containerapp update --set-env-vars` again.

## Directory read for platform-api (Microsoft Graph, managed identity, read only)

platform-api reads the Entra directory (employee search, profile, photo, group memberships) with
its **own system-assigned managed identity**; there is no secret. It needs two read-only Graph
**application** permissions, granted once per environment by an operator with Privileged Role
Administrator (or Cloud Application Administrator). They are not in bicep: app-role assignments to
a managed identity are tenant objects.

| Permission | Why |
|---|---|
| `User.Read.All` | search, profile (`/users`), photos (`/users/{id}/photos/96x96/$value`) |
| `GroupMember.Read.All` | the user's group memberships and basic group properties (`memberOf`, `transitiveMemberOf`) |

No `ProfilePhoto.Read.All` (covered by `User.Read.All`) and no write permission of any kind.

```bash
MI=$(az containerapp show -g rg-dijione-<env> -n platform-api --query identity.principalId -o tsv)
GRAPH=$(az ad sp show --id 00000003-0000-0000-c000-000000000000 --query id -o tsv)
ROLE=$(az ad sp show --id 00000003-0000-0000-c000-000000000000 \
  --query "appRoles[?value=='User.Read.All'].id | [0]" -o tsv)          # then GroupMember.Read.All
az rest --method POST --url "https://graph.microsoft.com/v1.0/servicePrincipals/$MI/appRoleAssignments" \
  --body "{\"principalId\":\"$MI\",\"resourceId\":\"$GRAPH\",\"appRoleId\":\"$ROLE\"}"
# verify
az rest --method GET --url "https://graph.microsoft.com/v1.0/servicePrincipals/$MI/appRoleAssignments"
# revoke: az rest --method DELETE --url ".../servicePrincipals/$MI/appRoleAssignments/<assignment id>"
```

Settings: `DIRECTORY_MODE=graph` and `PEOPLE_API_URL=http://people-api` on platform-api (declared
in `main.bicep`). With `DIRECTORY_MODE=mock` (the default) the directory features answer from an
empty in-memory directory; with the permission missing they answer 503 and nothing else breaks.

## Wave 4b — in-app Entra SSO (after the first DEV works)

Set on `platform-api`: `AUTH_MODE=entra`, `ENTRA_TENANT_ID`, `ENTRA_CLIENT_ID`,
`ENTRA_CLIENT_SECRET` (Key Vault),
`ENTRA_REDIRECT_URI=https://<fqdn>/api/auth/callback`,
`PUBLIC_BASE_URL=https://<fqdn>`. Optionally drop the Easy Auth gate.
`docs/platform/authentication.md` has the full flow.
