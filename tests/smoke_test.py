"""Run against a locally running TalentOS server: python tests/smoke_test.py"""
import json, os, sys
from urllib.parse import urljoin
import httpx
base=os.getenv('TALENTOS_URL','http://127.0.0.1:8000')
c=httpx.Client(base_url=base,timeout=30,follow_redirects=True)

def ok(resp,note):
 if resp.status_code>=400:print('FAIL',note,resp.status_code,resp.text[:200]);sys.exit(1)
 print('OK',note,resp.status_code)
 return resp.json() if 'application/json' in resp.headers.get('content-type','') else resp.content

ok(c.get('/health'),'Health')
ok(c.get('/'),'Home')
ok(c.post('/api/login',json={'email':'admin@talentos.demo','password':'Demo2026!'}),'Admin login')
for url in ['/api/me','/api/overview','/api/agents','/api/organizations','/api/leads','/api/outreach','/api/tracks','/api/candidates','/api/interviews','/api/certifications','/api/billing','/api/logs','/api/architecture','/api/portal/company','/api/portal/university','/api/public/board','/api/export/leads.csv']:
 ok(c.get(url),url)
for i in range(1,9):
 r=ok(c.post(f'/api/agents/EMP-{i:02d}/run'),f'Agent {i}')
 print('   ',r['message'][:130])
# test additions and full operation
l=ok(c.post('/api/leads',json={'org_name':'QA Test Partners','org_type':'Company','domain':'qatest.example.test','decision_maker_email':'hiring@qatest.example.test','lead_score':91}),'New lead');lid=l['id']
r=ok(c.post('/api/agents/EMP-02/run'),'Outreach draft')
drafts=c.get('/api/outreach').json()
idnext=next(x['draft_id'] for x in drafts if x['lead_id']==lid)
ok(c.post(f'/api/outreach/{idnext}/approve'),'Approve draft')
org=ok(c.post('/api/organizations',json={'name':'Test Talent LLC','org_type':'Company','active_verticals':['hr','placement']}),'Create organization')
track=ok(c.post('/api/tracks',json={'org_id':org['id'],'title':'Senior Test Engineer','track_type':'Job','required_skills':'python, testing, api','salary_or_tuition':55000}),'Create job')
cand=ok(c.post('/api/candidates',json={'full_name':'QA Fictional Candidate','email':'qatestcandidate@example.test','track_id':track['id'],'skills':'python, testing, teamwork'}),'Create candidate')
ok(c.post('/api/agents/EMP-06/run'),'Skills matching')
ok(c.post(f'/api/candidates/{cand["id"]}/stage',json={'stage':'Interview Ready'}),'Human shortlist stage')
it=ok(c.post('/api/interviews',json={'candidate_id':cand['id'],'interview_mode':'Chat'}),'Create interview')
ok(c.post(f'/api/interviews/{it["id"]}/submit',json={'transcript':'I used Python and testing in a project.','technical_score':8,'communication_score':7,'consent':True}),'Save scored interview')
ok(c.post(f'/api/candidates/{cand["id"]}/stage',json={'stage':'Hired'}),'Human hired stage')
ok(c.post('/api/agents/EMP-08/run'),'Placement invoices')
ok(c.post('/api/agents/run-all'),'Run all agents')
ok(c.get('/api/overview'),'Updated overview')
ok(c.post('/api/logout'),'Admin logout')
ok(c.post('/api/login',json={'email':'company@talentos.demo','password':'Demo2026!'}),'Company login')
ok(c.get('/api/portal/company'),'Company portal')
scoped=c.get('/api/organizations'); assert scoped.status_code==403,scoped.status_code
scope_err=c.post('/api/candidates/4/stage',json={'stage':'Hired'});assert scope_err.status_code==403,scope_err.text
print('OK role scopes blocked')
ok(c.post('/api/logout'),'Company logout')
ok(c.post('/api/login',json={'email':'university@talentos.demo','password':'Demo2026!'}),'University login')
u=ok(c.get('/api/portal/university'),'University portal')
if u['certifications']:
 cert=u['certifications'][0]
 ok(c.post(f'/api/certifications/{cert["cert_id"]}/progress',json={'percent':100,'exam_score':95}),'Learning progress')
 ok(c.post(f'/api/certifications/{cert["cert_id"]}/issue'),'Issue certificate')
 assert c.get(f'/api/certifications/{cert["cert_id"]}/pdf').content[:4]==b'%PDF'
 print('OK certificate generated')
ok(c.post('/api/logout'),'University logout')
ok(c.post('/api/login',json={'email':'candidate@talentos.demo','password':'Demo2026!'}),'Candidate login')
ok(c.get('/api/portal/candidate'),'Candidate portal')
assert c.get('/api/overview').status_code==403
assert c.get('/api/portal/company').status_code==403
print('ALL PASS')
