# zer0space-crimson-backend

Crimson Haven backend — API, database and sync worker — plus the zer0space deploy
stack, built into `ghcr.io/zer0space-net/zer0space-crimson-backend`.

> ## Credit — Crimson Haven
>
> **The backend application here is not zer0space's code.** It is developed at
> **[github.com/crimsonhaven-to/crimson-backend](https://github.com/crimsonhaven-to/crimson-backend)**
> — the API, the metadata/accounts/grants engines, all of it. This repo re-hosts
> that source (see [LICENSE](LICENSE)) under the zer0space org so the image builds
> and deploys on the homelab, and adds the gated deploy stack. Everything the site
> actually does is Crimson Haven's work. Docs: <https://crimsonhaven.org/>

> **The backend source now lives in this repo.** `api.py`, `web/`, `core/` and the
> `*_engine/` packages are the upstream application; `docker-compose.yml`,
> `Dockerfile` and `.github/workflows/backend.yml` are the zer0space build + deploy.

## Private source overlay

The backend deliberately ships **no** third-party stream resolvers/scrapers. The
`Dockerfile` can inject them at build time from a private repo
([`zer0space-crimson-secret-backend-sources`](https://github.com/zer0space-net/zer0space-crimson-secret-backend-sources))
via two BuildKit secrets — turned on by adding an Actions secret `SOURCES_PAT` (a
PAT with read access to that repo). Without it the base image is built and nothing
regresses: the client-side `crimson-sources` engine still resolves E1–E3 in the
browser. `core/private_sources.py` auto-discovers the injected modules at runtime.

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

## Playback: the proxy

Browsing needs only this backend + a valid `TMDB_API_KEY` (the **v4 Read Access
Token** — the backend sends `Authorization: Bearer`). To actually *play* gated
sources, set **`PROXY_SECRET`** and **`CRIMSON_PROXY_BASE`** (the deployed
[`zer0space-crimson-proxy`](https://github.com/zer0space-net/zer0space-crimson-proxy)
Worker URL). The backend then signs proxy links so segment bytes go
CDN → proxy → viewer, never through here. Without them, `/sign` returns 503 and
gated streams stay a grey player.

## Related in this org

- [`zer0space-crimson-client`](https://github.com/zer0space-net/zer0space-crimson-client) — the frontend (zer0space ✕ Crimson SPA)
- [`zer0space-crimson-sources`](https://github.com/zer0space-net/zer0space-crimson-sources) — client-side scrape/resolve engine
- [`zer0space-crimson-proxy`](https://github.com/zer0space-net/zer0space-crimson-proxy) — signed HLS relay (Cloudflare Worker)
- `zer0space-crimson-secret-backend-sources` — **private** server-side resolvers, injected via the Dockerfile overlay
