# Regional Health Database System (RHDS)

> **A Distributed and Offline-Capable Healthcare Information System for Hospitals in the Littoral Region of Cameroon.**

---

## Tech Stack

- **Frontend:** Next.js (App Router, TypeScript), Tailwind CSS (strict light theme), Chart.js, Lucide Icons
- **Offline / PWA:** Service Worker (`public/sw.js`), Web App Manifest, IndexedDB (`idb`)
- **Backend:** Python FastAPI, SQLAlchemy 2.0, Pydantic v2, JWT + RBAC (7 roles), ReportLab PDF & CSV exports
- **Database:** PostgreSQL 16+ (with portable SQLite fallback for quick local testing)
- **Testing & CI:** `pytest`, `httpx`, `ruff`, ESLint, TypeScript, Playwright, GitHub Actions

---

## Quick Start (Choose Option A or Option B)

### Option A: Run with Docker Compose (Recommended — Central + Hospital Node + PostgreSQL + Frontend)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/ekutyebu/REGIONAL-HEALTH-DATABASE-SYSTEM.git
   cd REGIONAL-HEALTH-DATABASE-SYSTEM
   ```
2. **Copy environment template:**
   ```bash
   cp .env.example .env
   ```
3. **Start all services:**
   ```bash
   docker compose up --build
   ```
4. **Open in browser:**
   - Frontend: `http://localhost:3000`
   - Central FastAPI Docs: `http://localhost:8000/docs`
   - Local Hospital FastAPI Docs (Laquintinie): `http://localhost:8001/docs`

---

### Option B: Run Locally Without Docker

#### 1. Start the FastAPI Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```
*(Optional)* To connect to PostgreSQL instead of the default local SQLite file, set `DATABASE_URL`:
```bash
# Example PostgreSQL connection string:
# export DATABASE_URL="postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/rhds_central"
uvicorn app.main:app --reload --port 8000
```
On startup, the backend automatically creates tables and seeds the **7 roles**, **permissions**, **5 Littoral Region hospitals**, **ICD-10 disease categories**, **medications**, and **demo accounts**.

#### 2. Start the Next.js Frontend
Open a second terminal:
```bash
cd frontend
npm install --legacy-peer-deps
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## Demo Accounts (Password: `Rhds@2026!`)

| Username | Role | Scope |
| :--- | :--- | :--- |
| `superadmin` | Super Administrator | Full regional & system access |
| `regionaladmin` | Regional Administrator | Regional hospitals, analytics, sync conflicts |
| `hospadmin` | Hospital Administrator | Hospital staff, patients, sync |
| `doctor` | Doctor | Consultations, diagnoses, prescriptions, cross-hospital history |
| `nurse` | Nurse | Triage, vitals, consultations, appointments |
| `receptionist` | Receptionist | Patient registration (`RHD-PAT-XXXXXX`), appointments |
| `labtech` | Laboratory Technician | Lab requests and verified results |

---

## Running Tests

### Backend (`ruff` + `pytest`)
```bash
cd backend
ruff check app tests
pytest -v
```

### Frontend (`tsc` + `eslint` + `next build` + Playwright)
```bash
cd frontend
npx tsc --noEmit
npm run lint
npm run build
npx playwright test
```

---

## Documentation

- [Project Structure](PROJECT_STRUCTURE.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Database Schema (25 Tables)](docs/DATABASE.md)
- [API Reference](docs/API.md)
- [Backup & Recovery](docs/BACKUP_RECOVERY.md)
- [Testing Report](docs/TESTING_REPORT.md)
