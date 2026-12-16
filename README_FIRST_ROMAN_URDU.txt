TalentOS - Complete Working Local Demo Project
=============================================

Ye bilkul NEW project hai. Purani HR Agency ZIP par depend nahi karta.
Teacher ki Autonomous AI HR & Talent Platform workbook ke 5 verticals,
8 employee/agent roles, 8 main database tables aur 3 portals ka working demo hai.

WINDOWS PAR CHALANE KA TARIKA:
1. ZIP extract karein (right click > Extract All).
2. System par Python 3.10 ya naya install ho.
   Python install karte waqt "Add Python to PATH" choose karein.
3. Folder mein "run_windows.bat" par double-click karein.
4. First time Python packages install honge (internet zaroori hai).
5. Terminal open rakhein. Chrome mein http://127.0.0.1:8000 open karein.
6. Login:
   admin@talentos.demo    password: Demo2026!
   company@talentos.demo  password: Demo2026!
   university@talentos.demo  password: Demo2026!
   candidate@talentos.demo   password: Demo2026!

DEMO KA TARIKA:
A. Admin login -> Overview se dashboard dekhein.
B. AI Agent Workforce -> "Run all 8 agents". Har agent ka output aur log update hoga.
C. Lead Intelligence -> verified sample leads aur CSV import dekhein.
D. Outreach Approval -> draft emails approve karein; koi real email send NAHI hoti.
E. Talent Flow -> candidate add karein, EMP-06 run karein, match evidence check karein.
F. Interview Studio -> structured questions, transcript & human scorecard save karein.
   Voice/video feature browser permission + explicit consent par depend karta hai.
G. Training & Certificates -> progress 100% kar ke "Issue PDF" karein.
H. Billing & Placements -> invoice draft approval check karein.
I. Logout kar ke Company aur University portals bhi dekh sakti hain.

IMPORTANT:
- Ye offline/local working DEMO hai, live production SaaS nahi.
- Ismein DEMO organisations, candidates, fees aur job listings imaginary hain.
- Google, LinkedIn, Instagram, Facebook scraping; real cold emails;
  LLM-based voice bot; Stripe charging; hosted PostgreSQL ke liye
  external API credentials aur deployment alag se chahiye honge.
- Teacher ko real integration batane se pehle wo connect aur test karein.
- Vercel par sirf static index.html upload karne se backend NAHI chalega.
  Server ko Python-hosting service par deploy karna hoga.

English detailed guide: README.md
Presentation explanation: docs/DEMO_PRESENTATION_SCRIPT.md
Teacher workbook mapping: docs/BLUEPRINT_MAPPING.md
