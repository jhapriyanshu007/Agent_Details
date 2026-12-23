import io, os, re, time, secrets, threading, datetime
import requests
from flask import Flask, jsonify, send_from_directory, request, Response
from openpyxl import load_workbook

RAW = os.environ.get("SHEET_ID", "").strip()          # full Google Sheet link or just the id
_m = re.search(r"/d/([\w-]+)", RAW)
SHEET_ID = _m.group(1) if _m else RAW
CACHE_SECONDS = int(os.environ.get("CACHE_SECONDS", "60"))
APP_USER = os.environ.get("APP_USER", "admin")
APP_PASS = os.environ.get("APP_PASS", "")             # optional login; empty = no login

app = Flask(__name__, static_folder="static", static_url_path="/static")
_cache = {"t": 0, "data": None}
_lock = threading.Lock()


@app.before_request
def auth():
    if not APP_PASS or request.path == "/healthz":
        return None
    a = request.authorization
    if a and secrets.compare_digest(a.username or "", APP_USER) and secrets.compare_digest(a.password or "", APP_PASS):
        return None
    return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="Agent Dashboard"'})


def cell(v):
    if v is None:
        return ""
    if isinstance(v, datetime.datetime):
        return v.date().isoformat() if v.time() == datetime.time(0) else v.isoformat(sep=" ")
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def fetch_sheet():
    if not SHEET_ID:
        raise RuntimeError("SHEET_ID is not set on the server")
    r = requests.get(f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=xlsx", timeout=40)
    if r.status_code != 200 or "text/html" in r.headers.get("Content-Type", ""):
        raise RuntimeError("Google Sheet not readable. Share it as 'Anyone with the link - Viewer'.")
    wb = load_workbook(io.BytesIO(r.content), read_only=True, data_only=True)
    tabs, skipped = [], []
    for ws in wb.worksheets:
        if ws.sheet_state != "visible":
            continue
        if ws.title.startswith("_"):
            skipped.append(ws.title)
            continue
        rows = []
        for row in ws.iter_rows(values_only=True):
            vals = [cell(c) for c in row]
            while vals and vals[-1] == "":
                vals.pop()
            if vals:
                rows.append(vals)
        tabs.append({"name": ws.title, "rows": rows})
    return {"tabs": tabs, "skipped": skipped, "fetched_at": time.time()}


@app.get("/api/data")
def data():
    with _lock:
        if _cache["data"] and time.time() - _cache["t"] < CACHE_SECONDS:
            return jsonify(_cache["data"])
        try:
            d = fetch_sheet()
            _cache.update(t=time.time(), data=d)
            return jsonify(d)
        except Exception as e:
            if _cache["data"]:      # keep showing the last good copy
                return jsonify({**_cache["data"], "stale": True, "error": "Using cached data: " + str(e)})
            return jsonify(error=str(e)), 502


@app.get("/healthz")
def healthz():
    return "ok"


@app.get("/")
def index():
    return send_from_directory("static", "index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8010")))
