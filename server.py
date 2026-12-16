"""TalentOS | Eight-agent HR, Talent & Training Platform.
Run: python -m uvicorn server:app --host 127.0.0.1 --port 8000
Data is fictional. Requires explicit human review for hiring, outbound, billing.
"""
from __future__ import annotations
import csv, hashlib, hmac, io, json, os, random, re, secrets, sqlite3, urllib.parse, urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape as html_escape
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, Request, Response, HTTPException, Depends
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv('DATA_DIR', str(ROOT/'data')))
DATA_DIR.mkdir(parents=True, exist_ok=True)
GEN = DATA_DIR/'generated'
GEN.mkdir(exist_ok=True)
DB = DATA_DIR/'talentos.db'
DEMO_PASSWORD = os.getenv('DEMO_PASSWORD', 'Demo2026!')
ADMIN_EMAIL = os.getenv('ADMIN_EMAIL', 'admin@talentos.demo')
APP_NAME = 'TalentOS'

AGENTS = [
 ('EMP-01','Multi-Channel Lead Generator','Growth Pod','Discover and deduplicate verified Company/University leads','Lead sourcing','Search public/business sources with configured provider keys. Offline demo imports seeded fictional prospects.'),
 ('EMP-02','B2B & University Email Marketer','Growth Pod','Draft personalized company/university outreach','Outreach','Company and university B2B contacts only. Human approval; unsubscribe checks. No auto-send in demo.'),
 ('EMP-03','Graphics & Brand UI/UX Designer','Product Tech Pod','Produce branded job, training and certificate SVG assets','Creative studio','Visual assets and exportable templates, subject to approval.'),
 ('EMP-04','Frontend Web & Portal Developer','Product Tech Pod','Create a public job/training board snapshot','Frontend build','Generate responsive, standalone public HTML artifact; manual deployment.'),
 ('EMP-05','Backend, API & Database Architect','Product Tech Pod','Check health, table records and API/data integrity','System audit','Runs schema checks and generates a health report; no unattended DB migrations.'),
 ('EMP-06','Talent Flow & CV Screening Specialist','Screening Pod','Assess job skill overlap and prepare human-review evidence','Talent screening','Skills-only decision support; never auto-reject or decide hiring.'),
 ('EMP-07','AI Interview & Assessment Operator','Screening Pod','Prepare structured interview questions and sessions','Interview ops','Consent-based browser speech/video; human-entered ratings; no emotion analysis.'),
 ('EMP-08','Placement, Training & Ops Coordinator','Placement & Training Ops','Prepare placement invoices and training completion checks','Fulfillment','Admin approval required for invoices, placement and certifications.')
]
VERTICALS = [
 {'id':'hr','name':'HR Agency','short':'Recruitment as a Service','description':'Company partnerships, candidate pipelines, hiring operations and monthly retainers.','agents':['EMP-01','EMP-02','EMP-06','EMP-07','EMP-08'],'model':'Monthly retainer + success fee'},
 {'id':'placement','name':'Job Placement','short':'Match candidates to roles','description':'Public job board, applications, interview scheduling, offer and placement tracking.','agents':['EMP-01','EMP-06','EMP-07','EMP-08'],'model':'Placement success fee'},
 {'id':'talent','name':'Talent Flow','short':'Always-on talent pools','description':'Skills-first candidate profiles, transparent matching and recruiter review.','agents':['EMP-05','EMP-06'],'model':'Talent pool subscription'},
 {'id':'interview','name':'Interview Operations','short':'Structured interview rooms','description':'Consented chat, voice or video interviews, reviewer scorecards and client actions.','agents':['EMP-04','EMP-05','EMP-07'],'model':'Per-interview credit pack'},
 {'id':'training','name':'Training & Job Platform','short':'Campus-to-career pathway','description':'University cohorts, course progression, certificates and student placements.','agents':['EMP-03','EMP-04','EMP-08'],'model':'University license + course fee'},
]
TABLE_NAMES = ['b2b_university_leads','organizations','jobs_and_training_tracks','candidates_talent_flow','ai_interviews','training_certifications','agent_task_logs','billing_and_placements']

SCHEMA = '''
CREATE TABLE IF NOT EXISTS organizations (
 org_id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, org_type TEXT NOT NULL CHECK(org_type IN ('Company','University')),
 active_verticals TEXT NOT NULL DEFAULT '[]', subscription_tier TEXT DEFAULT 'Starter', stripe_customer_id TEXT,
 guarantee_days INTEGER DEFAULT 90, account_status TEXT DEFAULT 'Active', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS b2b_university_leads (
 lead_id INTEGER PRIMARY KEY, org_name TEXT NOT NULL UNIQUE, org_type TEXT NOT NULL CHECK(org_type IN ('Company','University')),
 source TEXT DEFAULT 'Manual', domain TEXT DEFAULT '', decision_maker_email TEXT DEFAULT '', hiring_signals TEXT DEFAULT '',
 lead_score INTEGER DEFAULT 50, email_status TEXT DEFAULT 'Not Contacted', booked_call_at TEXT, verified INTEGER DEFAULT 0,
 unsubscribed INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS jobs_and_training_tracks (
 track_id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(org_id), title TEXT NOT NULL,
 track_type TEXT NOT NULL CHECK(track_type IN ('Job','Training_Course')), required_skills_vector TEXT NOT NULL DEFAULT '[]',
 salary_or_tuition REAL DEFAULT 0, banner_url TEXT DEFAULT '', lms_modules_json TEXT NOT NULL DEFAULT '[]',
 status TEXT DEFAULT 'Open', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS candidates_talent_flow (
 candidate_id INTEGER PRIMARY KEY, track_id INTEGER REFERENCES jobs_and_training_tracks(track_id), org_id INTEGER REFERENCES organizations(org_id),
 full_name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT DEFAULT '', source_university_id INTEGER REFERENCES organizations(org_id),
 parsed_cv_json TEXT NOT NULL DEFAULT '{}', skill_match_score INTEGER, match_evidence TEXT NOT NULL DEFAULT '{}',
 flow_stage TEXT DEFAULT 'Applied', consent INTEGER NOT NULL DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS ai_interviews (
 interview_id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL REFERENCES candidates_talent_flow(candidate_id),
 track_id INTEGER REFERENCES jobs_and_training_tracks(track_id), interview_mode TEXT DEFAULT 'Chat',
 video_recording_url TEXT DEFAULT '', full_transcript_text TEXT DEFAULT '', technical_score REAL, communication_score REAL,
 overall_score REAL, red_flags_json TEXT DEFAULT '[]', questions_json TEXT NOT NULL DEFAULT '[]',
 interviewer_notes TEXT DEFAULT '', human_review_requested INTEGER DEFAULT 0, status TEXT DEFAULT 'Scheduled',
 consent INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS training_certifications (
 cert_id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL REFERENCES candidates_talent_flow(candidate_id),
 track_id INTEGER NOT NULL REFERENCES jobs_and_training_tracks(track_id), course_progress_pct INTEGER DEFAULT 0,
 exam_score REAL, mock_interview_score REAL, certificate_pdf_url TEXT DEFAULT '', issued_at TEXT,
 job_placement_eligible INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(candidate_id, track_id));
CREATE TABLE IF NOT EXISTS agent_task_logs (
 task_id INTEGER PRIMARY KEY, agent_id TEXT NOT NULL, org_id INTEGER REFERENCES organizations(org_id),
 task_type TEXT NOT NULL, input_summary TEXT DEFAULT '', output_artifact_url TEXT DEFAULT '', api_cost_usd REAL DEFAULT 0,
 qa_status TEXT DEFAULT 'Completed', human_approved_by TEXT DEFAULT '', executed_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS billing_and_placements (
 invoice_id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL REFERENCES organizations(org_id),
 candidate_id INTEGER REFERENCES candidates_talent_flow(candidate_id), billing_category TEXT NOT NULL,
 amount_usd REAL NOT NULL, stripe_invoice_id TEXT DEFAULT '', payment_status TEXT DEFAULT 'Draft',
 guarantee_expires_at TEXT, description TEXT DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS users (
 user_id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL, password_salt TEXT NOT NULL,
 password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','company','university','candidate')),
 org_id INTEGER REFERENCES organizations(org_id), candidate_id INTEGER REFERENCES candidates_talent_flow(candidate_id));
CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(user_id), expires_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS outreach_drafts (draft_id INTEGER PRIMARY KEY, lead_id INTEGER NOT NULL REFERENCES b2b_university_leads(lead_id),
 subject TEXT NOT NULL, body TEXT NOT NULL, status TEXT DEFAULT 'Needs Approval', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(lead_id, subject));
CREATE INDEX IF NOT EXISTS idx_candidates_org ON candidates_talent_flow(org_id);
CREATE INDEX IF NOT EXISTS idx_interviews_candidate ON ai_interviews(candidate_id);
CREATE INDEX IF NOT EXISTS idx_logs_date ON agent_task_logs(executed_at);
'''

def db():
    c = sqlite3.connect(str(DB), timeout=20)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    c.execute('PRAGMA busy_timeout=20000')
    return c

def asdicts(rows): return [dict(r) for r in rows]
def j(obj): return json.dumps(obj,ensure_ascii=False)
def utc(): return datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
def sha(password,salt): return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),180_000).hex()
def create_user(c,email,name,role,org=None,candidate=None):
    salt=secrets.token_hex(16)
    c.execute('INSERT INTO users(email,display_name,password_salt,password_hash,role,org_id,candidate_id) VALUES (?,?,?,?,?,?,?)',
      (email,name,salt,sha(DEMO_PASSWORD,salt),role,org,candidate))

