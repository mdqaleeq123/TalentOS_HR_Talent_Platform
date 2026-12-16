"""Visual QA without Chromium network; bridge all API calls through Python HTTP client."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import httpx,re,json
ROOT=Path(__file__).resolve().parents[1]
html=(ROOT/'static/index.html').read_text()
html=re.sub(r'<link rel="stylesheet"[^>]*>','',html)
html=re.sub(r'<link rel="icon"[^>]*>','',html)
html=html.replace('<script src="/static/app.js" defer></script>','')
css=(ROOT/'static/styles.css').read_text();css=css.split('\n',1)[1]
client=httpx.Client(base_url='http://127.0.0.1:8011',timeout=20)
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=b.new_page(viewport={'width':1450,'height':940},device_scale_factor=1)
 page.on('pageerror',lambda e:print('JSERR',e))
 def bridge(o):
  try:
   path=o.get('url','/')
   r=client.request(o.get('method','GET'),path,content=o.get('body'),headers={'Content-Type':'application/json'} if o.get('body') else None)
   return {'status':r.status_code,'text':r.text,'headers':{'Content-Type':r.headers.get('content-type','application/json')}}
  except Exception as e:print('bridge error',e);return {'status':500,'text':json.dumps({'detail':str(e)}),'headers':{'Content-Type':'application/json'}}
 page.expose_function('pythonFetch',bridge)
 page.set_content(html,wait_until='domcontentloaded')
 page.add_style_tag(content=css)
 page.evaluate('''window.fetch=async (url,opts={})=>{let r=await window.pythonFetch({url:String(url),method:opts.method||'GET',body:opts.body||null});return new Response(r.text,{status:r.status,headers:r.headers})}''')
 page.add_script_tag(content=(ROOT/'static/app.js').read_text())
 page.locator('#login:not([hidden])').wait_for(timeout=10000)
 page.screenshot(path=str(ROOT/'preview_login.png'),full_page=True)
 page.locator('#login-form button').click()
 page.locator('.hero').wait_for(timeout=10000)
 page.screenshot(path=str(ROOT/'preview_dashboard.png'),full_page=True)
 print('DASHBOARD',page.locator('.page-heading h1').inner_text(),'NAV',page.locator('.nav-button').count());print('STYLE',page.evaluate("({sidebar:getComputedStyle(document.querySelector('.sidebar')).backgroundColor,stats:getComputedStyle(document.querySelector('.stat-card')).backgroundColor,surface:getComputedStyle(document.querySelector('.surface')).backgroundColor,css:document.styleSheets.length,dark:getComputedStyle(document.documentElement).getPropertyValue('--dark'),rules:[...document.styleSheets[0].cssRules].slice(0,4).map(x=>x.cssText.slice(0,180))})"))
 page.locator('#sidebar-menu [data-page="agents"]').click()
 page.locator('.agent-card').first.wait_for(timeout=10000)
 page.screenshot(path=str(ROOT/'preview_agents.png'),full_page=True)
 print('AGENTS',page.locator('.agent-card').count())
 page.locator('#sidebar-menu [data-page="candidates"]').click()
 page.locator('.data-table').wait_for(timeout=10000)
 print('CANDIDATES',page.locator('.data-table tbody tr').count())
 for pgname in ['dashboard','verticals','agents','organizations','leads','outreach','tracks','candidates','interviews','certifications','billing','logs','architecture','company','university','board']:
  page.locator(f'#sidebar-menu [data-page="{pgname}"]').click()
  page.wait_for_function('(p) => document.querySelector("#crumb-title").textContent===p',arg={'dashboard':'Overview','verticals':'Business Verticals','agents':'AI Agent Workforce','organizations':'Organizations','leads':'Lead Intelligence','outreach':'Outreach Approval','tracks':'Jobs & Training','candidates':'Talent Flow','interviews':'Interview Studio','certifications':'Training & Certificates','billing':'Billing & Placements','logs':'Audit & Run History','architecture':'System Architecture','company':'Company Client Portal','university':'University Partner Portal','board':'Public Opportunities'}[pgname])
  page.wait_for_timeout(140)
  assert not page.locator('#content').inner_text().startswith('Could not load'),pgname
  print('OK UI',pgname)
 page.locator('#logout-side').click()
 for email,section in [('company@talentos.demo','company'),('university@talentos.demo','university'),('candidate@talentos.demo','candidate')]:
  page.locator('#email').fill(email)
  page.locator('#password').fill('Demo2026!')
  page.locator('#login-form button').click()
  page.locator('.page-heading').wait_for(timeout=10000)
  page.wait_for_timeout(150)
  print('PORTAL',email,page.locator('.page-heading h1').inner_text())
  assert not page.locator('#content').inner_text().startswith('Could not load')
  if section=='candidate':
   page.locator('#sidebar-menu [data-page="board"]').click()
   page.locator('[data-action="apply"]').first.wait_for(timeout=10000)
   print('candidate apply buttons',page.locator('[data-action="apply"]').count())
  page.locator('#logout-side').click()
 b.close()
