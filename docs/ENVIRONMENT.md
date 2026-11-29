# Capri — Sandbox Environment Profile

Authoritative, **verified-by-inspection** record of the execution environment
this agent runs in. This document supersedes any prior note that assumed a
different interpreter version. It exists so environment facts are not
propagated from stale memory.

> **Correction (2026-11-29):** earlier working notes recorded the runtime as
> "Python 3.15.x". That was wrong for the **sandbox**. The repo's *target*
> policy is Python 3.15 (see `docs/PYTHON_SUPPORT_POLICY.md` and CI), but the
> **actual sandbox interpreter is Python 3.11.2**. Target policy and live
> runtime are distinct; do not conflate them.

## Platform

- **Sandbox provider**: e2b (cloud microVM sandbox)
- **Hostname**: `e2b.local`
- **e2b marker** `/.e2b`: `ENV_ID`/`TEMPLATE_ID` = `mn0k6lgvyo6q8utbj8jh`,
  `BUILD_ID` = `39cf4603-0ca1-4a07-8c3a-3e3bb1e12436`
- **Control plane**: `E2B_EVENTS_ADDRESS=http://192.0.2.1` (e2b event channel)
- **Process model**: root `envd` daemon provisions the box and spawns each
  agent shell command as its child. Agent tool calls are e2b-mediated.
- **Live preview**: servers started by the agent are proxied out under
  `https://{port}-{sandboxId}.e2b.app` — bind `0.0.0.0` and accept that host.
- `/code` is the (empty) e2b code-mount convention; the working tree is
  `/home/user/Capri`.

## OS / kernel

- **OS**: Debian GNU/Linux 12 (bookworm), x86_64
- **Kernel**: 6.1.158+ (PREEMPT_DYNAMIC), glibc 2.36
- **Init**: systemd; services: sshd, agetty (serial consoles), chronyd, rpcbind

## User / shell

- User `user` (uid/gid 1001), groups `user`, `sudo`, `users`
- bash 5.2.15; `HOME=/home/user`; `PATH=/usr/local/bin:/usr/bin:/bin:/usr/local/games:/usr/games`

## Toolchain (verified versions)

| Tool | Version | Path |
|------|---------|------|
| Python | **3.11.2** (GCC 12.2.0) | `/usr/bin/python3` |
| Node | v22.22.3 | `/usr/local/bin/node` |
| git | 2.39.5 | `/usr/bin/git` |
| gh | 2.23.0 | `/usr/bin/gh` |
| ripgrep | 13.0.0 | `/usr/bin/rg` |
| jq | 1.6 | `/usr/bin/jq` |
| curl / wget / make / gcc / pip | present | `/usr/bin` |

## Resources

- **CPU**: 2 cores
- **Memory**: 3.8 GiB total, ~3.4 GiB free, no swap
- **Disk**: 21 GiB root, ~5% used
- **Listening ports**: `22` (sshd), `111` (rpcbind), `49983` (e2b)

## Network — egress allow-list (verified)

Outbound is firewall-restricted to an allow-list. Verified both ways:

- ✅ `github.com` → HTTP 200
- ❌ `example.com` → `SSL_ERROR_SYSCALL` (dropped)

**Allowed hosts**: `github.com`, `codeload.github.com`, `api.github.com`,
`registry.npmjs.org`, `pypi.org`, `files.pythonhosted.org`.

## Secrets (present, never read or exposed)

`GH_TOKEN` and `GITHUB_TOKEN` are set in the environment — pre-configured
GitHub auth for `git`/`gh` against `Hamudifr/Capri`.

## Repository / git

- Working tree: `/home/user/Capri`
- Remote: `origin → https://github.com/Hamudifr/Capri.git`
- Active branch: `arena/0fc404eb-capri`
- Repo policy: stdlib-only (`capri_core`, `capri_runtime` have no third-party
  runtime dependencies); target Python 3.15 per support policy, but the
  sandbox runs 3.11.2 and `pyproject.toml` allows `>=3.11,<3.16`.

## Known internal inconsistency (flagged, not silently changed)

The repo's version record is internally inconsistent:

- `pyproject.toml`: `requires-python = ">=3.11,<3.16"` (allows 3.11)
- `requirements.txt`: comment claims `requires-python (>=3.15,<3.16)` (contradicts pyproject)
- Docs/CI/enforcement (`README.md`, `CONTRIBUTING.md`, `.github/workflows/*`,
  `capri_core/__main__.py`): "Python 3.15.x only"

The 3.15-only statements are the project's deliberate *target/CI* policy; the
sandbox *runtime* is 3.11.2. Reconciling the project policy is a consequential
decision and is flagged here rather than silently rewritten.
