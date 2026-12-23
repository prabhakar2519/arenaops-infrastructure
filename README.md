# ArenaOps infrastructure

This repository manages PostgreSQL, Keycloak, Caddy, isolated Docker networks and initial realm provisioning. **No deployment was performed for this refactor. Deploy SIT first.**

| Environment | Location / domain | Realm | Compose project / network | GitHub Environment |
| --- | --- | --- | --- | --- |
| DEV | Developer machine / localhost | `arena-dev` | `arenaops-dev` | None |
| SIT | `/opt/arenaops/sit` / `sit.arenaops.in` | `arena-sit` | `arenaops-sit` | `sit-infrastructure` |
| PROD | `/opt/arenaops/prod` / `arenaops.in` | `arena` | `arenaops-prod` | `production-infrastructure` |

## Repository layout

```text
.github/workflows/infrastructure.yaml
.env.example
.gitignore
README.md
docker/
  Caddyfile
  docker-compose.edge.yaml
  docker-compose.infra.yaml
  docker-compose.dev.yaml
keycloak/
  realm/
    arena-realm.dev.template.json
    arena-realm.sit.template.json
    arena-realm.prod.template.json
  themes/arena-login/login/                 # Existing theme preserved
scripts/
  common.sh
  config.py
  write-runtime-env.py
  prepare-vps.sh
  ensure-networks.sh
  remote-apply.sh
  deploy-from-actions.sh
  apply-infrastructure.sh
  apply-edge.sh
  bootstrap-keycloak.sh
  bootstrap-keycloak.py
  dev.sh
  validate.sh
  validate-caddy.sh
  normalize-theme-permissions.sh
  validate-theme.sh
tests/test_infrastructure.py
```

The ignored `implementation_plan/implementation_plan.md` records local implementation and validation details; do not commit it.

## DEV

Requires Docker Engine, Compose supporting `up --wait`, Python 3 and jq. Choose local-only database and admin credentials and a BFF secret; no credentials are supplied in Git.

```bash
cp .env.example .env
chmod 600 .env
# Fill every blank in .env using an editor.
./scripts/dev.sh start
./scripts/dev.sh logs
./scripts/dev.sh stop
```

DEV exposes PostgreSQL at `127.0.0.1:5432` and Keycloak at `http://localhost:9091/auth`; Caddy is not started. Run UI locally at ports 4200/4201 and the BFF with realm `arena-dev` and the locally chosen secret. Local realms accept localhost and 127.0.0.1 callback URLs, never LAN wildcard redirects.

**Destructive DEV reset: deletes the DEV PostgreSQL and other project volumes.** It refuses non-DEV configuration.

```bash
./scripts/dev.sh reset DELETE_DEV_DATA
```

## Configuration and secrets

Only these input names are supported (legacy `KEYCLOAK_*` names have been removed):

| Input | Source / meaning |
| --- | --- |
| `ARENA_ENV` | `dev`, `sit` or `prod`; workflow maps `production` to `prod` |
| `ARENA_DB_NAME`, `ARENA_DB_USERNAME`, `ARENA_DB_PASSWORD` | Required database credentials |
| `KC_ADMIN_USERNAME`, `KC_ADMIN_PASSWORD` | Required Keycloak bootstrap admin credentials |
| `KC_BFF_CLIENT_SECRET` | Required confidential BFF client secret |
| `INITIAL_ADMIN_USERNAME`, `INITIAL_ADMIN_EMAIL` | Required human application administrator; GitHub Environment variables |
| `INITIAL_ADMIN_PASSWORD` | Required temporary first-login password; GitHub Environment secret |
| `CADDY_BIND_IP` | Required SIT/PROD VPS IPv4 address; GitHub Environment variable |
| `ARENAOPS_INFRA_ENV_FILE` | Temporary runtime env path consumed by deployment scripts |

`config.py` derives `ARENAOPS_DOMAIN`, `KC_REALM`, `KC_BASE_URL`, `KC_PUBLIC_URL`, localhost ports, target directory, project name and network from one mapping. These cannot be overridden through the env file. Files must be mode 0600. Simple unquoted values, single-quoted values and JSON double-quoted values are supported; values must be single-line. The workflow writer escapes dollars for dotenv. It parses files as data, never sources them as shell code. Compose consumes the parsed exported variables with `--env-file /dev/null` to prevent reading an unrelated `.env` or interpolating secret characters twice.

Create **both** GitHub Environments with independent values for these secrets:

```text
VPS_HOST
VPS_USERNAME
VPS_SSH_KEY
VPS_SSH_HOST_KEY
ARENA_DB_NAME
ARENA_DB_USERNAME
ARENA_DB_PASSWORD
KC_ADMIN_USERNAME
KC_ADMIN_PASSWORD
KC_BFF_CLIENT_SECRET
INITIAL_ADMIN_PASSWORD
```

`VPS_SSH_HOST_KEY` is a complete trusted `known_hosts` line matching `VPS_HOST`, verified using your VPS provider console or another trusted channel. SSH host checking is mandatory. Set `CADDY_BIND_IP` as an Environment variable, not a secret. Use distinct DB names, users, passwords and admin/BFF secrets for SIT and PROD. GitHub cannot check equality across protected environments, so administrators must ensure independence.

Configure required reviewers and deployment branch restrictions for `production-infrastructure`; configure SIT protection as appropriate. Workflow code selects environments but cannot create GitHub approval rules. Grant the deployment account Docker access (equivalent to root) and the necessary reviewed noninteractive sudo permission for directory/network preparation.

Deployment writes SSH key, known-hosts and runtime env files under runner `/dev/shm` with `umask 077`. Only repository configuration is copied to the VPS. Runtime secrets stream over verified SSH stdin into a remote `/dev/shm` mode-0600 file. EXIT/INT/TERM cleanup removes runtime directories on normal success and failure. No permanent `infra.env` or `app.env` is required. Docker retains container environment values in its privileged metadata, and Keycloak stores its confidential client secret in PostgreSQL; protect Docker access, database volumes and backups. Removing the transport file does not erase required running state. SIGKILL/host crashes cannot run shell traps; tmpfs disappears on reboot.

## SIT deployment: exact first deployment steps

1. Review and merge this change. Install Docker Engine, Compose supporting `up --wait`, Python 3, curl, jq, tar and flock on the shared VPS. Ensure the deployment account can access Docker and prepare `/opt/arenaops` through reviewed noninteractive sudo.
2. Point `sit.arenaops.in` DNS at the SIT VPS bind IP. Permit inbound TCP 80/443 and restrict SSH to operators. PostgreSQL and Keycloak host ports must remain private. Publish no IPv6 DNS record unless IPv6 exposure is configured separately.
3. Configure `sit-infrastructure` with the eleven secret names above and variables `CADDY_BIND_IP`, `INITIAL_ADMIN_USERNAME` and `INITIAL_ADMIN_EMAIL`. Ensure credentials differ from PROD.
4. In GitHub Actions → **ArenaOps Infrastructure** → **Run workflow**, select the reviewed branch, environment **sit**, operation **validate**, and run. This validates all three configurations without SSH or deployment.
5. Review backups/migration needs and the validation result. Run the workflow again with environment **sit**, operation **apply**, confirmation **APPLY**. Complete any Environment approval.
6. The workflow transfers repository files, prepares `/opt/arenaops/sit`, `/opt/arenaops/edge` and `arenaops-sit`, ensures both edge networks before Compose, starts and waits for PostgreSQL/Keycloak, bootstraps `arena-sit`, applies the shared Caddy project and marks `/opt/arenaops/sit/state/sit-infrastructure-applied` after health checks pass.
7. Inspect the public realm discovery URL `https://sit.arenaops.in/auth/realms/arena-sit/.well-known/openid-configuration`. Requests under `/auth/admin` and `/auth/realms/master` must return 404. The application routes return 502 until the SIT application stack is attached.

Network preparation is automatic within the workflow; no manual bootstrap or Docker network command is required.

The application repository uses projects `arenaops-sit-app` and `arenaops-prod-app`, environment-specific paths and credentials, and the corresponding single external network. Its explicit aliases are `<env>-arena-ui`, `<env>-arena-login`, and `<env>-arena-core`; internal Keycloak/database calls use `<env>-keycloak` and `<env>-postgres`. Publish no application ports. Keycloak and application database/schema provisioning remains an operator prerequisite.

## PROD preparation (do not deploy yet)

Prepare its own VPS/bind IP and DNS `arenaops.in`, configure `production-infrastructure` independently, and require Environment approval. Later follow the SIT procedure with workflow environment **production**, first **validate**, then a separately approved **apply / APPLY**. This maps to `/opt/arenaops/prod`, `arenaops-prod`, realm `arena`, localhost Keycloak port 29091, and `/opt/arenaops/prod/state/prod-infrastructure-applied`. Normal application pushes/releases cannot trigger infrastructure deployment.

## Networks, persistence and Caddy