def init_db():
    with db() as c:
        c.executescript(SCHEMA)
        if c.execute('SELECT COUNT(*) FROM organizations').fetchone()[0]:return
        orgs=[
          ('FinCore Systems','Company',['hr','interview'],'Growth HR',90),
          ('Nordic Tech University','University',['training','placement'],'Campus Plus',0),
          ('MedHealth Logistics','Company',['talent','placement'],'Talent Plus',90),
          ('Baltic Business School','University',['training'],'Campus Starter',0),
          ('CloudScale Retail','Company',['interview'],'Interview Credits',90),
          ('BrightBrew Ventures','Company',['hr','placement'],'Starter',90),
        ]
        for name,t,verts,tier,guarantee in orgs:
            c.execute('INSERT INTO organizations(name,org_type,active_verticals,subscription_tier,guarantee_days) VALUES (?,?,?,?,?)',(name,t,j(verts),tier,guarantee))
        tracks=[
          (1,'Senior Python Backend','Job',['python','sql','api','git','docker'],72000),
          (1,'DevOps Engineer','Job',['linux','docker','cloud','python','ci/cd'],78000),
          (1,'Product Designer','Job',['figma','design','research','prototyping'],59000),
          (2,'Full-Stack Web & AI Engineering','Training_Course',['html','css','javascript','python','ai'],1250),
          (2,'Data Analytics & FinTech Ops','Training_Course',['python','sql','excel','analytics'],900),
          (3,'Logistics Operations Analyst','Job',['excel','sql','logistics','analytics'],49000),
          (3,'People Operations Coordinator','Job',['communication','hr','excel'],44000),
          (4,'Digital Marketing & Growth','Training_Course',['marketing','seo','analytics','content'],800),
          (5,'Customer Success Specialist','Job',['communication','crm','support'],42000),
          (6,'Junior Marketing Manager','Job',['marketing','content','analytics'],48000),
        ]
        for org,title,kind,skills,money in tracks:
            c.execute('INSERT INTO jobs_and_training_tracks(org_id,title,track_type,required_skills_vector,salary_or_tuition,lms_modules_json) VALUES (?,?,?,?,?,?)',(org,title,kind,j(skills),money,j([f'Module {i}' for i in range(1,5)])))
        names=['A. Kalnins','M. Ozolina','D. Vasilev','E. Berzina','N. Ahmed','L. Martin','S. Petrova','R. Malik','K. Lewis','A. Noor','J. Silva','H. Rahman','M. Khan','T. Green','F. Evans','P. Novak','S. Mehta','L. Parker','B. Huang','O. Reid','T. Moore','K. Brooks','D. Kim','P. Foster']
        skills=['python','sql','api','git','docker','linux','cloud','figma','design','research','html','css','javascript','ai','excel','analytics','logistics','hr','communication','marketing','content','seo','crm','support']
        stages=['Applied','Screened','Interview Ready','Shortlisted','Hired']
        rng=random.Random(19)
        for idx,name in enumerate(names):
            tid=1+(idx%10)
            org=c.execute('SELECT org_id FROM jobs_and_training_tracks WHERE track_id=?',(tid,)).fetchone()[0]
            req=json.loads(c.execute('SELECT required_skills_vector FROM jobs_and_training_tracks WHERE track_id=?',(tid,)).fetchone()[0]); extra=rng.sample(skills,3)
            own=req[:3+(idx%3)] if idx%4 else req[:2]
            own=list(dict.fromkeys(own+extra))
            stage=stages[idx%5]
            c.execute('INSERT INTO candidates_talent_flow(track_id,org_id,full_name,email,parsed_cv_json,flow_stage,source_university_id) VALUES (?,?,?,?,?,?,?)',
              (tid,org,name,f'candidate{idx+1}@example.test',j({'skills':own,'summary':'Fictional demo profile; skill list provided by user.'}),stage,2 if tid in (4,5) else (4 if tid==8 else None)))
            if tid in (4,5,8):
              pct=100 if idx%3==0 else [28,63,84,91][idx%4]
              c.execute('INSERT INTO training_certifications(candidate_id,track_id,course_progress_pct,exam_score,job_placement_eligible) VALUES (?,?,?,?,?)',
                (idx+1,tid,pct,75+(idx%20),int(pct==100)))
        for idx in range(12):
            cand=idx+1; tid=c.execute('SELECT track_id FROM candidates_talent_flow WHERE candidate_id=?',(cand,)).fetchone()[0]
            c.execute('INSERT INTO ai_interviews(candidate_id,track_id,interview_mode,questions_json,status,consent,technical_score,communication_score,overall_score,full_transcript_text) VALUES (?,?,?,?,?,?,?,?,?,?)',
              (cand,tid,['Chat','Voice','Video'][idx%3],j(['Please introduce your relevant experience.','Describe a project that used these skills.','How would you handle a difficult deadline?']), 'Completed' if idx%3!=0 else 'Scheduled',1 if idx%3!=0 else 0,
                6.0+(idx%4),7.0+(idx%3),round((6+(idx%4)+7+(idx%3))/2,1) if idx%3!=0 else None,'Fictional sample interview notes.' if idx%3!=0 else ''))
        leads=[('Terra Logistics','Company','Google Maps','terra.example.test','hr@terra.example.test',83),('Westbridge University','University','LinkedIn','westbridge.example.test','careers@westbridge.example.test',91),('Solstice Ventures','Company','Google Search','solstice.example.test','jobs@solstice.example.test',75),('Harbor Business School','University','Facebook','harbor.example.test','partnerships@harbor.example.test',88),('Summit Health Tech','Company','Instagram','summit.example.test','hr@summit.example.test',68),('Maple Retail Group','Company','Manual Import','maple.example.test','hiring@maple.example.test',81),('Eastern Coding University','University','Google Search','ecu.example.test','careers@ecu.example.test',78)]
        for name,t,source,domain,email,score in leads:
          c.execute('INSERT INTO b2b_university_leads(org_name,org_type,source,domain,decision_maker_email,lead_score,verified,hiring_signals) VALUES (?,?,?,?,?,?,?,?)',(name,t,source,domain,email,score,1,'Fictional demo hiring/partnership signal'))
        invoices=[(1,None,'Subscription',4500,'Paid','Growth HR monthly retainer'),(2,None,'Uni_License',6000,'Paid','Campus training monthly license'),(3,None,'Subscription',3200,'Paid','Talent Flow monthly plan'),(5,None,'Interview_Pack',1800,'Pending','Interview credits package'),(4,None,'Uni_License',3500,'Paid','University starter license'),(1,1,'Placement_Fee',7800,'Pending','Success fee – sample hiring'),(3,6,'Placement_Fee',5400,'Paid','Success fee – logistics placement')]
        for org,cand,cat,amt,status,desc in invoices:
          c.execute('INSERT INTO billing_and_placements(org_id,candidate_id,billing_category,amount_usd,payment_status,description) VALUES (?,?,?,?,?,?)',(org,cand,cat,amt,status,desc))
        create_user(c,ADMIN_EMAIL,'Super Admin','admin')
        create_user(c,'company@talentos.demo','FinCore Hiring Team','company',1)
        create_user(c,'university@talentos.demo','Nordic Tech Partner','university',2)
        create_user(c,'candidate@talentos.demo','Candidate Demo','candidate',None,1)
        for aid,role,*_ in AGENTS:
          c.execute('INSERT INTO agent_task_logs(agent_id,task_type,input_summary,qa_status,executed_at) VALUES (?,?,?,?,?)',(aid,'Demo system initialized','Fictional sample records generated','Demo Data',utc()))

init_db()
app=FastAPI(title='TalentOS | Autonomous HR & Talent Platform',version='1.0.0')
app.mount('/static',StaticFiles(directory=str(ROOT/'static')),name='static')

@app.get('/',include_in_schema=False)
def home(): return FileResponse(str(ROOT/'static/index.html'))

@app.get('/health')
def health(): return {'status':'ok','mode':'offline-demo','db':DB.exists(),'agents':8,'verticals':5}

async def current_user(req:Request):
    token=req.cookies.get('talentos_session','')
    if not token:raise HTTPException(401,'Please sign in')
    with db() as c:
      row=c.execute('''SELECT u.* FROM sessions s JOIN users u ON u.user_id=s.user_id WHERE s.token_hash=? AND s.expires_at>?''',(hashlib.sha256(token.encode()).hexdigest(),utc())).fetchone()
    if not row:raise HTTPException(401,'Session expired; sign in again')
    return dict(row)

def require_role(user,*roles):
    if user['role'] not in roles:raise HTTPException(403,'This action is not allowed for your portal role')

def rows(sql,params=()):
    with db() as c:return asdicts(c.execute(sql,params).fetchall())

def record(c,agent,action,summary='',org=None,artifact='',qa='Completed',cost=0.0,approver=''):
    c.execute('INSERT INTO agent_task_logs(agent_id,org_id,task_type,input_summary,output_artifact_url,api_cost_usd,qa_status,human_approved_by,executed_at) VALUES (?,?,?,?,?,?,?,?,?)',
      (agent,org,action,summary,artifact,cost,qa,approver,utc()))

