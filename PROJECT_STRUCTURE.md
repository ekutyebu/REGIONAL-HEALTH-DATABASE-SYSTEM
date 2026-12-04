# Project Structure — Regional Health Database System (RHDS)

This document is continuously updated as modules, files, and tests are added.

## Top-Level Layout

```text
REGIONAL-HEALTH-DATABASE-SYSTEM/
├── .github/
│   └── workflows/
│       └── ci.yml                  # GitHub Actions CI (lint, unit/integration tests, build, E2E)
├── backend/                        # Python FastAPI backend (Central & Local Hospital nodes)
├── frontend/                       # Next.js (App Router) + Tailwind CSS + PWA frontend
├── database/                       # PostgreSQL DDL schema, seeds, and backup/restore scripts
├── docs/                           # Architecture, database, API, backup, and testing documentation
│   └── ARCHITECTURE.md             # Distributed system & synchronization architecture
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