`prepare-vps.sh sit|prod` creates the selected environment directories plus `/opt/arenaops/edge/docker` and the selected external network. `ensure-networks.sh sit|prod` inspects and creates only that environment network; the infrastructure apply ensures both networks before its Caddy preflight, and `apply-edge.sh` independently ensures both before its first Compose command. It stores no credentials. DEV remains separate on `arenaops-dev`. Only Caddy joins both SIT and PROD networks; environment services each join exactly one.

```text
Internet -> arenaops-edge-caddy :80/:443 (project arenaops-edge)
  sit.arenaops.in -> arenaops-sit -> sit-arena-ui / sit-arena-login / sit-keycloak
  arenaops.in     -> arenaops-prod -> prod-arena-ui / prod-arena-login / prod-keycloak
  private DBs: sit-postgres on arenaops-sit; prod-postgres on arenaops-prod
```

| Host | UI (remaining paths) | `/api` and `/api/*` | Allowed realm under `/auth/realms/` |
| --- | --- | --- | --- |
| `sit.arenaops.in` | `sit-arena-ui:80` | `sit-arena-login:7700` | `arena-sit` -> `sit-keycloak:8080` |
| `arenaops.in` | `prod-arena-ui:80` | `prod-arena-login:7700` | `arena` -> `prod-keycloak:8080` |

`/auth/resources/*` goes to the hostname's Keycloak. All remaining `/auth` paths return 404, including admin, master and the opposite environment's realm. Root `/health`, `/metrics`, `/admin`, `/management` and descendants also return 404. Keycloak paths are preserved. The API handler strips only the `/api` prefix: `/api/test?probe=1` reaches the BFF as `/test?probe=1`; `/api` and `/api/` reach `/`. HTTPS certificates and HTTP redirects for both hosts are automatic; HSTS, content-type/referrer headers and Caddy's standard forwarded headers remain enabled.

`docker/docker-compose.edge.yaml` owns the only Caddy listener, container `arenaops-edge-caddy`, and persistent volumes `arenaops-edge-caddy-data` / `arenaops-edge-caddy-config`. Set the **same** `CADDY_BIND_IP` in both GitHub infrastructure environments to the VPS bind address (or `0.0.0.0`). Application and infrastructure projects are `arenaops-<env>-app` and `arenaops-<env>`; DB volumes remain `arenaops-<env>_postgres_data`. Environment containers and explicit DNS aliases use `sit-` or `prod-` prefixes. Compose logical service keys retain automatic local aliases, but **no proxy or application upstream uses those ambiguous aliases**. Both explicit host routes and unique aliases prevent cross-environment selection; this is routing isolation, not isolation from a compromised shared edge.

PostgreSQL has no remote published ports. Keycloak publishes only loopback administration ports `127.0.0.1:19091` / `127.0.0.1:29091`; port 9000 and Caddy admin port 2019 stay unpublished. The UI refuses direct API/auth requests; the shared edge owns their routing. DB credentials and client secrets continue to come from GitHub environment secrets through temporary runtime files, never the shared Caddy configuration.

Either infrastructure apply validates its environment and updates the same canonical edge files under `/opt/arenaops/edge/docker`. The workflow serializes both environments with one concurrency group; `apply-edge.sh` also uses a VPS-wide `flock`, waits for Caddy health, then reloads the file explicitly. Both network names exist before the second environment is deployed; its host returns 502 until its services exist. Environment rollback does not roll back the shared edge: review shared configuration changes for both hosts.

### First shared-edge migration (operator action; not performed)

Back up both database volumes and existing Caddy certificate/config volumes. Stop and retire the old per-environment Caddy containers so they release 80/443; do not stop or remove PostgreSQL/Keycloak volumes. Review migration of old Caddy data into the new shared volume or allow fresh automatic issuance (consider certificate rate limits). Apply this infrastructure revision and the matching application revision for both environments to establish the new aliases. No script automatically removes old proxy containers or migrates persistent data.

Point both DNS names at this VPS, permit inbound TCP 80/443, configure the shared bind address identically, and retain protected GitHub environments. Existing container renames may require recreation; plan a maintenance window. Validate real HTTPS, discovery, login/callbacks and application health after deployment. Caddy health validates its admin API, not DNS, certificate issuance or upstream readiness. PostgreSQL password changes require separate rotation for existing volumes; never use remote `down --volumes`.

## Keycloak bootstrap and administration

