# Project Structure — Regional Health Database System (RHDS)

This document is continuously updated as modules, files, and tests are added.

## Top-Level Layout

```text
REGIONAL-HEALTH-DATABASE-SYSTEM/
├── .github/
│   └── workflows/
│       └── ci.yml                  # GitHub Actions CI (PostgreSQL + pytest/ruff + Next.js build + Playwright)
├── backend/                        # Python FastAPI backend (Central & Local Hospital nodes)
│   ├── app/
│   │   ├── api/                    # Routers: auth, hospitals, patients, clinical, sync, analytics, audit
│   │   ├── core/                   # Config, DB session, JWT/bcrypt security, RBAC dependencies
│   │   ├── models/                 # SQLAlchemy ORM models (all 25 core tables + user_sessions)
│   │   ├── schemas/                # Pydantic v2 request/response schemas (auth, clinical)
│   │   ├── services/               # Seeding, Regional Patient ID generator, duplicate detection
│   │   └── main.py                 # FastAPI entrypoint, CORS, security headers, lifespan
│   ├── tests/                      # pytest suites (auth/RBAC, clinical APIs, sync/conflicts, analytics/audit)
│   ├── Dockerfile
│   ├── pyproject.toml              # Ruff & pytest configuration
│   └── requirements.txt            # Python dependencies
├── frontend/                       # Next.js (App Router, TypeScript) + Tailwind CSS + PWA frontend
│   ├── public/
│   │   ├── manifest.json           # PWA Web App Manifest
│   │   └── sw.js                   # Service Worker for offline shell caching
│   ├── src/
│   │   ├── app/                    # Pages: login, dashboard, patients, patients/[id], consultations, prescriptions, appointments, laboratory, hospitals, sync, analytics, audit, settings
│   │   ├── components/             # AppShell, AuthContext, ServiceWorkerRegistrar
│   │   ├── lib/                    # API client (api.ts), IndexedDB offline queue (offlineDb.ts)
│   │   └── types/                  # TypeScript interfaces (rhds.ts)
│   ├── tests/
│   │   └── e2e.spec.ts             # Playwright end-to-end tests
│   ├── Dockerfile
│   ├── playwright.config.ts
│   └── package.json
├── database/                       # PostgreSQL DDL schema, seeds, and backup/restore scripts
│   ├── backup_restore.ps1          # Windows PowerShell pg_dump / psql backup & restore helper
│   ├── schema.sql                  # Full 25-table PostgreSQL schema + RHD-PAT-XXXXXX trigger
│   └── seeds/
│       └── seed_data.sql           # Roles, permissions, Littoral hospitals, ICD-10, medications
├── docs/                           # Architecture, database, API, backup, and testing documentation
│   ├── API.md
│   ├── ARCHITECTURE.md
│   ├── BACKUP_RECOVERY.md
│   ├── DATABASE.md
│   └── TESTING_REPORT.md
├── docker-compose.yml              # Multi-node orchestration (Central + Hospital A + Frontend)
├── .env.example                    # Environment variable template
├── .gitignore                      # Git ignore rules
├── LICENSE
├── PROJECT_STRUCTURE.md            # This file
└── README.md                       # Step-by-step clone-and-run guide
```
