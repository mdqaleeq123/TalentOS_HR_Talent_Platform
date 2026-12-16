# Source Workbook → TalentOS Implementation Map

This implementation was built against the teacher's uploaded **Autonomous_AI_HR_Talent_Platform_Blueprint.xlsx**, rather than the former HR Agency ZIP. It is a *runnable local prototype*; it is not described as a live production SaaS platform.

## Workbook sheet: System Architecture Diagram

The workbook defines **four stages** and **five business verticals**.

| Blueprint stage | Blueprint agents | TalentOS screens / behavior |
|---|---|---|
| Stage 1: B2B & University Lead Acquisition | EMP-01, EMP-02 | Lead Intelligence, business-domain CSV import, qualification, outreach draft approval |
| Stage 2: Platform Build, Design & Infrastructure | EMP-03, EMP-04, EMP-05 | SVG banner generator, responsive job/training board HTML, shared backend and data checks |
| Stage 3: Talent Flow, Screening & Interview Operations | EMP-06, EMP-07 | Skill parsing, transparent evidence, structured interviews, consent, human scorecards |
| Stage 4: Training, Placement & Governance | EMP-08 + Super Admin + Portals | 90-day guarantee draft, training certificate approval, billing ledger, dashboard, role portals |

The Business Verticals page describes all five areas: HR Agency, Job Placement, Talent Flow, Interview Operations and Training & Job Platform. The source SVG `SYSTEM_ARCHITECTURE.svg` depicts the same flow.

## Workbook sheet: 8-Agent Roster & Stack

| Workbook ID | Exact workbook job title | Working local demo | Not activated / needs separate service |
|---|---|---|---|
| EMP-01 | Multi-Channel Lead Generator | Duplicate-safe fictional leads + verified B2B CSV import and audit | Live Google Maps/Search, Instagram, Facebook, LinkedIn scraping/Apify |
| EMP-02 | B2B & University Email Marketer | Company/University draft emails, human approval, opt-out controls | Real sending, Smartlead/Instantly/HubSpot, reply analytics |
| EMP-03 | Graphics & Brand UI/UX Designer | Branded SVG campaign banner and PDF certificate template | Figma/Canva/AI image generation service |
| EMP-04 | Frontend Web & Portal Developer | Working responsive portal UI; static public job-board export | GitHub pull requests/Vercel production auto-deploy |
| EMP-05 | Backend, API & Database Architect | FastAPI, SQLite database, role auth, integrity report and audit | PostgreSQL/Supabase, cloud backups, Redis, Stripe and live webhook automation |
| EMP-06 | Talent Flow & CV Screening Specialist | Text-to-skills parser, skills-overlap evidence, candidate routing by human decision | External semantic embeddings / professional resume parsing API |
| EMP-07 | AI Interview & Assessment Operator | Generated question sets, optional browser speech/recording with consent, reviewer scorecards | Vapi/Retell/LiveKit/Whisper/LLM scoring |
| EMP-08 | Placement, Training & Ops Coordinator | Draft invoices, guarantee expiry, training completion queue and PDF certificates | DocuSign, Stripe invoicing and production LMS webhooks |

**Human-in-the-loop safety:** Agent automation is used for routine preparation and traceability. A person approves external communications, candidate disposition, certifications and billing. Interviews cannot automatically determine hiring suitability.

## Workbook sheet: Super Admin Dashboard

Implemented: account counts, company/university split, paid subscription/license demo totals, talent profile counts, hiring pipeline, interviews, placements, eight-agent activity, task log with QA status and recorded cost, export CSV. Figures are calculated from the live local database. The source workbook's large numeric figures are illustrative **not copied as real achievements**.

## Workbook sheet: Client & University Portals

- **Company Client Portal**: organization-scoped job roles, candidate shortlists/stages, interview scorecards, authorized media and invoices.
- **University Partner Portal**: university-scoped training tracks, students, completion percentages, issue-approved certificate PDFs and invoices.
- **Candidate Portal**: candidate-owned applications, optional CV-text skill review, consent-based interviews, certificates, public job/training catalogue.
- **Billing module**: one shared internal ledger across subscriptions, interview packs, placement fees and university licenses. **No Stripe charge is made.**

## Workbook sheet: Platform Tech & DB Schema

The local SQLite database creates these exact eight workbook tables:

1. `b2b_university_leads`
2. `organizations`
3. `jobs_and_training_tracks`
4. `candidates_talent_flow`
5. `ai_interviews`
6. `training_certifications`
7. `agent_task_logs`
8. `billing_and_placements`

Support tables: `users`, `sessions`, `outreach_drafts`. A separate PostgreSQL DDL adaptation is provided in `POSTGRESQL_PRODUCTION_SCHEMA.sql`; the current runtime uses SQLite, not a PostgreSQL server.

## What a production deployment still needs

Real OAuth/SSO with MFA and administrative policies; audited PostgreSQL tenant isolation; secure object storage and consent management; signed payment provider webhooks; separate integrations for public/authorized business data extraction, CRM and email; actual model credentials and testing; scheduler/queue and retry handling; privacy and fair-hiring governance; rate limits and backup/monitoring.

**Do not present any unconnected provider as working or invented sample records as real leads, users, revenue, or jobs.**
