# TalentOS — Autonomous AI HR & Talent Platform

A **new, runnable multi-role HR and talent management prototype** based on the five-vertical, eight-agent workbook supplied for the course assignment. It is *not* a repackaging of a previous HR Agency project.

![Live dashboard preview](preview_dashboard.png)

## What you can actually do

- Sign in as **Super Admin, Company, University or Candidate**, with role-scoped server-side access.
- Manage **Company/University organizations** and create separate partner portal logins.
- View the live **Super Admin Dashboard**, active accounts, paid demo subscription amounts, screening pipeline, interview counts, placement metrics and recent task audit history.
- Run each of the **eight EMP-01...EMP-08 automation workflows** individually or run the full team in sequence. Each produces a meaningful output and an audit record.
- Add or **import business/university lead CSVs**, deduplicate and verify business-domain email records. Prepare **human-reviewed outreach drafts** (no actual email sends).
- Create job openings or training programs; generate branded **SVG job banners** and a standalone **HTML job-board export**.
- Add candidates; extract skills from submitted text and compute transparent **job skill overlap evidence**. Human recruiters approve stages; no automatic hiring decisions.
- Create structured **interview sessions**; use optional browser speech synthesis/recognition, video capture with consent, human scorecards and private recordings.
- Update **training progress** and issue a genuine downloadable **PDF completion certificate** after authorized approval.
- Create and approve local **subscription, interview, university license and placement fee invoices**; compute an illustrative 90-day placement guarantee.
- Browse and **export CSV** reports and a detailed, attributable **activity log**.

### Five business verticals

1. HR Agency (RPO)
2. Job Placement
3. Talent Flow Engine
4. Company Interview Operations
5. Training & Job Platform

### Eight workbook agent roles

| Agent | Function | Offline working output |
|---|---|---|
| EMP-01 | Multi-Channel Lead Generator | Curated fictional leads + verified B2B CSV import |
| EMP-02 | B2B & University Email Marketer | Personalized drafts, opt-out safeguards, approval queue |
| EMP-03 | Graphics & Brand UI/UX Designer | Downloadable branded SVG recruitment banner |
| EMP-04 | Frontend Web & Portal Developer | Exportable mobile-friendly job/training board HTML |
| EMP-05 | Backend, API & Database Architect | Integrity checks across all eight main tables; JSON audit |
| EMP-06 | Talent Flow & CV Screening Specialist | Skills-first CV-text extraction and match evidence |
| EMP-07 | AI Interview & Assessment Operator | Interview sessions, question kits, consent/recording and human scorecards |
| EMP-08 | Placement, Training & Ops Coordinator | Draft placement invoices, guarantees, certificate approval queue |

## Quick start on Windows

1. Install **Python 3.10+** from python.org. During setup, select **Add Python to PATH**.
2. Extract the ZIP into a normal folder (do not run from inside the ZIP).
3. Double-click **`run_windows.bat`**. On first use, it downloads required Python packages.
4. Keep the black terminal window open. In Chrome/Edge, visit **http://127.0.0.1:8000**.
5. Use one of the demo logins below.

### macOS / Linux

```bash
./run_mac_linux.sh
```

### Manual run

```bash
python -m venv .venv
# Activate .venv (platform-specific)
python -m pip install -r requirements.txt
python -m uvicorn server:app --host 127.0.0.1 --port 8000
```

## Demo accounts (fictional; change for non-local use)

| Role | Email | Password |
|---|---|---|
| Super Admin | admin@talentos.demo | Demo2026! |
| Company Client | company@talentos.demo | Demo2026! |
| University Partner | university@talentos.demo | Demo2026! |
| Candidate | candidate@talentos.demo | Demo2026! |

The **Demo Profiles** login switches fill the email field. To change seeded passwords before initializing the database, set the `DEMO_PASSWORD` environment variable. Admin can add other Company/University login accounts. Remove public demo accounts and configure secure cookie HTTPS and production auth before a real deployment.

## Live prototype test script for a class presentation

