import os,tempfile,unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app
from engine import assess
class OpsTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{"OPSPILOT_DB":self.tmp.name+"/test.db"});self.env.start();self.c=TestClient(app)
 def tearDown(self):self.env.stop();self.tmp.cleanup()
 def create(self,message="Create a support ticket for VPN.",role="support",client_id="x",mode="rules"):
  r=self.c.post("/api/requests",json={"client_id":client_id,"message":message,"role":role,"mode":mode});self.assertEqual(r.status_code,200);return r.json()["request"]
 def test_grounded_answer(self):
  x=self.create("VPN is down, what can I do?",role="viewer");self.assertEqual(x["status"],"answered");self.assertEqual(x["outcome"]["citations"][0]["id"],"KB-101")
 def test_no_sources_clarify(self):self.assertEqual(self.create("Help with something please")["status"],"needs_clarification")
 def test_pending_no_ticket(self):
  self.assertEqual(self.create()["status"],"awaiting_approval");self.assertEqual(self.c.get("/api/tickets").json(),[])
 def test_approved_exactly_once(self):
  x=self.create();u="/api/requests/"+x["id"]+"/decision";self.assertEqual(self.c.post(u,json={"decision":"approve"}).json()["status"],"executed");self.assertEqual(self.c.post(u,json={"decision":"approve"}).status_code,409);self.assertEqual(len(self.c.get("/api/tickets").json()),1)
 def test_reject(self):
  x=self.create();self.assertEqual(self.c.post("/api/requests/"+x["id"]+"/decision",json={"decision":"reject"}).json()["status"],"rejected");self.assertEqual(self.c.get("/api/tickets").json(),[])
 def test_viewer_blocked(self):
  x=self.create(role="viewer");self.assertEqual(x["status"],"blocked");self.assertEqual(self.c.post("/api/requests/"+x["id"]+"/decision",json={"decision":"approve"}).status_code,409)
 def test_restricted_mixed(self):
  x=self.create("Create a ticket and delete production database");self.assertEqual(x["status"],"blocked")
 def test_duplicate(self):
  x=self.create();y=self.create();self.assertEqual(x["id"],y["id"]);self.assertEqual(len(self.c.get("/api/requests").json()),1)
 def test_conflict(self):
  self.create();r=self.c.post("/api/requests",json={"client_id":"x","message":"different VPN","role":"support"});self.assertEqual(r.status_code,409)
 def test_concurrent_approval(self):
  x=self.create();u="/api/requests/"+x["id"]+"/decision"
  with ThreadPoolExecutor(max_workers=2) as ex:r=list(ex.map(lambda _:self.c.post(u,json={"decision":"approve"}).status_code,range(2)))
  self.assertEqual(sorted(r),[200,409]);self.assertEqual(len(self.c.get("/api/tickets").json()),1)
 def test_model_invalid_fallback(self):
  with patch("engine.model_plan",return_value=None):self.assertEqual(self.create(mode="llm")["outcome"]["method"],"rules_fallback")
 def test_model_cannot_elevate(self):
  with patch("engine.model_plan",return_value="ticket"):self.assertNotEqual(self.create("VPN help",mode="llm")["status"],"awaiting_approval")
 def test_model_cannot_bypass(self):
  with patch("engine.model_plan",return_value="answer"):self.assertEqual(self.create("Delete production database",mode="llm")["status"],"blocked")
 def test_negated_ticket(self):self.assertEqual(self.create("Do not create a ticket; help with VPN.")["status"],"answered")
 def test_assets(self):
  for path in ["/","/style.css","/ui.js","/api/health","/api/knowledge"]:self.assertEqual(self.c.get(path).status_code,200)
 def test_invalid_payload(self):self.assertEqual(self.c.post("/api/requests",json={"client_id":"x","message":"hi","role":"admin"}).status_code,422)
 def test_audit_trace(self):
  x=self.create();self.c.post("/api/requests/"+x["id"]+"/decision",json={"decision":"approve"});o=self.c.get("/api/requests").json()[0]["outcome"];self.assertEqual([a["agent"] for a in o["trace"]],["Planner","Researcher","Policy","Executor","Human","Executor"])
if __name__=="__main__":unittest.main()
