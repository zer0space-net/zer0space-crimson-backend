# zer0space-crimson-backend

Crimson Haven backend — API, database and sync worker.

> **Credit where it is due.** Crimson Haven is developed at
> **[crimsonhaven-to](https://github.com/crimsonhaven-to)** — the backend
> application source and the container images originate there, not here. This repo
> holds the zer0space deploy stack for running it on the homelab Swarm.

> **Project paused.** The deploy stack is kept here so it can be picked back up
> without reconstructing it. Application source is not in this repo yet.

## Stack

[`docker-compose.yml`](docker-compose.yml) defines three services:

| Service | Replicas | Role |
|---|---|---|
| `postgres` | 1 | PostgreSQL 17, own database |
| `api` | 2 | Serves requests. `RUN_DB_SYNC=false` |
| `api-sync` | 1 | Runs the periodic database sync. Not on the public network |

Splitting the sync into its own single replica means scaling the API does not
multiply the background work.

All three are pinned to `zs-worker-01` — see caveat 1 below.

## Deployment

Deployed as a Portainer stack from this repository (compose path
`docker-compose.yml`), then updated with "Pull and redeploy".

The `cloudflared_proxy` overlay network must exist before the first deploy — it is
external to every stack and created once by hand:

```bash
docker network create --driver overlay --attachable cloudflared_proxy
```

### Environment variables

Secrets are never committed — the compose file contains only `${VARIABLE}`
placeholders that Portainer fills in.

| Variable | Purpose | Required |
|---|---|---|
| `POSTGRES_PASSWORD` | Password for the Crimson database | Yes |
| `TMDB_API_KEY` | TMDB API key | Yes |
| `PROXY_SECRET` | Shared secret for the stream proxy | Yes |
| `POSTGRES_USER` | Defaults to `crimson` | No |
| `PROXY_URLS` | Comma-separated proxy endpoints | No |
| `REQUIRE_LOGIN` | Defaults to `true` — leave on | No |
| `SIGNUP_INVITE_CODE` | Invite code for registration | No |
| `JELLYFIN_URL` / `JELLYFIN_API_KEY` | Optional Jellyfin integration | No |

## Three things to resolve before redeploying

Documented in full at the top of the compose file. Not silently "fixed", because
changing them blind would break an existing deployment.

1. **The postgres volume is a node-local bind mount**
   (`/opt/zer0space/crimson/pgdata`), which is why all three services are pinned to
   one node. It predates the stateless rebuild. The fix is *not* moving it to
   `/mnt/storage` — a database data directory must never sit on NFS — but moving it
   to `zs-state-01` alongside the other PostgreSQL instance and reaching it over the
   network.

2. **Cloudflare ToS §2.8.** This is a streaming platform and `api` sits on
   `cloudflared_proxy`. Continuous video streaming through the CDN is prohibited.
   The API and web UI over the tunnel are fine; media delivery must go over
   Tailscale. Verify what this backend proxies before giving it a public hostname.

3. **Images still publish under the old personal namespace**
   (`ghcr.io/sige0/crimson-backend`), built by the external `crimsonhaven-to` CI.
   Once the source lands here and a workflow builds it, the image becomes
   `ghcr.io/zer0space-net/zer0space-crimson-backend` — change both references
   together.

## Intended layout

This repo is meant to end up like [`zer0space-dashboard`](https://github.com/zer0space-net/zer0space-dashboard):
source, `Dockerfile`, compose and CI in one place. Right now it holds only the
deploy stack.

There is **no CI workflow yet, deliberately** — there is no source here to build, so
a workflow would fail on every push. Add it in the same commit as the source.

## Credits

**Crimson Haven** is developed at
**[github.com/crimsonhaven-to](https://github.com/crimsonhaven-to)**. All application
source and the container images referenced by this stack come from there. Everything
in this repository is deployment configuration for running it on the zer0space
homelab — none of the application itself.

The upstream project is split across several components:

| Upstream | Role |
|---|---|
| `crimson-backend` | API, database, sync worker — deployed by this stack |
| `crimson-client` | Web frontend; resolves stream URLs client-side |
| `crimson-sources` | Scraping and resolving logic used by the client |
| `crimson-proxy` | Signed HLS-aware CORS relay, keeps segment bandwidth off the backend |
| `crimson-extension` | Optional companion extension that bypasses the proxy entirely |

The `PROXY_SECRET` and `PROXY_URLS` variables above are the backend's half of the
signing arrangement with `crimson-proxy`: the backend mints short signed links and
the segment bytes never pass through it.

## Related in this org

- [`zer0space-crimson-client`](https://github.com/zer0space-net/zer0space-crimson-client) — frontend deploy stack
- [`zer0space-crimson-sources`](https://github.com/zer0space-net/zer0space-crimson-sources) — sources component