1. Log in as **Super Admin** and explain the five-vertical unified dashboard.
2. Go to **AI Agent Workforce**. Click **Run all 8 agents**. Eight task rows will be logged.
3. Open **Lead Intelligence**. Explain lead qualification and the strict business-contact domain filter.
4. Go to **Outreach Approval**. Open/copy an email draft, then approve it. **No real email is sent.**
5. Open **Talent Flow**. Add a candidate and skills, run EMP-06, then view matched/missing skills. Emphasize human review.
6. Open **Interview Studio**. Create a structured interview, show questions, save consent-based transcript and human-entered rubric.
7. Open **Training & Certificates**. Update progress to 100% and issue a real downloadable PDF.
8. Open **Billing & Placements**. Create a local invoice draft and approve it without charging any payment method.
9. Switch to **Company** and **University** demo logins to show the different views and access restrictions.
10. Open **System Architecture** and **Audit & Run History** to demonstrate traceability.

## Working vs. provider-dependent capabilities

**Fully working in this ZIP:** UI/navigation, live charts, server endpoints, SQLite storage, four demo account roles, tenant-specific read permissions, workflow execution, audit logs, business CSV import, candidate CV text skill extraction, candidate applications, stage review, structured interview setup, browser speech/video with consent and private server storage, learning progress, certificate PDF generation, invoices in an internal ledger, CSV exports and job-board HTML/SVG exports.

**Not operational without external credentials and engineering:** Google/Instagram/Facebook/LinkedIn/Maps live scraping; Apify/Clay/Apollo/PhantomBuster providers; sending emails via a verified outreach service; external LLM reasoning; hosted AI voice/video interview provider; Stripe Checkout, payment charging and verified webhooks; n8n/LangGraph orchestration; Supabase/PostgreSQL deployment; cloud media storage, real identity verification and production-grade compliance. The original workbook lists these as possible provider/production technologies, not authenticated credentials.

**Important:** Candidate skill matching is intentionally transparent decision support; the software does not use protected traits, face/voice emotion analysis, automatic rejection or final hiring decisions. All interviews require participant consent before storing transcripts/recordings. Fictional sample data is clearly labeled in the UI. A human must approve outreach drafts, certificate issuance and invoice creation.

## Files

- `server.py` — FastAPI endpoints, database schema, seed data, agent workflows, authentication, media access rules.
- `static/index.html`, `styles.css`, `app.js` — responsive dashboard, portal screens, workflows.
- `docs/SYSTEM_ARCHITECTURE.svg` — editable source SVG process diagram.
- `docs/BLUEPRINT_MAPPING.md` — teacher workbook → implemented features matrix.
- `docs/POSTGRESQL_PRODUCTION_SCHEMA.sql` — production-oriented PostgreSQL adaptation of the eight main database tables.
- `docs/AGENT_SOPS.md` — operational SOPs for the eight agents.
- `docs/DEMO_PRESENTATION_SCRIPT.md` — easy English speech for the professor.
- `docs/sample_verified_leads.csv` — import example with fictional organizations.
- `tests/smoke_test.py` — end-to-end API test after starting the server (uses `TALENTOS_URL=http://127.0.0.1:8000` by default in a future environment).

### Data storage

The server creates `data/talentos.db` automatically at first start and seeds **fictional records**. This file holds all future changes. To reset the demo, stop the server, back up any work you need, delete `data/talentos.db`, and start it again. Interview recordings and exported agent artifacts are saved to `data/generated/`.

### Deployment

The project includes a `Dockerfile` for deployment to a Python-capable server. A **persistent volume** must be mounted at `DATA_DIR` (e.g. `/var/data`), otherwise data may disappear when a container restarts. Static-only GitHub Pages or a Vercel static upload does **not** run this Python backend. A production build should migrate to PostgreSQL, replace demo auth, add HTTPS and signed integrations, and complete legal/security/privacy checks.

### Security and responsible use

- The project uses salted PBKDF2 password hashing and HttpOnly SameSite cookies for local demo sessions.
- All sensitive candidate and interview routes check signed-in role and organization ownership.
- Interview recordings are stored privately and only accessible to authorized interview participant/hiring staff.
- Uploads are size-limited; no public directory listing for private recordings.
- This is a **course prototype**, not a production-approved recruitment system. Do not upload real personal CVs, confidential interview videos or charge actual customers until a proper privacy/security review is completed.

## Teacher workbook

Source: `Autonomous_AI_HR_Talent_Platform_Blueprint.xlsx`, with sheets **System Architecture Diagram**, **8-Agent Roster & Stack**, **Super Admin Dashboard**, **Client & University Portals** and **Platform Tech & DB Schema**. We kept all eight principal database table names and all eight employee IDs/roles.
