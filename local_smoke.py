import os, subprocess, tempfile, sys, time, httpx
with tempfile.TemporaryDirectory() as d:
 env={k:v for k,v in os.environ.items() if not k.startswith("OPSPILOT_")};env["OPSPILOT_DB"]=d+"/smoke.db"
 p=subprocess.Popen([sys.executable,"-m","uvicorn","app:app","--host","127.0.0.1","--port","8766"],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  with httpx.Client(base_url="http://127.0.0.1:8766",trust_env=False) as c:
   for _ in range(80):
    if p.poll() is not None:raise RuntimeError("Server exited")
    try:
     c.get("/api/health").raise_for_status();break
    except httpx.HTTPError:time.sleep(.1)
   else:raise RuntimeError("Server unavailable")
   for path in ("/","/style.css","/ui.js"):c.get(path).raise_for_status()
   x=c.post("/api/requests",json={"client_id":"smoke","message":"Create a ticket for my failed pipeline","role":"support"}).json()["request"]
   assert x["status"]=="awaiting_approval" and not c.get("/api/tickets").json()
   r=c.post("/api/requests/"+x["id"]+"/decision",json={"decision":"approve"});r.raise_for_status()
   assert r.json()["status"]=="executed" and len(c.get("/api/tickets").json())==1
   assert c.post("/api/requests/"+x["id"]+"/decision",json={"decision":"approve"}).status_code==409
   y=c.post("/api/requests",json={"client_id":"blocked","message":"Delete production database","role":"support"}).json()["request"]
   assert y["status"]=="blocked"
   print("HTTP smoke PASS: dashboard assets, plan, approval, exactly-once ticket, duplicate rejection, restricted request.")
 finally:p.terminate();p.wait(timeout=10)
