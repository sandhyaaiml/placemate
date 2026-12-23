# PlaceMate - Placement Eligibility Shortlisting Agent

## Run
- Full stack: install Python 3.9+, then double-click `start_windows.bat` (Mac/Linux: `./start_mac_linux.sh`). Opens http://127.0.0.1:8000
- Frontend only: double-click `frontend/index.html`. Works offline (resume upload accepts TXT only in this mode).

## Structure
frontend/index.html   UI (HTML, CSS, JS, Tailwind, GSAP, Poppins all inlined)
backend/server.py     REST API: /api/data /api/companies /api/check /api/resume /api/notify
backend/engine.py     Eligibility rules + resume parser
backend/seed.json     20 demo students, 30 extra for the 50 batch, 5 companies
backend/lib/          Bundled pypdf (PDF reading)

## 3-minute demo
1. Home  2. Dashboard, then "Load 50-student campus batch"  3. Add Company
4. Eligibility: Check, search "backlog", Notify, Export CSV
5. Resume Agent: upload `sample_resume.txt`, Confirm & Match, ask "How can I improve?"

## Honest notes for judges' questions
- The agent is rule-based (no LLM), so decisions are deterministic and explainable.
- Notify is simulated; no email or SMS is sent.
- Company names and criteria are demo data, not real recruiter criteria.
- Added companies are saved to backend/data.json in full-stack mode. Delete it to reset.
- No login: local demo only.
