"""Local-only multi-agent assistant with a transactional approval queue."""
import json, os, sqlite3, uuid, hashlib
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from engine import assess, KB

ROOT=Path(__file__).parent
app=FastAPI(title="OpsPilot — Multi-agent IT assistant",version="0.1.0")
def now():return datetime.now(timezone.utc).isoformat()
@contextmanager
def db():
 c=sqlite3.connect(os.getenv("OPSPILOT_DB",str(ROOT/"opspilot.sqlite3")),timeout=15)
 c.row_factory=sqlite3.Row
 c.execute("PRAGMA foreign_keys=ON")
 c.executescript("""
 CREATE TABLE IF NOT EXISTS requests(id TEXT PRIMARY KEY, client_id TEXT UNIQUE NOT NULL, digest TEXT NOT NULL, message TEXT NOT NULL, role TEXT NOT NULL, outcome TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY, request_id TEXT UNIQUE REFERENCES requests(id), summary TEXT NOT NULL, created_at TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS decisions(request_id TEXT PRIMARY KEY REFERENCES requests(id), decision TEXT NOT NULL, created_at TEXT NOT NULL);
 """)
 try:yield c;c.commit()
 except:c.rollback();raise
 finally:c.close()
class Request(BaseModel):
 client_id:str=Field(min_length=1,max_length=100)
 message:str=Field(min_length=3,max_length=2000)
 role:Literal["viewer","support"]="viewer"
 mode:Literal["rules","llm"]="rules"
class Decision(BaseModel):
 decision:Literal["approve","reject"]
def pack(row):
 d=dict(row);d.pop("digest");d["outcome"]=json.loads(d["outcome"]);return d
@app.get("/")
def root():return FileResponse(ROOT/"static/index.html")
@app.get("/style.css")
def css():return FileResponse(ROOT/"static/style.css")
@app.get("/ui.js")
def js():return FileResponse(ROOT/"static/ui.js")
@app.get("/api/health")
def health():return {"status":"ok","model_configured":all(os.getenv(k) for k in ("OPSPILOT_LLM_URL","OPSPILOT_LLM_MODEL","OPSPILOT_LLM_KEY")),"deployment":"local demo; no external actions"}
@app.get("/api/knowledge")
def knowledge():return KB
@app.post("/api/requests")
def create(r:Request):
 if not r.message.strip():raise HTTPException(422,"Empty message")
 digest=hashlib.sha256(r.model_dump_json().encode()).hexdigest()
 with db() as c:
  prior=c.execute("SELECT * FROM requests WHERE client_id=?",(r.client_id,)).fetchone()
  if prior:
   if prior["digest"]!=digest:raise HTTPException(409,"Conflicting request ID")
   return {"duplicate":True,"request":pack(prior)}
 outcome=assess(r.message,r.role,r.mode)
 i=str(uuid.uuid4())
 with db() as c:
  c.execute("BEGIN IMMEDIATE")
  prior=c.execute("SELECT * FROM requests WHERE client_id=?",(r.client_id,)).fetchone()
  if prior:
   if prior["digest"]!=digest:raise HTTPException(409,"Conflicting request ID")
   return {"duplicate":True,"request":pack(prior)}
  c.execute("INSERT INTO requests VALUES(?,?,?,?,?,?,?,?)",(i,r.client_id,digest,r.message,r.role,json.dumps(outcome),outcome["status"],now()))
  return {"duplicate":False,"request":pack(c.execute("SELECT * FROM requests WHERE id=?",(i,)).fetchone())}
@app.get("/api/requests")
def history():
 with db() as c:return [pack(r) for r in c.execute("SELECT * FROM requests ORDER BY created_at DESC")]
@app.post("/api/requests/{i}/decision")
def decision(i:str,d:Decision):
 with db() as c:
  c.execute("BEGIN IMMEDIATE")
  r=c.execute("SELECT * FROM requests WHERE id=?",(i,)).fetchone()
  if not r:raise HTTPException(404,"Request not found")
  if r["status"]!="awaiting_approval" or r["role"]!="support":raise HTTPException(409,"No authorized pending action")
  previous=json.loads(r["outcome"])
  if previous["intent"]!="ticket":raise HTTPException(409,"Tool not authorized")
  c.execute("INSERT INTO decisions VALUES(?,?,?)",(i,d.decision,now()))
  ticket_id=None
  if d.decision=="approve":
   ticket_id="OPS-"+uuid.uuid4().hex[:10].upper()
   c.execute("INSERT INTO tickets VALUES(?,?,?,?)",(ticket_id,i,r["message"],now()))
  status="executed" if ticket_id else "rejected"
  previous["trace"].append({"agent":"Human","action":"review","result":d.decision,"detail":"Local operator decision"})
  previous["trace"].append({"agent":"Executor","action":"ticket.create","result":status,"detail":ticket_id or "No ticket created"})
  previous["status"]=status
  previous["answer"]="Local ticket "+ticket_id+" created after approval." if ticket_id else "The proposed ticket was rejected. No ticket was created."
  c.execute("UPDATE requests SET status=?,outcome=? WHERE id=?",(status,json.dumps(previous),i))
  return {"status":status,"ticket_id":ticket_id}
@app.get("/api/tickets")
def tickets():
 with db() as c:return [dict(r) for r in c.execute("SELECT * FROM tickets ORDER BY created_at DESC")]
