# Agent Dashboard - reads your Google Sheet automatically (Render)

You do the setup ONCE. After that you only edit the Google Sheet:
- every TAB = one customer (a new tab = a new customer, automatically)
- tab names starting with "_" and hidden tabs are ignored
- a tab named like "R112 2026-11" = November 2026 history of customer R112
- row 1 of each tab: LoginID, AgentID, Agent, Status, Role, Dep
(optional columns Customer / Month also work)

## Deploy on Render (Web Service)
1. Put these files in a GitHub repo (app.py, requirements.txt, static/index.html, render.yaml).
2. Render > New > Web Service > pick the repo.
   Build: pip install -r requirements.txt
   Start: gunicorn -w 1 --threads 4 -b 0.0.0.0:$PORT app:app
   Health Check Path: /healthz
3. Environment variables:
   SHEET_ID  = your Google Sheet link (or just the id)
   APP_PASS  = (optional) a password; the dashboard then asks for a login (user: admin)
4. Deploy. Share the onrender.com link.

The Google Sheet must be shared: Share > General access > Anyone with the link > Viewer.
Changes in the sheet show up within about a minute (server cache) when the page is opened or Refresh is clicked.
Free Render services sleep after inactivity; the first open can take ~1 minute.
No database and no files are stored on the server, so nothing is lost when it restarts.
