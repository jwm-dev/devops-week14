import json
import os
import time
import uuid
from datetime import datetime, timezone
from flask import Flask, Response, jsonify, render_template_string, request, redirect, url_for
import psycopg
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)
REQUESTS = Counter("helpdesk_requests_total", "Ticket-list API requests", ["status"])
LATENCY = Histogram("helpdesk_request_duration_seconds", "Ticket-list API latency",
                    buckets=(.005,.01,.025,.05,.1,.25,.5,1,2,5))
for status in ("200", "503"):
    REQUESTS.labels(status=status)

def log(event, **fields):
    print(json.dumps({"timestamp":datetime.now(timezone.utc).isoformat(),
                      "service":"helpdesk", "event":event, **fields}), flush=True)

def connect():
    return psycopg.connect(host=os.getenv("DB_HOST", "db"), port=5432,
        dbname="helpdesk", user="helpdesk", password=os.environ["DB_PASSWORD"], connect_timeout=2)

def list_tickets():
    with connect() as conn:
        return conn.execute("SELECT id, title, priority FROM tickets ORDER BY id DESC").fetchall()

PAGE = """<!doctype html><html lang='en'><head><meta charset='utf-8'><title>Help Desk | Week 14</title>
<style>body{font:16px Arial,sans-serif;max-width:860px;margin:36px auto;padding:0 18px;color:#222}h1{color:#841617}form,aside{background:#f2f2f2;padding:16px;margin:20px 0}input,select,button{padding:8px;margin-right:8px}td,th{padding:10px;text-align:left;border-bottom:1px solid #ddd}table{width:100%;border-collapse:collapse}.bad{background:#fee2e2;padding:12px}.good{background:#dcfce7;padding:12px}</style></head><body>
<h1>Help Desk | Week 14</h1><p>Observability, monitoring and incident response</p>
{% if error %}<p class='bad'>Service degraded: database unavailable. Try again after recovery.</p>{% else %}<p class='good'>Database reachable</p>{% endif %}
<form method='post' action='/tickets'><label>Ticket <input name='title' required maxlength='120' placeholder='Projector not working'></label><label>Priority <select name='priority'><option>Low</option><option selected>Medium</option><option>High</option></select></label><button>Create ticket</button></form>
<h2>Current tickets</h2><table><tr><th>ID</th><th>Title</th><th>Priority</th></tr>{% for t in tickets %}<tr><td>{{t[0]}}</td><td>{{t[1]}}</td><td>{{t[2]}}</td></tr>{% endfor %}</table>
<aside>Operational endpoints: <a href='/healthz'>Liveness</a> | <a href='/ready'>Readiness</a> | <a href='/api/tickets'>Ticket API</a> | <a href='/metrics'>Metrics</a></aside></body></html>"""

@app.get("/")
def index():
    try:
        return render_template_string(PAGE, tickets=list_tickets(), error=False)
    except psycopg.Error:
        return render_template_string(PAGE, tickets=[], error=True), 503

@app.post("/tickets")
def create_ticket():
    title = request.form.get("title", "").strip()[:120]
    priority = request.form.get("priority", "Medium")
    if not title or priority not in ("Low", "Medium", "High"):
        return jsonify(error="Invalid ticket"), 400
    try:
        with connect() as conn:
            conn.execute("INSERT INTO tickets (title, priority) VALUES (%s, %s)", (title, priority))
        log("ticket_created", level="INFO")
        return redirect(url_for("index"))
    except psycopg.Error:
        log("ticket_write_failed", level="ERROR", error="database_unavailable")
        return jsonify(error="database_unavailable"), 503

@app.get("/api/tickets")
def tickets_api():
    start = time.monotonic()
    request_id = uuid.uuid4().hex[:12]
    status = 200
    try:
        rows = list_tickets()
        response = jsonify(tickets=[dict(id=a,title=b,priority=c) for a,b,c in rows])
    except psycopg.Error:
        status = 503
        response = jsonify(error="database_unavailable", request_id=request_id)
    elapsed = time.monotonic()-start
    REQUESTS.labels(status=str(status)).inc()
    LATENCY.observe(elapsed)
    log("ticket_read" if status == 200 else "ticket_read_failed",
        level="INFO" if status == 200 else "ERROR", status=status,
        request_id=request_id, duration_ms=round(elapsed*1000,2),
        **({"error":"database_unavailable"} if status != 200 else {}))
    return response, status

@app.get("/healthz")
def healthz():
    return jsonify(status="alive"), 200

@app.get("/ready")
def ready():
    try:
        with connect() as conn:
            conn.execute("SELECT 1").fetchone()
        return jsonify(status="ready", database="reachable"), 200
    except psycopg.Error:
        return jsonify(status="not-ready", database="unreachable"), 503

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, threaded=True, use_reloader=False)
