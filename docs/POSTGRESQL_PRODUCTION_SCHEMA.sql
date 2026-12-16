-- Teacher blueprint: production-oriented PostgreSQL DDL design.
-- This DDL is a reference migration target, NOT automatically executed by the SQLite demo.
-- Enable row-level security, proper auth, credentials and audited migrations in production.
BEGIN;
CREATE TABLE IF NOT EXISTS organizations (
 org_id BIGSERIAL PRIMARY KEY,
 name TEXT NOT NULL UNIQUE,
 org_type TEXT NOT NULL CHECK(org_type IN ('Company','University')),
 active_verticals JSONB NOT NULL DEFAULT '[]'::jsonb,
 subscription_tier TEXT NOT NULL DEFAULT 'Starter',
 stripe_customer_id TEXT,
 guarantee_days INTEGER DEFAULT 90,
 account_status TEXT NOT NULL DEFAULT 'Active',
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS b2b_university_leads (
 lead_id BIGSERIAL PRIMARY KEY,
 org_name TEXT NOT NULL UNIQUE,
 org_type TEXT NOT NULL CHECK(org_type IN ('Company','University')),
 source TEXT,
 domain TEXT,
 decision_maker_email TEXT,
 hiring_signals TEXT,
 lead_score SMALLINT CHECK(lead_score BETWEEN 0 AND 100),
 email_status TEXT DEFAULT 'Not Contacted',
 booked_call_at TIMESTAMPTZ,
 verified BOOLEAN NOT NULL DEFAULT FALSE,
 unsubscribed BOOLEAN NOT NULL DEFAULT FALSE,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS jobs_and_training_tracks (
 track_id BIGSERIAL PRIMARY KEY,
 org_id BIGINT NOT NULL REFERENCES organizations(org_id),
 title TEXT NOT NULL,
 track_type TEXT NOT NULL CHECK(track_type IN ('Job','Training_Course')),
 required_skills_vector JSONB NOT NULL DEFAULT '[]'::jsonb,
 salary_or_tuition NUMERIC(12,2) NOT NULL DEFAULT 0,
 banner_url TEXT,
 lms_modules_json JSONB NOT NULL DEFAULT '[]'::jsonb,
 status TEXT NOT NULL DEFAULT 'Open',
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS candidates_talent_flow (
 candidate_id BIGSERIAL PRIMARY KEY,
 track_id BIGINT REFERENCES jobs_and_training_tracks(track_id),
 org_id BIGINT REFERENCES organizations(org_id),
 full_name TEXT NOT NULL,
 email TEXT NOT NULL,
 phone TEXT,
 source_university_id BIGINT REFERENCES organizations(org_id),
 parsed_cv_json JSONB NOT NULL DEFAULT '{}'::jsonb,
 skill_match_score SMALLINT CHECK(skill_match_score BETWEEN 0 AND 100),
 match_evidence JSONB NOT NULL DEFAULT '{}'::jsonb,
 flow_stage TEXT NOT NULL DEFAULT 'Applied',
 consent BOOLEAN NOT NULL DEFAULT FALSE,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS ai_interviews (
 interview_id BIGSERIAL PRIMARY KEY,
 candidate_id BIGINT NOT NULL REFERENCES candidates_talent_flow(candidate_id),
 track_id BIGINT REFERENCES jobs_and_training_tracks(track_id),
 interview_mode TEXT CHECK(interview_mode IN ('Chat','Voice','Video')),
 video_recording_url TEXT,
 full_transcript_text TEXT,
 technical_score NUMERIC(3,1),
 communication_score NUMERIC(3,1),
 overall_score NUMERIC(3,1),
 red_flags_json JSONB NOT NULL DEFAULT '[]'::jsonb,
 questions_json JSONB NOT NULL DEFAULT '[]'::jsonb,
 interviewer_notes TEXT,
 human_review_requested BOOLEAN NOT NULL DEFAULT FALSE,
 status TEXT NOT NULL DEFAULT 'Scheduled',
 consent BOOLEAN NOT NULL DEFAULT FALSE,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS training_certifications (
 cert_id BIGSERIAL PRIMARY KEY,
 candidate_id BIGINT NOT NULL REFERENCES candidates_talent_flow(candidate_id),
 track_id BIGINT NOT NULL REFERENCES jobs_and_training_tracks(track_id),
 course_progress_pct SMALLINT NOT NULL DEFAULT 0 CHECK(course_progress_pct BETWEEN 0 AND 100),
 exam_score NUMERIC(5,2),
 mock_interview_score NUMERIC(5,2),
 certificate_pdf_url TEXT,
 issued_at TIMESTAMPTZ,
 job_placement_eligible BOOLEAN NOT NULL DEFAULT FALSE,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(candidate_id,track_id)
);
CREATE TABLE IF NOT EXISTS agent_task_logs (
 task_id BIGSERIAL PRIMARY KEY,
 agent_id TEXT NOT NULL CHECK(agent_id IN ('EMP-01','EMP-02','EMP-03','EMP-04','EMP-05','EMP-06','EMP-07','EMP-08')),
 org_id BIGINT REFERENCES organizations(org_id),
 task_type TEXT NOT NULL,
 input_summary TEXT,
 output_artifact_url TEXT,
 api_cost_usd NUMERIC(12,5) DEFAULT 0,
 qa_status TEXT,
 human_approved_by TEXT,
 executed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS billing_and_placements (
 invoice_id BIGSERIAL PRIMARY KEY,
 org_id BIGINT NOT NULL REFERENCES organizations(org_id),
 candidate_id BIGINT REFERENCES candidates_talent_flow(candidate_id),
 billing_category TEXT NOT NULL,
 amount_usd NUMERIC(12,2) NOT NULL CHECK(amount_usd>=0),
 stripe_invoice_id TEXT,
 payment_status TEXT NOT NULL DEFAULT 'Draft',
 guarantee_expires_at DATE,
 description TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_applicant_org ON candidates_talent_flow(org_id);
CREATE INDEX IF NOT EXISTS idx_university_students ON candidates_talent_flow(source_university_id);
CREATE INDEX IF NOT EXISTS idx_interview_candidate ON ai_interviews(candidate_id);
CREATE INDEX IF NOT EXISTS idx_billing_org ON billing_and_placements(org_id);
CREATE INDEX IF NOT EXISTS idx_agent_executed ON agent_task_logs(executed_at DESC);
-- Additional support tables in the local demo: users, sessions, outreach_drafts.
-- Before real deployment: create matching identity tables, signed webhook event IDs,
-- per-organization RLS policies, encrypted PII storage and retention schedules.
COMMIT;