All templates preserve ADMIN/OWNER/COACH/STAFF roles, public `arena-ui`, confidential service-account `arena-bff`, login theme and existing authentication defaults. UI uses PKCE S256. DEV uses local callbacks and `sslRequired=none`; SIT/PROD accept only their HTTPS origin and use `sslRequired=external`. No client secret or masked placeholder is stored in JSON. No exported scopes or token lifetimes existed in the repository, so Keycloak defaults remain; review these before PROD. Registration and password reset remain enabled; SMTP is still unconfigured.

`bootstrap-keycloak.sh TEMPLATE` requires `KC_REALM`, `KC_BASE_URL`, `KC_ADMIN_USERNAME`, `KC_ADMIN_PASSWORD`, `KC_BFF_CLIENT_SECRET`. It waits for internal readiness, authenticates to master, renders a mode-0600 temporary JSON, creates the target realm only if missing, and grants missing `manage-users`, `view-users`, `view-realm` roles. It removes temporary files on errors and never logs tokens/credentials or places them in command arguments. Reruns **do not update existing realm settings or rotate its BFF secret**; use an explicit reviewed migration/rotation. Bootstrap credentials likewise do not reset an existing admin password.

Public access is restricted by a realm allowlist in Caddy, independently of `KC_HOSTNAME`. Administrators can use `kcadm.sh` inside the selected Keycloak container on its private network, or the internal REST API through SSH:

```bash
# Run on the operator's machine; replace VPS_HOST/VPS_USERNAME locally.
ssh -N -L 19091:127.0.0.1:19091 VPS_USERNAME@VPS_HOST
# In a second terminal, internal API readiness (SIT):
curl -f http://127.0.0.1:19091/auth/realms/master/.well-known/openid-configuration
```

PROD uses port 29091. Supply admin credentials interactively or from a protected tool credential store when using administration tools, never command-line literals. These tunnels support REST/CLI administration. Although the admin hostname is loopback, **browser Admin Console login can redirect to the public master frontend hostname, which Caddy deliberately blocks**. Use CLI/API administration; browser use requires a separately reviewed private TLS/hostname access arrangement. Do not open master publicly to work around it. Replace temporary bootstrap admin accounts with permanent, least-privilege administrative accounts through Keycloak's documented procedure before PROD.

## Validation and rollback

```bash
./scripts/validate.sh
./scripts/validate-caddy.sh
# Equivalent syntax/JSON checks:
for script in scripts/*.sh; do bash -n "$script"; done
jq empty keycloak/realm/*.json
```

The test suite executes `docker compose ... config --format json` with dummy values for DEV, SIT and PROD and checks isolation, private ports, required variables, realms, routing configuration, workflow gating, secret serialization and bootstrap idempotency against a mock HTTP server. CI also runs Caddy validation and live route-protection containers with no network or exposed ports for SIT/PROD.

Rollback code/config to a reviewed prior version and reapply **the same environment** with temporary secrets. Take environment-specific PostgreSQL backups first; a code rollback does not undo realm/database mutations. Do not attach the old shared volume to either new environment without a reviewed migration and backup. Existing `/opt/arenaops/infra`, shared `arenaops` network, old state markers and persistent env files are not automatically migrated or removed; review and retire them separately after securing backups. Existing services may occupy ports 80/443 and must be handled before a new apply.

