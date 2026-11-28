# AuthShield Lab Unified

Four standalone snapshots of the AuthShield Lab authentication-security training platform, collected in one repository: an actively maintained V5 line and the earlier v1, v3, and v5 snapshots that document its evolution.

This repository is a unified collection, not a fork: the root contains no build manifest, and each snapshot has its own backend, frontend, docs, tests, installer, and license. Every snapshot targets a **local, isolated training environment** — the FastAPI backend binds to localhost and rejects non-localhost CORS origins.

> Educational/offensive-security tooling: use these simulations only on systems you own or have explicit written permission to test. See [Responsible use](#responsible-use).

## Snapshots

| Directory | Line | Package versions | Notes |
| --- | --- | --- | --- |
| [`authshield-lab/`](authshield-lab) | V5-era, maintained line | backend and frontend `1.0.2` | Broadest module set and test suite; start here. |
| [`authshield-lab-v1/`](authshield-lab-v1) | Initial alpha | `1.0.0-alpha.1` (frontend), `1.0.0` (backend) | Original foundation snapshot. |
| [`authshield-lab-v3/`](authshield-lab-v3) | V3-era | `1.0.0-alpha.1` (frontend), `1.0.0` (backend) | Content Studio, LMS, simulation, and ecosystem additions. |
| [`authshield-lab-v5/`](authshield-lab-v5) | V5-era | `1.0.0-alpha.1` (frontend), `1.0.0` (backend) | V5 architecture and governance documentation. |

The historical READMEs in the older snapshots reference `authshieldlab/authshield-lab` as an upstream project; that reference is preserved in those files but is not a public repository today. Version numbers in package manifests, changelogs, and `.env.example` files differ across snapshots — treat each directory as its own release line.

## What is in each snapshot

- **Backend** — Python 3.11+ / FastAPI with SQLAlchemy 2.0 and SQLite, Pydantic settings, structured logging, request IDs, security headers, and `/api/docs` OpenAPI documentation. Module packages cover authentication, users, sessions, audit, defenses, attacks, content, LMS, simulation, quality, production, ecosystem, optimization, collaboration, standards, analytics, and certification. The v1 router in [`authshield-lab/backend/app/api/v1/router.py`](authshield-lab/backend/app/api/v1/router.py) registers those module routers when present.
- **Frontend** — Electron plus React 19, TypeScript, Vite, Tailwind CSS, Zustand, Radix UI primitives, and ECharts. The current renderer has login, registration, and dashboard pages, a role-aware navigation configuration, a theme engine, and accessibility primitives (skip navigation, screen-reader announcements, focus trap, keyboard navigation).
- **Documentation and tests** — architecture decision records, security and accessibility guidance, developer scripts, and layered backend/frontend tests under each snapshot's `docs/` and `tests/` directories.

## Quick start

Use the maintained [`authshield-lab/`](authshield-lab) snapshot:

```bash
git clone https://github.com/anya12forger12-max/authshield-lab-unified.git
cd authshield-lab-unified/authshield-lab

./install.sh                         # backend venv + frontend npm install
cp backend/.env.example backend/.env # replace development defaults locally
cp frontend/.env.example frontend/.env

# Terminal 1: API on http://127.0.0.1:8000 (docs at /api/docs)
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Terminal 2: Vite + Electron renderer
cd ../frontend
npm run dev
```

Run checks:

```bash
cd backend && .venv/bin/pytest
cd frontend && npm test -- --run
```

Each older snapshot has its own `install.sh` and README; follow those instructions when working on a historical line. Never commit a filled-in `.env` file.

## Project structure

```text
authshield-lab/         # maintained V5 line (backend/, frontend/, docs/, scripts/)
authshield-lab-v1/      # initial alpha snapshot
authshield-lab-v3/      # V3-era snapshot
authshield-lab-v5/      # V5-era documentation snapshot
```

Inside a snapshot:

```text
backend/app/            # FastAPI app, domain modules, API routers, shared infrastructure
backend/tests/          # unit, integration, and e2e-scaffold tests
frontend/src/renderer/  # React renderer, pages, components, themes, accessibility
frontend/electron/      # Electron main process and preload bridge
docs/                   # architecture, governance, security, and development guides
```

## Responsible use

This is a sandbox for learning authentication attacks and defenses. All simulations are local and synthetic by design; do not point them at third-party accounts, networks, or services, and do not enter real credentials or production tokens into the demo environment. The localhost-only CORS policy is a guardrail, not a security boundary for public deployment. Report vulnerabilities through the `SECURITY.md` in the snapshot you are using rather than opening a public issue.

## License and credits

There is no root license file. Each snapshot carries its own MIT License, which must be retained when redistributing it:

- [`authshield-lab/LICENSE`](authshield-lab/LICENSE) and [`authshield-lab-v5/LICENSE`](authshield-lab-v5/LICENSE): Copyright (c) 2026 AuthShield Lab Contributors.
- [`authshield-lab-v1/LICENSE`](authshield-lab-v1/LICENSE) and [`authshield-lab-v3/LICENSE`](authshield-lab-v3/LICENSE): Copyright (c) 2024 AuthShield Lab Contributors.

Snapshot-specific changelogs, contribution guides, codes of conduct, and security policies are linked from each directory's README.

## Quick start — 1 or 2 commands

```bash
./setup.sh          # install dependencies
./setup.sh run      # start the project (when a run target exists)
```

`setup.sh` detects this repository's build system and installs the right toolchain
dependencies. Use `./setup.sh test` to run the available checks. If a project has no
standard run target, the script prints the correct command from the sections above.
