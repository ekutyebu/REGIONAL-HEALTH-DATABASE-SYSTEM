# Project Structure — Regional Health Database System (RHDS)

This document is continuously updated as modules, files, and tests are added.

## Top-Level Layout

```text
REGIONAL-HEALTH-DATABASE-SYSTEM/
├── .github/
│   └── workflows/
│       └── ci.yml                  # GitHub Actions CI (lint, unit/integration tests, build, E2E)
├── backend/                        # Python FastAPI backend (Central & Local Hospital nodes)
│   ├── app/
│   │   ├── api/                    # FastAPI routers (auth.py, hospitals.py, patients.py, clinical.py, sync.py, analytics.py, audit.py)
│   │   ├── core/                   # Config, DB session, JWT/bcrypt security, RBAC dependencies
│   │   ├── models/                 # SQLAlchemy ORM models (core, patient, clinical, sync_audit)
│   │   ├── schemas/                # Pydantic v2 request/response schemas (auth.py, clinical.py)
│   │   ├── services/               # Seeding, Regional Patient ID generator, duplicate detection
│   │   └── main.py                 # FastAPI entrypoint, CORS, security headers, lifespan
│   ├── tests/                      # pytest unit, integration, and security tests
│   ├── pyproject.toml              # Ruff & pytest configuration
│   └── requirements.txt            # Python dependencies
├── frontend/                       # Next.js (App Router) + Tailwind CSS + PWA frontend
├── database/                       # PostgreSQL DDL schema, seeds, and backup/restore scripts
│   ├── backup_restore.ps1          # Windows PowerShell pg_dump / psql backup & restore helper
│   ├── schema.sql                  # Full 25-table PostgreSQL schema + RHD-PAT-XXXXXX trigger
│   └── seeds/
│       └── seed_data.sql           # Roles, permissions, Littoral hospitals, ICD-10, medications
├── docs/                           # Architecture, database, API, backup, and testing documentation
│   ├── ARCHITECTURE.md             # Distributed system & synchronization architecture
│   ├── BACKUP_RECOVERY.md          # PostgreSQL backup and recovery procedures
│   └── DATABASE.md                 # 25-table PostgreSQL schema documentation
├── .env.example                    # Environment variable template
├── .gitignore                      # Git ignore rules (Node/Next.js, Python, Playwright, secrets)
├── LICENSE                         # Repository license
├── PROJECT_STRUCTURE.md            # This file: complete map of folders and files
└── README.md                       # Quick-start and installation guide
```

## File Inventory

| Path | Purpose |
| :--- | :--- |
| `.github/workflows/ci.yml` | Automated CI pipeline for backend (`ruff`, `pytest`) and frontend (`eslint`, `tsc`, `next build`, Playwright). |
| `.env.example` | Sample environment configuration for Central/Hospital nodes, PostgreSQL, JWT, and Next.js. |
| `.gitignore` | Excludes `node_modules`, `.next`, `venv`, `__pycache__`, `.env`, and test artifacts. |
| `docs/ARCHITECTURE.md` | Detailed distributed architecture, offline PWA/IndexedDB flow, and sync/conflict design. |
| `PROJECT_STRUCTURE.md` | Living inventory of all directories and files in the project. |
| `README.md` | Step-by-step setup, local run, Docker run, and testing instructions. |