Implementation references: [Keycloak container health checks](https://www.keycloak.org/observability/health), [Keycloak management interface](https://www.keycloak.org/server/management-interface), [Caddy matchers](https://caddyserver.com/docs/caddyfile/matchers), and [Caddy reverse proxy forwarding](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy).

## Fresh VPS network bootstrap

No manual Docker network commands are required. The infrastructure workflow calls `deploy-from-actions.sh`, which transfers configuration and runs `prepare-vps.sh sit|prod` before the remote apply. That preparation calls `ensure-networks.sh` for the selected environment. `apply-infrastructure.sh` repeats the selected prerequisite check and ensures both networks before any shared-edge Compose preflight, starts PostgreSQL/Keycloak, then calls `apply-edge.sh` to start/reload Caddy. The edge entrypoint independently ensures both networks before Compose.

Each check runs `docker network inspect arenaops-sit` or `docker network inspect arenaops-prod`. Only a missing network triggers `docker network create --driver bridge <name>`; inspection is repeated to verify success. An existing network is preserved. Concurrent creation is accepted only when a follow-up inspection succeeds; genuine Docker errors abort deployment. No bootstrap code deletes networks or changes their existing configuration.

A VPS with Docker/Compose, required host tools, SSH access and GitHub environment credentials can follow this pipeline with zero pre-existing ArenaOps networks. The scripts create the directories and network prerequisites automatically. Validation uses a fake Docker command to exercise missing, existing, failed and concurrently created networks without touching a VPS. Compose tests still verify that only Caddy attaches to both environments, PostgreSQL has no public ports, and Keycloak administration ports bind to loopback. DNS/TLS and real login remain post-deployment checks.

## Static Keycloak theme permissions

The Keycloak image runs as a non-root runtime user, UID 1000. Files copied by the deployment account (UID 1001 in SIT) under `umask 077` may otherwise be unreadable inside the container. After the workflow copies the repository into `/opt/arenaops/<env>`, `apply-infrastructure.sh` calls `normalize-theme-permissions.sh` on that target's `keycloak/themes` directory before any Keycloak start/recreation.

Only this version-controlled static theme tree, allowlisted in `keycloak/theme-assets.txt`, is normalized: directories become 755, files 644. Static HTML/templates/CSS are intentionally world-readable and must contain no secrets. No permission changes apply to realm configuration, runtime files or other deployment paths. The secure `umask 077` stays enabled; no ownership changes or chmod 777 are used. Unlisted files, symlinks/special files and missing required assets fail deployment before startup.

The helper verifies the directory/file modes and readability of `arena-login/login/theme.properties` and `arena-login/login/login.ftl`. After health-checked startup, Compose executes `test -r` for both assets inside Keycloak as its default runtime user; failure stops deployment before realm bootstrap or the infrastructure success marker. Realm creation, clients, BFF secrets and roles still use the existing master-admin bootstrap implementation.

Reapplying is safe: chmod repeats the same modes, PostgreSQL is preserved, and only Keycloak is deliberately recreated so an existing cached fallback theme is cleared. This means an infrastructure apply briefly interrupts Keycloak; application-only deployments do not recreate it. The same implementation covers DEV, SIT and PROD. No live deployment was performed for this change.

## Initial human application administrator

Master-realm bootstrap credentials manage Keycloak infrastructure only. The environment's initial human administrator is a separate user in `arena-dev`, `arena-sit`, or `arena`; that user receives the ADMIN realm role. No application permissions come from usernames.

Configure **Variables** `INITIAL_ADMIN_USERNAME` and `INITIAL_ADMIN_EMAIL` and **Secret** `INITIAL_ADMIN_PASSWORD` on `sit-infrastructure` / `production-infrastructure`. Supply blank local sample fields privately for DEV. Use distinct master/application usernames and non-default passwords; do not put actual credentials in JSON, static themes or documentation. These settings are required even on redeploy and travel only in the protected temporary infrastructure runtime file, not container Compose environments or browser configuration.

After master-admin authentication and realm/client/service-account setup, bootstrap ensures ADMIN, OWNER, COACH and STAFF realm roles and the built-in roles default scope on arena-ui/arena-bff. It creates one initial human user if missing, with enabled=true, emailVerified=false, a temporary password and UPDATE_PASSWORD. Newly created PROD admins also require CONFIGURE_TOTP. Credentials/actions are supplied atomically in the user-creation request; subsequent deployments only ensure ADMIN role assignment and never update passwords, email, enabled state or required actions of existing users. Changing INITIAL_ADMIN_PASSWORD after the user exists does not rotate that user's password.

Normal lifecycle operations create customers, owners, coaches, staff and additional administrators; this bootstrap creates none of those users. A fresh disposable SIT database rebuild can reproduce the realm, clients, roles and initial admin. Do not delete a persistent volume to reset an admin password; use private Keycloak password administration instead. First login requires a new password, plus TOTP setup in PROD. No username/password is exported in realm templates; no production deployment was performed for this change.

Private CLI/API administration remains available through SSH/loopback. The previously identified browser master-realm hostname/iframe conflict is separate and remains unresolved by this initial-user bootstrap; public admin/master routes stay blocked.

## Development academy Keycloak startup

Run `python3 scripts/start-dev-keycloak.py` with local `dev-postgres` already running. It builds the provider from the sibling `arenops` checkout and recreates only development Keycloak, preserving the existing local Compose project/network. Set `ARENAOPS_APPLICATION_ROOT` to an absolute path if the app checkout is elsewhere.

The dev Compose override mounts the provider JAR and the provider automatically registers/enables `ARENA_STAFF_SETUP` in `arena-dev` on startup and realm creation, with Default action OFF. It also applies the ArenaOps email theme and the existing `BREVO_SMTP_*` / `ARENAOPS_MAIL_FROM` values from the ignored infrastructure `.env`. Registration requires no manual Admin Console step. Always include `docker-compose.dev.yaml` when recreating dev Keycloak. SIT/production do not receive this provider automatically.
