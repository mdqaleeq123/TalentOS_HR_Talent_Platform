# Eight Digital Employee Workflows — Responsibilities and SOPs

The workbook defines ambitious autonomous roles. The steps below specify operational boundaries and local-demo behavior. Each completed run is appended to the central **agent_task_logs** audit trail with a time, agent ID, output link and QA status.

## EMP-01 — Multi-Channel Lead Generator (Growth Pod)

**Business aim:** Identify hiring companies and university partners.

1. Set target sector, geography and business type.
2. In the local demo, use a curated fictional prospect pool or import a valid B2B/university CSV.
3. Verify organization type and business-domain email; reject invalid or free-mail domains in imported CSV.
4. Deduplicate records and assign a simple qualification value.
5. Save leads to `b2b_university_leads` and write the audit result.

**Production upgrade:** Configure approved Apify/Clay/Apollo providers; respect each platform's terms, robots rules, data-protection law, and contact preferences. Do not scrape restricted personal profiles.

## EMP-02 — B2B & University Email Marketer (Growth Pod)

**Business aim:** Draft targeted partner outreach, limited to company or university business contacts.

1. Select verified business/university leads with a score of at least 70.
2. Check unsubscribe status before proposing new messages.
3. Create a tailored introductory email; state a realistic benefit and a clear opt-out.
4. Queue the draft for administrator review.
5. Do **not** send an email in the local demo; operator can copy and use approved communication channels.

**Production upgrade:** Use a verified transactional/outreach provider with consent, rate limits and opt-out webhook enforcement.

## EMP-03 — Graphics & Brand UI/UX Designer (Product Tech Pod)

1. Select the latest published job/training program.
2. Apply the TalentOS style guide and organization label.
3. Generate an editable vector SVG banner artifact.
4. Place the artifact link in the track record.
5. Require human review before public publication.

**Production upgrade:** Figma/Canva design integration, licensed assets and S3-compatible versioned storage.

## EMP-04 — Frontend Web & Portal Developer (Product Tech Pod)

1. Read currently open `jobs_and_training_tracks` records.
2. Build a responsive HTML opportunity board with sanitized text content.
3. Save a standalone preview artifact.
4. Display a manual publication gate; automatic production deployment is disabled.
5. Keep the main authenticated UI separate from the public preview.

**Production upgrade:** A Vercel deployment pipeline with tested pull requests, and server-protected backend APIs.

## EMP-05 — Backend, API & Database Architect (Product Tech Pod)

1. Check all eight required primary database tables exist and are queryable.
2. Run foreign-key validation.
3. Write a JSON report with table counts, violations and timestamp.
4. Ensure company/university user actions are scoped to the appropriate organization.
5. Never apply unattended schema migrations in the demo.

**Production upgrade:** PostgreSQL + managed backups, signed Stripe webhooks, secure identity provider, queued webhooks and tracing.

## EMP-06 — Talent Flow & CV Screening Specialist (Screening Pod)

1. Store a candidate application and user-provided skill data or CV text.
2. Extract mentioned skills with a documented, inspectable keyword method.
3. Compare those skills with published job requirements.
4. Output **matched** and **unlisted** required skills plus a simple percentage.
5. **Do not** use age, gender, photo, name or other protected traits in matching. No automatic rejection, shortlist or hiring; a human reviews the evidence.

**Production upgrade:** Consent-based resume parsing and fair-validated models with audit and appeal processes.

## EMP-07 — AI Interview & Assessment Operator (Screening Pod)

1. Find a candidate marked Interview Ready/Shortlisted by a person.
2. Create five structured, role-related interview questions.
3. Use browser speech synthesis to read questions, optional browser transcription as supported.
4. If explicitly consented, capture a browser video/audio recording (max 25 MB) and store it privately.
5. Recruiter enters technical and communication ratings manually; candidate may request human review. Never assess emotions, protected traits or make final hiring decisions.

**Production upgrade:** Vapi/Retell/LiveKit transcription and accessibility options with privacy/consent protections and independent evaluation.

## EMP-08 — Placement, Training & Ops Coordinator (Fulfillment Pod)

1. Find candidates explicitly marked Hired by a human for paid jobs.
2. Draft a success-fee invoice for newly hired records not previously invoiced (sample 12% of listed salary).
3. Add an illustrative 90-day guarantee expiry, subject to organization terms.
4. Identify training records that reached 100% but still need authorization.
5. Queue manual invoice approval and certificate issue. Do not charge cards or issue unapproved certificates.

**Production upgrade:** Placement agreements, DocuSign signatures, Stripe payment verification, university LMS webhooks and guarantee SLAs.