def scoped_org(user,org_id):
    if user['role']=='admin':return
    if user['org_id'] is None or int(user['org_id'])!=int(org_id):raise HTTPException(403,'Cross-organization access blocked')

class Login(BaseModel):
    email:str; password:str

@app.post('/api/login')
def login(payload:Login,response:Response):
    with db() as c:
        u=c.execute('SELECT * FROM users WHERE email=?',(payload.email.strip().lower(),)).fetchone()
        if not u or not hmac.compare_digest(sha(payload.password,u['password_salt']),u['password_hash']):raise HTTPException(401,'Incorrect email or password')
        token=secrets.token_urlsafe(36)
        expiry=(datetime.now(timezone.utc)+timedelta(hours=12)).strftime('%Y-%m-%d %H:%M:%S')
        c.execute('INSERT INTO sessions VALUES (?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),u['user_id'],expiry))
    response.set_cookie('talentos_session',token,httponly=True,samesite='strict',secure=os.getenv('SECURE_COOKIE','false').lower()=='true',max_age=43200,path='/')
    return {'user':{'name':u['display_name'],'email':u['email'],'role':u['role'],'org_id':u['org_id']}}

@app.post('/api/logout')
def logout(response:Response,request:Request):
    token=request.cookies.get('talentos_session','')
    if token:
      with db() as c:c.execute('DELETE FROM sessions WHERE token_hash=?',(hashlib.sha256(token.encode()).hexdigest(),))
    response.delete_cookie('talentos_session',path='/');return {'ok':True}

@app.get('/api/me')
def me(user=Depends(current_user)):
    return {k:user[k] for k in ('display_name','email','role','org_id','candidate_id')}

@app.get('/api/overview')
def overview(user=Depends(current_user)):
    require_role(user,'admin')
    with db() as c:
      s={}
      for key,sql in {
        'organizations':'SELECT COUNT(*) FROM organizations WHERE account_status="Active"',
        'companies':'SELECT COUNT(*) FROM organizations WHERE org_type="Company"',
        'universities':'SELECT COUNT(*) FROM organizations WHERE org_type="University"',
        'leads':'SELECT COUNT(*) FROM b2b_university_leads',
        'candidates':'SELECT COUNT(*) FROM candidates_talent_flow',
        'jobs':'SELECT COUNT(*) FROM jobs_and_training_tracks WHERE track_type="Job"',
        'courses':'SELECT COUNT(*) FROM jobs_and_training_tracks WHERE track_type="Training_Course"',
        'interviews':'SELECT COUNT(*) FROM ai_interviews',
        'placements':'SELECT COUNT(*) FROM candidates_talent_flow WHERE flow_stage="Hired"',
        'certified':'SELECT COUNT(*) FROM training_certifications WHERE issued_at IS NOT NULL',
        'monthly_revenue':'SELECT COALESCE(SUM(amount_usd),0) FROM billing_and_placements WHERE billing_category IN ("Subscription","Uni_License") AND payment_status="Paid"',
        'placement_fees':'SELECT COALESCE(SUM(amount_usd),0) FROM billing_and_placements WHERE billing_category="Placement_Fee" AND payment_status="Paid"',
        'total_api_cost':'SELECT ROUND(COALESCE(SUM(api_cost_usd),0),2) FROM agent_task_logs',
        'awaiting_approval':'SELECT COUNT(*) FROM outreach_drafts WHERE status="Needs Approval"',
      }.items():s[key]=c.execute(sql).fetchone()[0]
      counts=asdicts(c.execute('SELECT agent_id,COUNT(*) AS runs FROM agent_task_logs GROUP BY agent_id ORDER BY agent_id').fetchall())
      activity=asdicts(c.execute('SELECT * FROM agent_task_logs ORDER BY task_id DESC LIMIT 11').fetchall())
      pipeline=asdicts(c.execute('SELECT flow_stage AS stage,COUNT(*) AS count FROM candidates_talent_flow GROUP BY flow_stage').fetchall())
      billtypes=asdicts(c.execute('SELECT billing_category AS category,SUM(amount_usd) AS amount FROM billing_and_placements WHERE payment_status="Paid" GROUP BY billing_category').fetchall())
      orgs=asdicts(c.execute('SELECT org_type, COUNT(*) AS count FROM organizations GROUP BY org_type').fetchall())
    return {'stats':s,'activity':activity,'pipeline':pipeline,'agent_activity':counts,'revenue_breakdown':billtypes,'org_breakdown':orgs,'verticals':VERTICALS,'demo':True}

@app.get('/api/agents')
def get_agents(user=Depends(current_user)):
    require_role(user,'admin')
    ls=rows('SELECT agent_id,COUNT(*) AS runs,MAX(executed_at) AS last_run FROM agent_task_logs GROUP BY agent_id')
    by={x['agent_id']:x for x in ls}
    return [{'id':a,'title':b,'pod':pod,'responsibility':desc,'type':typ,'note':note,'runs':by.get(a,{}).get('runs',0),'last_run':by.get(a,{}).get('last_run')} for a,b,pod,desc,typ,note in AGENTS]

@app.get('/api/logs')
def logs(limit:int=100,user=Depends(current_user)):
    require_role(user,'admin')
    return rows('SELECT l.*,o.name AS organization FROM agent_task_logs l LEFT JOIN organizations o ON o.org_id=l.org_id ORDER BY l.task_id DESC LIMIT ?', (min(500,max(1,limit)),))

@app.get('/api/organizations')
def orgs(user=Depends(current_user)):
    require_role(user,'admin')
    return rows('''SELECT o.*, (SELECT COUNT(*) FROM jobs_and_training_tracks t WHERE t.org_id=o.org_id) AS tracks,
      (SELECT COUNT(*) FROM candidates_talent_flow c WHERE c.org_id=o.org_id) AS candidates
      FROM organizations o ORDER BY o.org_id''')

class OrganizationIn(BaseModel):
 name:str=Field(min_length=3,max_length=120); org_type:str; active_verticals:list[str]=[];subscription_tier:str='Starter'

@app.post('/api/organizations')
def add_org(obj:OrganizationIn,user=Depends(current_user)):
    require_role(user,'admin')
    if obj.org_type not in ['Company','University']:raise HTTPException(400,'Type must be Company or University')
    with db() as c:
     try:
      cur=c.execute('INSERT INTO organizations(name,org_type,active_verticals,subscription_tier) VALUES (?,?,?,?)',(obj.name.strip(),obj.org_type,j(obj.active_verticals),obj.subscription_tier))
     except sqlite3.IntegrityError:raise HTTPException(409,'Organization name already exists')
     record(c,'EMP-05','Organization created',obj.name,cur.lastrowid,qa='Admin Approved',approver=user['email'])
     return {'id':cur.lastrowid}

class UserCreate(BaseModel):
    email:str;display_name:str=Field(min_length=2,max_length=90);password:str=Field(min_length=10,max_length=128);
    role:str;org_id:Optional[int]=None;candidate_id:Optional[int]=None

@app.get('/api/users')
def users(user=Depends(current_user)):
    require_role(user,'admin')
    return rows('SELECT user_id,email,display_name,role,org_id,candidate_id FROM users ORDER BY user_id')

@app.post('/api/users')
def add_user(payload:UserCreate,user=Depends(current_user)):
    require_role(user,'admin')
    if payload.role not in ['company','university','candidate']:raise HTTPException(400,'Admin accounts cannot be added here')
    if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$',payload.email):raise HTTPException(400,'Invalid email format')
    with db() as c:
      if payload.role in ('company','university'):
        org=c.execute('SELECT * FROM organizations WHERE org_id=?',(payload.org_id,)).fetchone()
        if not org or org['org_type'].lower()!=payload.role:raise HTTPException(400,'Organization type mismatch')
      if payload.role=='candidate' and not c.execute('SELECT 1 FROM candidates_talent_flow WHERE candidate_id=?',(payload.candidate_id,)).fetchone():raise HTTPException(400,'Candidate profile required')
      salt=secrets.token_hex(16)
      try:
        cur=c.execute('INSERT INTO users(email,display_name,password_salt,password_hash,role,org_id,candidate_id) VALUES (?,?,?,?,?,?,?)',
          (payload.email.strip().lower(),payload.display_name.strip(),salt,sha(payload.password,salt),payload.role,payload.org_id if payload.role!='candidate' else None,payload.candidate_id if payload.role=='candidate' else None))
      except sqlite3.IntegrityError:raise HTTPException(409,'Email is already registered')
      record(c,'EMP-05','Partner portal login provisioned',f'User #{cur.lastrowid} · {payload.role}',payload.org_id,qa='Admin Approved',approver=user['email'])
    return {'id':cur.lastrowid,'message':'Account created. Share its password securely; no email was sent.'}

@app.post('/api/leads/import-csv')
async def import_leads_csv(request:Request,user=Depends(current_user)):
    require_role(user,'admin')
    raw=await request.body()
    if len(raw)>1_000_000:raise HTTPException(413,'CSV too large (limit 1 MB)')
    try:
      content=raw.decode('utf-8-sig');reader=csv.DictReader(io.StringIO(content))
      required={'org_name','org_type','domain','decision_maker_email'}
      if not required.issubset(set(reader.fieldnames or [])):raise HTTPException(400,'CSV needs org_name, org_type, domain, decision_maker_email columns')
    except UnicodeDecodeError:raise HTTPException(400,'CSV must be UTF-8')
    inserted=0;skipped=0
    with db() as c:
      for idx,x in enumerate(reader):
        if idx>=1000:break
        name=(x.get('org_name') or '').strip();typ=(x.get('org_type') or '').strip()
        email=(x.get('decision_maker_email') or '').strip().lower();domain=(x.get('domain') or '').strip().lower().removeprefix('www.')
        if len(name)<3 or typ not in ['Company','University'] or not domain or '@' not in email or email.split('@')[-1]!=domain or domain in ['gmail.com','outlook.com','yahoo.com']:
          skipped+=1;continue
        try:score=max(0,min(100,int(x.get('lead_score') or 70)))
        except ValueError:score=70
        try:c.execute('INSERT INTO b2b_university_leads(org_name,org_type,source,domain,decision_maker_email,lead_score,verified) VALUES (?,?,?,?,?,?,1)',(name,typ,'CSV Import: '+(x.get('source') or 'B2B'),domain,email,score));inserted+=1
        except sqlite3.IntegrityError:skipped+=1
      record(c,'EMP-01','B2B/University leads CSV imported',f'{inserted} verified business-domain leads imported; {skipped} skipped or duplicate',qa='Needs Manual Compliance Check')
    return {'inserted':inserted,'skipped':skipped,'notice':'CSV imported locally. No online scraping or email sending performed.'}

@app.get('/api/leads')
def leads(user=Depends(current_user)):
    require_role(user,'admin')
    return rows('SELECT l.*, (SELECT COUNT(*) FROM outreach_drafts d WHERE d.lead_id=l.lead_id) AS draft_count FROM b2b_university_leads l ORDER BY l.lead_score DESC')

class LeadIn(BaseModel):
 org_name:str=Field(min_length=3,max_length=120);org_type:str='Company';domain:str='';decision_maker_email:str='';source:str='Manual';lead_score:int=Field(default=65,ge=0,le=100)
@app.post('/api/leads')
def add_lead(x:LeadIn,user=Depends(current_user)):
    require_role(user,'admin')
    if x.org_type not in ['Company','University']:raise HTTPException(400,'Company or University only')
    with db() as c:
      try:cur=c.execute('INSERT INTO b2b_university_leads(org_name,org_type,source,domain,decision_maker_email,lead_score,verified) VALUES (?,?,?,?,?,?,?)',(x.org_name.strip(),x.org_type,x.source,x.domain,x.decision_maker_email,x.lead_score,int(bool(x.domain and x.decision_maker_email))))
      except sqlite3.IntegrityError:raise HTTPException(409,'Lead already exists')
      record(c,'EMP-01','Lead added',x.org_name+' (manual import)',qa='Pending Review')
      return {'id':cur.lastrowid}

@app.get('/api/outreach')
def drafts(user=Depends(current_user)):
    require_role(user,'admin')
    return rows('SELECT d.*,l.org_name,l.org_type,l.decision_maker_email,l.unsubscribed FROM outreach_drafts d JOIN b2b_university_leads l ON d.lead_id=l.lead_id ORDER BY d.draft_id DESC')

@app.post('/api/outreach/{draft_id}/approve')
def approve_draft(draft_id:int,user=Depends(current_user)):
    require_role(user,'admin')
    with db() as c:
      d=c.execute('SELECT d.*,l.unsubscribed FROM outreach_drafts d JOIN b2b_university_leads l USING(lead_id) WHERE draft_id=?',(draft_id,)).fetchone()
      if not d:raise HTTPException(404,'Draft not found')
      if d['unsubscribed']:raise HTTPException(400,'Unsubscribed contact cannot be approved')
      c.execute('UPDATE outreach_drafts SET status="Approved – manual send only" WHERE draft_id=?',(draft_id,))
      record(c,'EMP-02','Outreach draft approved','Draft #'+str(draft_id),qa='Admin Approved',approver=user['email'])
    return {'ok':True,'notice':'Draft approved. It was NOT automatically emailed.'}

@app.post('/api/leads/{lead_id}/unsubscribe')
def unsubscribe(lead_id:int,user=Depends(current_user)):
    require_role(user,'admin')
    with db() as c:
      c.execute('UPDATE b2b_university_leads SET unsubscribed=1,email_status="Unsubscribed" WHERE lead_id=?',(lead_id,))
      c.execute('UPDATE outreach_drafts SET status="Blocked – unsubscribed" WHERE lead_id=?',(lead_id,))
    return {'ok':True}

@app.get('/api/tracks')
def tracks(user=Depends(current_user)):
    if user['role']=='company' or user['role']=='university':
      return rows('SELECT t.*,o.name AS organization FROM jobs_and_training_tracks t JOIN organizations o ON t.org_id=o.org_id WHERE t.org_id=? ORDER BY t.track_id DESC',(user['org_id'],))
    if user['role']=='candidate':return rows('SELECT t.*,o.name AS organization FROM jobs_and_training_tracks t JOIN organizations o ON t.org_id=o.org_id WHERE t.status="Open" ORDER BY t.track_id DESC')
    return rows('SELECT t.*,o.name AS organization FROM jobs_and_training_tracks t JOIN organizations o ON t.org_id=o.org_id ORDER BY t.track_id DESC')

class TrackIn(BaseModel):
 org_id:int;title:str=Field(min_length=4,max_length=160);track_type:str='Job';required_skills:str='';salary_or_tuition:float=0
@app.post('/api/tracks')
def add_track(x:TrackIn,user=Depends(current_user)):
    require_role(user,'admin','company','university');scoped_org(user,x.org_id)
    if x.track_type not in ['Job','Training_Course']:raise HTTPException(400,'Invalid track type')
    if user['role']=='company' and x.track_type!='Job':raise HTTPException(403,'Company portal can create jobs only')
    if user['role']=='university' and x.track_type!='Training_Course':raise HTTPException(403,'University portal can create courses only')
    skills=[z.strip().lower() for z in x.required_skills.split(',') if z.strip()]
    with db() as c:
      if not c.execute('SELECT 1 FROM organizations WHERE org_id=?',(x.org_id,)).fetchone():raise HTTPException(404,'Organization not found')
      cur=c.execute('INSERT INTO jobs_and_training_tracks(org_id,title,track_type,required_skills_vector,salary_or_tuition) VALUES (?,?,?,?,?)',(x.org_id,x.title,x.track_type,j(skills),x.salary_or_tuition))
      record(c,'EMP-04','Track published',x.title,x.org_id,qa='Published by human',approver=user['email'])
      return {'id':cur.lastrowid}

@app.get('/api/candidates')
def candidates(user=Depends(current_user)):
    if user['role']=='candidate':
      return rows('SELECT c.*,t.title AS track_title,o.name AS organization FROM candidates_talent_flow c LEFT JOIN jobs_and_training_tracks t ON t.track_id=c.track_id LEFT JOIN organizations o ON o.org_id=c.org_id WHERE c.candidate_id=? OR c.email=?',(user['candidate_id'],user['email']))
    cond='WHERE c.org_id=?' if user['role']=='company' else ('WHERE c.source_university_id=?' if user['role']=='university' else '')
    args=(user['org_id'],) if cond else ()
    return rows('SELECT c.*,t.title AS track_title,o.name AS organization FROM candidates_talent_flow c LEFT JOIN jobs_and_training_tracks t ON t.track_id=c.track_id LEFT JOIN organizations o ON o.org_id=c.org_id '+cond+' ORDER BY c.candidate_id DESC',args)

class CandidateIn(BaseModel):
 full_name:str=Field(min_length=2,max_length=120);email:str;track_id:int;skills:str='';source_university_id:Optional[int]=None
@app.post('/api/candidates')
def add_candidate(x:CandidateIn,user=Depends(current_user)):
    require_role(user,'admin','company','university')
    with db() as c:
      t=c.execute('SELECT * FROM jobs_and_training_tracks WHERE track_id=?',(x.track_id,)).fetchone()
      if not t:raise HTTPException(404,'Track not found')
      if user['role']=='company':scoped_org(user,t['org_id'])
      if user['role']=='university' and x.source_university_id!=user['org_id'] and t['org_id']!=user['org_id']:raise HTTPException(403,'Invalid university enrollment')
      skills=[s.strip().lower() for s in x.skills.split(',') if s.strip()]
      cur=c.execute('INSERT INTO candidates_talent_flow(track_id,org_id,full_name,email,parsed_cv_json,source_university_id) VALUES (?,?,?,?,?,?)',(x.track_id,t['org_id'],x.full_name,x.email,j({'skills':skills}),x.source_university_id or (user['org_id'] if user['role']=='university' else None)))
      record(c,'EMP-06','Candidate profile received',f'Candidate ID {cur.lastrowid}; skill data pending review',t['org_id'],qa='Human Review Required')
      return {'id':cur.lastrowid}

class StageChange(BaseModel):stage:str
@app.post('/api/candidates/{candidate_id}/stage')
def change_stage(candidate_id:int,x:StageChange,user=Depends(current_user)):
    require_role(user,'admin','company')
    valid=['Applied','Screened','Interview Ready','Shortlisted','Offered','Hired','Onboarding','Closed']
    if x.stage not in valid:raise HTTPException(400,'Invalid stage')
    with db() as c:
      cand=c.execute('SELECT * FROM candidates_talent_flow WHERE candidate_id=?',(candidate_id,)).fetchone()
      if not cand:raise HTTPException(404,'Candidate not found')
      scoped_org(user,cand['org_id'])
      c.execute('UPDATE candidates_talent_flow SET flow_stage=? WHERE candidate_id=?',(x.stage,candidate_id))
      record(c,'EMP-08','Human stage decision',f'Candidate #{candidate_id} → {x.stage}',cand['org_id'],qa='Human Approved',approver=user['email'])
    return {'ok':True}

@app.get('/api/interviews')
def interviews(user=Depends(current_user)):
    if user['role']=='candidate':cond='WHERE c.candidate_id=? OR c.email=?';p=(user['candidate_id'],user['email'])
    elif user['role']=='admin':cond='';p=()
    elif user['role']=='university':cond='WHERE c.source_university_id=?';p=(user['org_id'],)
    else:cond='WHERE c.org_id=?';p=(user['org_id'],)
    return rows('SELECT i.*,c.full_name,c.org_id,t.title AS track_title FROM ai_interviews i JOIN candidates_talent_flow c ON c.candidate_id=i.candidate_id LEFT JOIN jobs_and_training_tracks t ON t.track_id=i.track_id '+cond+' ORDER BY i.interview_id DESC',p)

class InterviewIn(BaseModel):candidate_id:int;interview_mode:str='Chat'
@app.post('/api/interviews')
def create_interview(x:InterviewIn,user=Depends(current_user)):
    require_role(user,'admin','company')
    if x.interview_mode not in ['Chat','Voice','Video']:raise HTTPException(400,'Invalid mode')
    with db() as c:
      cand=c.execute('SELECT * FROM candidates_talent_flow WHERE candidate_id=?',(x.candidate_id,)).fetchone()
      if not cand:raise HTTPException(404,'Candidate missing')
      scoped_org(user,cand['org_id'])
      t=c.execute('SELECT * FROM jobs_and_training_tracks WHERE track_id=?',(cand['track_id'],)).fetchone()
      q=make_questions(t['title'],json.loads(t['required_skills_vector']))
      cur=c.execute('INSERT INTO ai_interviews(candidate_id,track_id,interview_mode,questions_json) VALUES (?,?,?,?)',(x.candidate_id,cand['track_id'],x.interview_mode,j(q)))
      record(c,'EMP-07','Structured interview prepared',f'Interview #{cur.lastrowid}; consent required',cand['org_id'],qa='Awaiting consent')
      return {'id':cur.lastrowid,'questions':q}

class InterviewSubmit(BaseModel):
 transcript:str=Field(default='',max_length=25000);technical_score:Optional[float]=Field(default=None,ge=0,le=10)
 communication_score:Optional[float]=Field(default=None,ge=0,le=10);interviewer_notes:str='';consent:bool=False; human_review_requested:bool=False
@app.post('/api/interviews/{interview_id}/submit')
def submit_interview(interview_id:int,x:InterviewSubmit,user=Depends(current_user)):
    require_role(user,'admin','company','candidate')
    if not x.consent:raise HTTPException(400,'Consent is required to save a transcript')
    with db() as c:
      intr=c.execute('SELECT i.*,c.org_id,c.candidate_id,c.email AS candidate_email FROM ai_interviews i JOIN candidates_talent_flow c ON c.candidate_id=i.candidate_id WHERE i.interview_id=?',(interview_id,)).fetchone()
      if not intr:raise HTTPException(404,'Interview not found')
      if user['role']=='candidate':
        if user['candidate_id']!=intr['candidate_id'] and user['email']!=intr['candidate_email']:raise HTTPException(403,'Not your interview')
        if x.technical_score is not None or x.communication_score is not None:raise HTTPException(403,'Candidates cannot score themselves')
        c.execute('UPDATE ai_interviews SET full_transcript_text=?, consent=1, status="Submitted",human_review_requested=? WHERE interview_id=?',(x.transcript,int(x.human_review_requested),interview_id))
      else:
        scoped_org(user,intr['org_id'])
        overall=round((x.technical_score+x.communication_score)/2,1) if x.technical_score is not None and x.communication_score is not None else None
        c.execute('UPDATE ai_interviews SET full_transcript_text=?, technical_score=?,communication_score=?,overall_score=?,interviewer_notes=?, consent=1,status="Completed",human_review_requested=? WHERE interview_id=?',(x.transcript,x.technical_score,x.communication_score,overall,x.interviewer_notes,int(x.human_review_requested),interview_id))
      record(c,'EMP-07','Interview feedback saved',f'Interview #{interview_id}; human-reviewed or candidate-submitted',intr['org_id'],qa='Human review',approver=user['email'])
      return {'ok':True,'notice':'No automatic hiring decision was made'}

@app.post('/api/interviews/{interview_id}/recording')
async def upload_recording(interview_id:int,request:Request,user=Depends(current_user)):
    require_role(user,'admin','company','candidate')
    with db() as c:
      intr=c.execute('SELECT c.org_id,c.candidate_id,c.email AS candidate_email,i.consent FROM ai_interviews i JOIN candidates_talent_flow c ON c.candidate_id=i.candidate_id WHERE i.interview_id=?',(interview_id,)).fetchone()
      if not intr:raise HTTPException(404,'Interview not found')
      if user['role']=='candidate':
        if user['candidate_id']!=intr['candidate_id'] and user['email']!=intr['candidate_email']:raise HTTPException(403,'Not yours')
      else:scoped_org(user,intr['org_id'])
    if request.headers.get('content-type','').split(';')[0] not in ('video/webm','video/mp4'):raise HTTPException(415,'Video/WebM only')
    if request.headers.get('x-recording-consent')!='yes':raise HTTPException(400,'Recording consent required')
    body=await request.body()
    if len(body)>25_000_000:raise HTTPException(413,'Max recording 25 MB')
    suffix='webm' if 'webm' in request.headers.get('content-type','') else 'mp4'
    path=GEN/f'interview_{interview_id}.{suffix}'
    path.write_bytes(body)
    with db() as c:
      c.execute('UPDATE ai_interviews SET video_recording_url=?,consent=1 WHERE interview_id=?',(f'/api/recordings/{interview_id}',interview_id))
      record(c,'EMP-07','Consented interview recording saved',f'Interview #{interview_id} recording ({len(body)} bytes)',intr['org_id'],qa='Private')
    return {'ok':True,'url':f'/api/recordings/{interview_id}'}

@app.get('/api/recordings/{interview_id}')
def recording(interview_id:int,user=Depends(current_user)):
    with db() as c:
      intr=c.execute('SELECT c.org_id,c.candidate_id,c.email AS candidate_email FROM ai_interviews i JOIN candidates_talent_flow c ON c.candidate_id=i.candidate_id WHERE i.interview_id=?',(interview_id,)).fetchone()
    if not intr:raise HTTPException(404,'Not found')
    if user['role']=='candidate':
      if user['candidate_id']!=intr['candidate_id'] and user['email']!=intr['candidate_email']:raise HTTPException(403,'Not yours')
    elif user['role']=='university':raise HTTPException(403,'Interview media is limited to candidate and hiring team')
    else:scoped_org(user,intr['org_id'])
    for ext,typ in [('webm','video/webm'),('mp4','video/mp4')]:
      p=GEN/f'interview_{interview_id}.{ext}'
      if p.exists():return FileResponse(str(p),media_type=typ)
    raise HTTPException(404,'No recording available')

@app.get('/api/certifications')
def certs(user=Depends(current_user)):
    if user['role']=='candidate':cond='WHERE c.candidate_id=? OR c.email=?';p=(user['candidate_id'],user['email'])
    elif user['role']=='admin':cond='';p=()
    elif user['role']=='university':cond='WHERE c.source_university_id=?';p=(user['org_id'],)
    else:cond='WHERE c.org_id=?';p=(user['org_id'],)
    return rows('SELECT t.*,c.full_name,c.source_university_id,j.title AS track_title FROM training_certifications t JOIN candidates_talent_flow c ON t.candidate_id=c.candidate_id JOIN jobs_and_training_tracks j ON t.track_id=j.track_id '+cond+' ORDER BY t.cert_id DESC',p)

class ProgressIn(BaseModel):percent:int=Field(ge=0,le=100); exam_score:Optional[float]=Field(default=None,ge=0,le=100)
@app.post('/api/certifications/{cert_id}/progress')
def progress(cert_id:int,x:ProgressIn,user=Depends(current_user)):
    require_role(user,'admin','university')
    with db() as c:
      row=c.execute('SELECT c.source_university_id,c.org_id FROM training_certifications t JOIN candidates_talent_flow c ON t.candidate_id=c.candidate_id WHERE t.cert_id=?',(cert_id,)).fetchone()
      if not row:raise HTTPException(404,'Certification not found')
      if user['role']=='university' and row['source_university_id']!=user['org_id']:raise HTTPException(403,'Not your student')
      c.execute('UPDATE training_certifications SET course_progress_pct=?,exam_score=?,job_placement_eligible=? WHERE cert_id=?',(x.percent,x.exam_score,int(x.percent==100),cert_id))
      record(c,'EMP-08','Learning progress updated',f'Certification #{cert_id} = {x.percent}%',row['org_id'],qa='Human review')
      return {'ok':True}

@app.post('/api/certifications/{cert_id}/issue')
def issue_cert(cert_id:int,user=Depends(current_user)):
    require_role(user,'admin','university')
    with db() as c:
      row=c.execute('SELECT t.*,c.full_name,c.source_university_id,c.org_id,j.title AS track_title FROM training_certifications t JOIN candidates_talent_flow c ON c.candidate_id=t.candidate_id JOIN jobs_and_training_tracks j ON j.track_id=t.track_id WHERE t.cert_id=?',(cert_id,)).fetchone()
      if not row:raise HTTPException(404,'Not found')
      if user['role']=='university' and row['source_university_id']!=user['org_id']:raise HTTPException(403,'Not your student')
      if row['course_progress_pct']<100:raise HTTPException(400,'Course progress must be 100%')
      if row['issued_at']:return {'ok':True,'url':f'/api/certifications/{cert_id}/pdf'}
      c.execute('UPDATE training_certifications SET issued_at=?, certificate_pdf_url=? WHERE cert_id=?',(utc(),f'/api/certifications/{cert_id}/pdf',cert_id))
      record(c,'EMP-08','Training certificate issued',f'Certificate #{cert_id}; admin/university approved',row['org_id'],qa='Human Approved',approver=user['email'])
    return {'ok':True,'url':f'/api/certifications/{cert_id}/pdf'}

@app.get('/api/certifications/{cert_id}/pdf')
def cert_pdf(cert_id:int,user=Depends(current_user)):
    with db() as c:
      r=c.execute('SELECT t.*,c.full_name,c.email,c.candidate_id,c.source_university_id,c.org_id,j.title AS track_title FROM training_certifications t JOIN candidates_talent_flow c ON t.candidate_id=c.candidate_id JOIN jobs_and_training_tracks j ON j.track_id=t.track_id WHERE t.cert_id=?',(cert_id,)).fetchone()
    if not r:raise HTTPException(404,'Not found')
    if user['role']=='candidate' and r['candidate_id']!=user['candidate_id'] and r['email']!=user['email']:raise HTTPException(403,'Not yours')
    if user['role']=='university' and r['source_university_id']!=user['org_id']:raise HTTPException(403,'Not yours')
    if user['role']=='company':scoped_org(user,r['org_id'])
    if not r['issued_at']:raise HTTPException(400,'Not issued yet')
    from reportlab.pdfgen import canvas
    from reportlab.lib.colors import HexColor
    buf=io.BytesIO();pdf=canvas.Canvas(buf,pagesize=(842,595))
    pdf.setFillColor(HexColor('#0e1631'));pdf.rect(0,0,842,595,fill=1,stroke=0)
    pdf.setFillColor(HexColor('#7cf1ce'));pdf.roundRect(36,36,770,523,18,stroke=1,fill=0)
    pdf.setFont('Helvetica-Bold',16);pdf.drawCentredString(421,480,'TALENTOS / TRAINING ACADEMY')
    pdf.setFillColor(HexColor('#ffffff'));pdf.setFont('Helvetica-Bold',34);pdf.drawCentredString(421,390,'CERTIFICATE OF COMPLETION')
    pdf.setFont('Helvetica',15);pdf.drawCentredString(421,337,'This certificate is awarded to')
    pdf.setFont('Helvetica-Bold',30);pdf.drawCentredString(421,282,r['full_name'][:55])
    pdf.setFont('Helvetica',15);pdf.drawCentredString(421,239,'for completing the training track')
    pdf.setFont('Helvetica-Bold',19);pdf.drawCentredString(421,205,r['track_title'][:65])
    pdf.setFont('Helvetica',11);pdf.drawCentredString(421,133,f"Issued: {r['issued_at'][:10]}  |  Certificate ID: TAL-{cert_id:05d}  |  DEMO ACADEMIC RECORD")
    pdf.setFont('Helvetica-Oblique',9);pdf.drawCentredString(421,85,'Based on an instructor-approved completion record in the local demo platform.')
    pdf.showPage();pdf.save();buf.seek(0)
    return StreamingResponse(buf,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="TAL-{cert_id:05d}.pdf"'})

@app.get('/api/billing')
def bills(user=Depends(current_user)):
    if user['role']=='candidate':raise HTTPException(403,'Candidate billing is not available')
    cond='' if user['role']=='admin' else 'WHERE b.org_id=?'
    p=() if user['role']=='admin' else (user['org_id'],)
    return rows('SELECT b.*,o.name AS organization,c.full_name AS candidate_name FROM billing_and_placements b JOIN organizations o ON o.org_id=b.org_id LEFT JOIN candidates_talent_flow c ON c.candidate_id=b.candidate_id '+cond+' ORDER BY b.invoice_id DESC',p)

class InvoiceIn(BaseModel):
 org_id:int;billing_category:str;amount_usd:float=Field(gt=0);description:str='';candidate_id:Optional[int]=None
@app.post('/api/billing')
def add_invoice(x:InvoiceIn,user=Depends(current_user)):
    require_role(user,'admin')
    if x.billing_category not in ['Subscription','Interview_Pack','Placement_Fee','Uni_License','Training_Fee']:raise HTTPException(400,'Unknown category')
    with db() as c:
      if not c.execute('SELECT 1 FROM organizations WHERE org_id=?',(x.org_id,)).fetchone():raise HTTPException(404,'Organization not found')
      cur=c.execute('INSERT INTO billing_and_placements(org_id,candidate_id,billing_category,amount_usd,description) VALUES (?,?,?,?,?)',(x.org_id,x.candidate_id,x.billing_category,x.amount_usd,x.description))
      record(c,'EMP-08','Invoice draft created',f'Invoice #{cur.lastrowid}: ${x.amount_usd:,.2f}',x.org_id,qa='Awaiting Admin Approval')
      return {'id':cur.lastrowid,'status':'Draft'}

@app.post('/api/billing/{invoice_id}/approve')
def approve_invoice(invoice_id:int,user=Depends(current_user)):
    require_role(user,'admin')
    with db() as c:
      bill=c.execute('SELECT * FROM billing_and_placements WHERE invoice_id=?',(invoice_id,)).fetchone()
      if not bill:raise HTTPException(404,'Invoice missing')
      if bill['payment_status']!='Draft':raise HTTPException(400,'Only drafts can be approved')
      c.execute('UPDATE billing_and_placements SET payment_status="Pending" WHERE invoice_id=?',(invoice_id,))
      record(c,'EMP-08','Invoice approved for payment',f'#{invoice_id} – approval only, no money charged',bill['org_id'],qa='Human Approved',approver=user['email'])
    return {'ok':True,'notice':'Approved; payment not charged in offline mode'}

@app.get('/api/public/board')
def public_board():
    return rows('''SELECT t.track_id,t.title,t.track_type,t.salary_or_tuition,t.required_skills_vector,o.name AS organization,o.org_type
     FROM jobs_and_training_tracks t JOIN organizations o ON t.org_id=o.org_id WHERE t.status="Open" ORDER BY t.track_id DESC''')

@app.get('/api/portal/company')
def company_portal(user=Depends(current_user)):
    require_role(user,'company','admin')
    oid=user['org_id'] if user['role']=='company' else 1
    data={'organization':rows('SELECT * FROM organizations WHERE org_id=?',(oid,))[0],
      'jobs':rows('SELECT * FROM jobs_and_training_tracks WHERE org_id=?',(oid,)),
      'candidates':rows('SELECT c.*,t.title AS track_title FROM candidates_talent_flow c LEFT JOIN jobs_and_training_tracks t ON c.track_id=t.track_id WHERE c.org_id=?',(oid,)),
      'interviews':rows('SELECT i.*,c.full_name FROM ai_interviews i JOIN candidates_talent_flow c ON i.candidate_id=c.candidate_id WHERE c.org_id=?',(oid,)),
      'invoices':rows('SELECT * FROM billing_and_placements WHERE org_id=?',(oid,))}
    return data

@app.get('/api/portal/university')
def university_portal(user=Depends(current_user)):
    require_role(user,'university','admin')
    oid=user['org_id'] if user['role']=='university' else 2
    return {'organization':rows('SELECT * FROM organizations WHERE org_id=?',(oid,))[0],
      'courses':rows('SELECT * FROM jobs_and_training_tracks WHERE org_id=?',(oid,)),
      'students':rows('SELECT c.*,t.title AS track_title FROM candidates_talent_flow c LEFT JOIN jobs_and_training_tracks t ON c.track_id=t.track_id WHERE c.source_university_id=?',(oid,)),
      'certifications':rows('SELECT cr.*,c.full_name,t.title AS track_title FROM training_certifications cr JOIN candidates_talent_flow c ON c.candidate_id=cr.candidate_id JOIN jobs_and_training_tracks t ON cr.track_id=t.track_id WHERE c.source_university_id=?',(oid,)),
      'invoices':rows('SELECT * FROM billing_and_placements WHERE org_id=?',(oid,))}

@app.get('/api/portal/candidate')
def candidate_portal(user=Depends(current_user)):
    require_role(user,'candidate')
    cid=user['candidate_id']
    return {'profile':rows('SELECT * FROM candidates_talent_flow WHERE candidate_id=?',(cid,))[0],
      'applications':rows('SELECT c.*,t.title AS track_title FROM candidates_talent_flow c JOIN jobs_and_training_tracks t ON t.track_id=c.track_id WHERE c.candidate_id=? OR c.email=? ORDER BY c.candidate_id DESC',(cid,user['email'])),
      'interviews':rows('SELECT i.* FROM ai_interviews i JOIN candidates_talent_flow c ON c.candidate_id=i.candidate_id WHERE c.candidate_id=? OR c.email=? ORDER BY i.interview_id DESC',(cid,user['email'])),
      'certifications':rows('SELECT cr.* FROM training_certifications cr JOIN candidates_talent_flow c ON c.candidate_id=cr.candidate_id WHERE c.candidate_id=? OR c.email=?',(cid,user['email'])),
      'job_board':rows('SELECT t.*,o.name AS organization FROM jobs_and_training_tracks t JOIN organizations o ON t.org_id=o.org_id WHERE t.status="Open"')}

class CandidateApply(BaseModel):
    track_id:int; skills:str=Field(default='',max_length=2000);consent:bool

@app.post('/api/apply')
def apply_for_track(payload:CandidateApply,user=Depends(current_user)):
    require_role(user,'candidate')
    if not payload.consent:raise HTTPException(400,'Application consent is required')
    with db() as c:
      track=c.execute('SELECT * FROM jobs_and_training_tracks WHERE track_id=? AND status="Open"',(payload.track_id,)).fetchone()
      if not track:raise HTTPException(404,'Opportunity not available')
      if c.execute('SELECT 1 FROM candidates_talent_flow WHERE email=? AND track_id=?',(user['email'],payload.track_id)).fetchone():raise HTTPException(409,'You have already applied for this opportunity')
      skills=[z.strip().lower() for z in payload.skills.split(',') if z.strip()]
      cur=c.execute('INSERT INTO candidates_talent_flow(track_id,org_id,full_name,email,parsed_cv_json,consent,source_university_id) VALUES (?,?,?,?,?,?,?)',
        (payload.track_id,track['org_id'],user['display_name'],user['email'],j({'skills':skills}),1,track['org_id'] if track['track_type']=='Training_Course' else None))
      if track['track_type']=='Training_Course':
        c.execute('INSERT INTO training_certifications(candidate_id,track_id,course_progress_pct) VALUES (?,?,0)',(cur.lastrowid,payload.track_id))
      record(c,'EMP-06','Candidate application received',f'Application #{cur.lastrowid} for track #{payload.track_id}',track['org_id'],qa='Human Review Required')
      return {'id':cur.lastrowid,'message':'Application received. Recruiter or university review is required.'}

class CVText(BaseModel):
    cv_text:str=Field(min_length=15,max_length=20000)

@app.post('/api/candidates/{candidate_id}/cv')
def parse_candidate_cv(candidate_id:int,payload:CVText,user=Depends(current_user)):
    require_role(user,'admin','company','candidate')
    known={'python','sql','api','git','docker','linux','cloud','figma','design','research','html','css','javascript','ai','excel','analytics','logistics','hr','communication','marketing','content','seo','crm','support','prototyping','ci/cd','testing','teamwork','java','finance','customer service'}
    cv=payload.cv_text.lower()
    found=[skill for skill in sorted(known) if re.search(r'(?<!\w)'+re.escape(skill)+r'(?!\w)',cv)]
    with db() as c:
      cand=c.execute('SELECT * FROM candidates_talent_flow WHERE candidate_id=?',(candidate_id,)).fetchone()
      if not cand:raise HTTPException(404,'Candidate not found')
      if user['role']=='candidate':
        if cand['candidate_id']!=user['candidate_id'] and cand['email']!=user['email']:raise HTTPException(403,'Not your profile')
      else:scoped_org(user,cand['org_id'])
      c.execute('UPDATE candidates_talent_flow SET parsed_cv_json=? WHERE candidate_id=?',(j({'skills':found,'summary':'User-submitted CV text processed by transparent keyword extraction.','text_excerpt':payload.cv_text[:1000]}),candidate_id))
      t=c.execute('SELECT * FROM jobs_and_training_tracks WHERE track_id=?',(cand['track_id'],)).fetchone()
      evidence=match_skills({'parsed_cv_json':j({'skills':found})},t)
      c.execute('UPDATE candidates_talent_flow SET skill_match_score=?,match_evidence=? WHERE candidate_id=?',(evidence['score'],j(evidence),candidate_id))
      record(c,'EMP-06','CV text parsed and skills matched',f'Candidate #{candidate_id}; {len(found)} skills found, no automatic decision',cand['org_id'],qa='Human Review Required')
    return {'skills':found,'evidence':evidence,'message':'CV skill evidence generated; a human must evaluate the applicant.'}

@app.get('/api/architecture')
def architecture(user=Depends(current_user)):
    return {'verticals':VERTICALS,'agents':[{'id':a,'title':b,'pod':c} for a,b,c,*_ in AGENTS],'tables':TABLE_NAMES,'tech_stack':{'frontend':'HTML, CSS, JavaScript (responsive offline-capable UI)','backend':'FastAPI + SQLite local demo; PostgreSQL migration schema included','automation':'8 Python agent workflows + human approval gates','payments':'SQLite demo ledger; optional Stripe webhook/checkout adapter not configured','media':'Browser permission-based MediaRecorder and speech APIs'}}

@app.get('/api/export/{kind}.csv')
def export_csv(kind:str,user=Depends(current_user)):
    require_role(user,'admin','university','company')
    allowed={'leads':('b2b_university_leads',None),'organizations':('organizations',None),'logs':('agent_task_logs',None),'candidates':('candidates_talent_flow','org_id'),'certifications':('training_certifications',None),'billing':('billing_and_placements','org_id')}
    if kind not in allowed:raise HTTPException(404,'Unknown export')
    if user['role']!='admin' and kind in ('leads','organizations','logs'):raise HTTPException(403,'Admin only')
    if user['role']=='university' and kind=='candidates':
      data=rows('SELECT * FROM candidates_talent_flow WHERE source_university_id=?',(user['org_id'],))
    elif user['role']=='university' and kind=='certifications':
      data=rows('SELECT cert.* FROM training_certifications cert JOIN candidates_talent_flow c ON c.candidate_id=cert.candidate_id WHERE c.source_university_id=?',(user['org_id'],))
    elif user['role']=='company' and kind=='certifications':
      data=rows('SELECT cert.* FROM training_certifications cert JOIN candidates_talent_flow c ON c.candidate_id=cert.candidate_id WHERE c.org_id=?',(user['org_id'],))
    else:
      table,scope=allowed[kind]
      if user['role']!='admin' and scope:data=rows(f'SELECT * FROM {table} WHERE {scope}=?',(user['org_id'],))
      else:data=rows(f'SELECT * FROM {table}')
    out=io.StringIO(); keys=list(data[0].keys()) if data else ['no_records'];writer=csv.DictWriter(out,fieldnames=keys);writer.writeheader()
    for row in data:
      row={k:("'"+str(v) if isinstance(v,str) and v and v[0] in '=+-@' else v) for k,v in row.items()}
      writer.writerow(row)
    return Response(out.getvalue(),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename="talentos-{kind}.csv"'})

def make_questions(title,skills):
    skill1=skills[0] if skills else 'your main skill'
    skill2=skills[1] if len(skills)>1 else 'teamwork'
    return [f'Tell us about a project related to {title}.',f'How have you used {skill1} in practice?',f'Please describe a challenge involving {skill2} and how you solved it.','How do you prioritize your work when deadlines overlap?','What would you like to learn in this role?']

def match_skills(cand,track):
    profile=json.loads(cand['parsed_cv_json'] or '{}');provided={re.sub(r'\s+',' ',s.strip().lower()) for s in profile.get('skills',[]) if isinstance(s,str)}
    required=json.loads(track['required_skills_vector'] or '[]')
    matched=[s for s in required if s.lower() in provided]; missing=[s for s in required if s.lower() not in provided]
    pct=round(len(matched)/len(required)*100) if required else 0
    return {'score':pct,'matched':matched,'missing':missing,'required':required,'warning':'Advisory skills-overlap only. Human assessment is required; no automatic rejection.'}

def run_agent(agent_id):
    with db() as c:
      if agent_id=='EMP-01':
        pool=[('Eclipse Automation','Company','eclipse.example.test','careers@eclipse.example.test'),('Lumen University','University','lumen.example.test','partners@lumen.example.test'),('Vector Technologies','Company','vector.example.test','recruit@vector.example.test'),('Horizon Design School','University','horizon.example.test','placement@horizon.example.test')]
        added=0
        for idx,(name,org,domain,email) in enumerate(pool):
          if not c.execute('SELECT 1 FROM b2b_university_leads WHERE org_name=?',(name,)).fetchone():
            c.execute('INSERT INTO b2b_university_leads(org_name,org_type,source,domain,decision_maker_email,lead_score,verified,hiring_signals) VALUES (?,?,?,?,?,?,1,?)',(name,org,'Curated demo source',domain,email,80+idx,'Fictional contact – approved sample only'));added+=1
        msg=f'{added} new fictional leads imported and deduplicated. Live provider scraping not configured.';qa='Demo – no live scrape';artifact='/api/leads'
      elif agent_id=='EMP-02':
        targets=c.execute('SELECT * FROM b2b_university_leads WHERE verified=1 AND unsubscribed=0 AND lead_score>=70 AND email_status="Not Contacted"').fetchall();added=0
        for l in targets:
          if c.execute('SELECT 1 FROM outreach_drafts WHERE lead_id=?',(l['lead_id'],)).fetchone():continue
          isuni=l['org_type']=='University';subject=('Campus training & placement partnership' if isuni else 'Hiring and interview operations support')+' | TalentOS'
          body=f"Hello {l['org_name']} team,\n\nWe support {'universities with student training, certificates and placements' if isuni else 'companies with structured candidate sourcing, interviews and recruitment operations'}.\n\nWould your team be open to a short, optional introduction call? If not relevant, please let us know and we will not follow up.\n\nRegards,\nTalentOS Partnerships\n\n[Draft only – never auto-sent]"
          c.execute('INSERT INTO outreach_drafts(lead_id,subject,body) VALUES (?,?,?)',(l['lead_id'],subject,body));added+=1
        msg=f'{added} personalized B2B/University drafts prepared, pending manual approval. No email sent.';qa='Needs Human Approval';artifact='/api/outreach'
      elif agent_id=='EMP-03':
        t=c.execute('SELECT t.*,o.name AS org_name FROM jobs_and_training_tracks t JOIN organizations o ON t.org_id=o.org_id ORDER BY t.track_id DESC LIMIT 1').fetchone()
        title=html_escape(t['title']);org=html_escape(t['org_name']);kind=html_escape(t['track_type'])
        svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="628" viewBox="0 0 1200 628"><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="#0b1737"/><stop offset="1" stop-color="#603ff8"/></linearGradient></defs><rect width="1200" height="628" fill="url(#g)"/><circle cx="1040" cy="96" r="230" fill="#7ce5e6" opacity=".13"/><circle cx="1090" cy="550" r="310" fill="#8f74fc" opacity=".18"/><rect x="70" y="72" width="160" height="44" rx="22" fill="#8cebd7"/><text x="93" y="102" font-family="Arial" font-size="22" font-weight="bold" fill="#10223e">TALENTOS</text><text x="76" y="252" font-family="Arial" font-size="24" fill="#c7cef8">{kind} OPPORTUNITY</text><text x="76" y="333" font-family="Arial" font-size="54" font-weight="bold" fill="white">{title[:38]}</text><text x="76" y="404" font-family="Arial" font-size="31" fill="#e1dfff">{org[:40]}</text><rect x="76" y="480" width="380" height="60" rx="17" fill="#8cebd7"/><text x="114" y="520" font-family="Arial" font-size="25" font-weight="bold" fill="#14233e">Explore this opportunity</text></svg>'''
        name=f'job-banner-{t["track_id"]}.svg'; (GEN/name).write_text(svg,encoding='utf-8');c.execute('UPDATE jobs_and_training_tracks SET banner_url=? WHERE track_id=?',(f'/api/artifacts/{name}',t['track_id']))
        msg=f'Branded SVG banner generated for {t["title"]}';qa='Review asset';artifact=f'/api/artifacts/{name}'
      elif agent_id=='EMP-04':
        t=c.execute('SELECT t.*,o.name AS org_name FROM jobs_and_training_tracks t JOIN organizations o ON t.org_id=o.org_id WHERE t.status="Open"').fetchall()
        cards=''.join(f'<article><span>{html_escape(x["track_type"])}</span><h2>{html_escape(x["title"])}</h2><p>{html_escape(x["org_name"])}</p></article>' for x in t)
        h=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TalentOS Opportunities</title><style>body{{background:#f4f5fa;color:#111a34;font-family:system-ui;margin:0}}header{{background:#111e43;color:white;padding:55px 8%}}h1{{font-size:42px;margin:0}}main{{padding:35px 8%;display:grid;grid-template-columns:repeat(auto-fill,minmax(245px,1fr));gap:20px}}article{{background:white;padding:27px;border-radius:20px;box-shadow:0 8px 20px #12244212}}span{{font-size:12px;color:#6857d4;font-weight:bold}}h2{{font-size:23px}}p{{color:#737b93}}</style><header><h1>Discover your next opportunity</h1><p>TalentOS | Recruitment and University Training · Demo catalogue</p></header><main>{cards}</main></html>'''
        (GEN/'public-opportunities.html').write_text(h,encoding='utf-8')
        msg=f'Exported responsive public board with {len(t)} active job/training cards (HTML preview).';qa='Human publish required';artifact='/api/artifacts/public-opportunities.html'
      elif agent_id=='EMP-05':
        audit={name:c.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0] for name in TABLE_NAMES}
        foreign=c.execute('PRAGMA foreign_key_check').fetchall()
        report={'timestamp':utc(),'status':'healthy' if not foreign else 'issues_found','foreign_key_issues':len(foreign),'counts':audit,'note':'Local SQLite demo; PostgreSQL is the production target.'}
        (GEN/'system-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        msg=f'Database integrity: {len(foreign)} FK violations. Checked {len(TABLE_NAMES)} blueprint tables.';qa='Verified' if not foreign else 'Needs Attention';artifact='/api/artifacts/system-audit.json'
      elif agent_id=='EMP-06':
        cs=c.execute('SELECT * FROM candidates_talent_flow').fetchall();count=0
        for cand in cs:
          t=c.execute('SELECT * FROM jobs_and_training_tracks WHERE track_id=?',(cand['track_id'],)).fetchone()
          if not t:continue
          e=match_skills(cand,t)
          c.execute('UPDATE candidates_talent_flow SET skill_match_score=?, match_evidence=? WHERE candidate_id=?',(e['score'],j(e),cand['candidate_id']));count+=1
        msg=f'{count} skills-based match reviews updated. No hiring or rejection decisions performed.';qa='Human Review Required';artifact='/api/candidates'
      elif agent_id=='EMP-07':
        cand=c.execute('SELECT c.*,t.title,t.required_skills_vector FROM candidates_talent_flow c JOIN jobs_and_training_tracks t ON c.track_id=t.track_id WHERE c.flow_stage IN ("Interview Ready","Shortlisted") ORDER BY c.candidate_id DESC LIMIT 1').fetchone()
        if cand:
          current=c.execute('SELECT 1 FROM ai_interviews WHERE candidate_id=? AND status IN ("Scheduled","Submitted")',(cand['candidate_id'],)).fetchone()
          if current: msg=f'Candidate #{cand["candidate_id"]} already has a scheduled interview.'
          else:
            q=make_questions(cand['title'],json.loads(cand['required_skills_vector']))
            new=c.execute('INSERT INTO ai_interviews(candidate_id,track_id,questions_json,interview_mode) VALUES (?,?,?,?)',(cand['candidate_id'],cand['track_id'],j(q),'Chat'))
            msg=f'Structured interview #{new.lastrowid} scheduled for candidate #{cand["candidate_id"]}; consent required.'
        else:msg='No candidate in Interview Ready/Shortlisted stage; no session created.'
        qa='Awaiting candidate consent';artifact='/api/interviews'
      elif agent_id=='EMP-08':
        hired=c.execute('SELECT c.*,o.guarantee_days,t.salary_or_tuition FROM candidates_talent_flow c JOIN organizations o ON c.org_id=o.org_id JOIN jobs_and_training_tracks t ON t.track_id=c.track_id WHERE c.flow_stage="Hired" AND t.track_type="Job"').fetchall()
        inv_created=0
        for x in hired:
          existing=c.execute('SELECT 1 FROM billing_and_placements WHERE candidate_id=? AND billing_category="Placement_Fee"',(x['candidate_id'],)).fetchone()
          if not existing:
            expires=(datetime.now(timezone.utc)+timedelta(days=x['guarantee_days'] or 90)).strftime('%Y-%m-%d')
            c.execute('INSERT INTO billing_and_placements(org_id,candidate_id,billing_category,amount_usd,payment_status,guarantee_expires_at,description) VALUES (?,?,?,?,?,?,?)',(x['org_id'],x['candidate_id'],'Placement_Fee',round(x['salary_or_tuition']*.12,2),'Draft',expires,'Demo 12% success fee – admin approval required'))
            inv_created+=1
        eligible=c.execute('SELECT COUNT(*) FROM training_certifications WHERE course_progress_pct=100 AND issued_at IS NULL').fetchone()[0]
        msg=f'{inv_created} draft placement fee invoice(s); {eligible} completed training record(s) awaiting authorized certificate issue.';qa='Admin Approval Required';artifact='/api/billing'
      else:raise HTTPException(404,'Unknown agent')
      record(c,agent_id,dict((x[0],x[4]) for x in AGENTS)[agent_id],msg,artifact=artifact,qa=qa,cost=0.0)
      return {'agent':agent_id,'message':msg,'status':qa,'artifact':artifact,'run_at':utc()}

@app.post('/api/agents/{agent_id}/run')
def invoke_agent(agent_id:str,user=Depends(current_user)):
    require_role(user,'admin')
    if agent_id not in [a[0] for a in AGENTS]:raise HTTPException(404,'Agent not found')
    return run_agent(agent_id)

@app.post('/api/agents/run-all')
def run_all(user=Depends(current_user)):
    require_role(user,'admin')
    return {'results':[run_agent(agent[0]) for agent in AGENTS]}

@app.get('/api/artifacts/{name}')
def artifact(name:str,user=Depends(current_user)):
    require_role(user,'admin','company','university')
    if '/' in name or '\\' in name or name.startswith('.'):raise HTTPException(400,'Invalid filename')
    p=GEN/name
    if not p.is_file():raise HTTPException(404,'Artifact not found')
    kind='image/svg+xml' if name.endswith('.svg') else 'application/json' if name.endswith('.json') else 'text/html' if name.endswith('.html') else 'application/octet-stream'
    headers={'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'",'X-Content-Type-Options':'nosniff'}
    return FileResponse(str(p),media_type=kind,headers=headers)

@app.exception_handler(sqlite3.Error)
async def sql_error(request:Request,exc:sqlite3.Error):
    return JSONResponse(status_code=400,content={'detail':'Database request failed. Check input and logs.'})
