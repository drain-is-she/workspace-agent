import os, secrets
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.staticfiles import StaticFiles
from pydantic import Field
from security.models import Strict, Action
from security.store import Store
from tools.workspace import GoogleWorkspace, MockWorkspace
from agent.workflow import run_agent

app=FastAPI(title="Workspace Agent")
mode=os.getenv("WORKSPACE_MODE","mock")
db_path=os.getenv("DATABASE_PATH","workspace.db")
store=Store(db_path if mode=="mock" else db_path+".google")
def authenticate(authorization: str | None=Header(default=None)):
    key=os.getenv("APP_API_KEY")
    if mode!="mock" and not key: raise HTTPException(503,"APP_API_KEY required")
    if key and not secrets.compare_digest(authorization or "", "Bearer "+key): raise HTTPException(401,"Unauthorized")
def workspace():
    if mode=="mock": return MockWorkspace()
    if mode!="google": raise ValueError("Unknown mode")
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    path=os.environ["GOOGLE_TOKEN_FILE"]
    creds=Credentials.from_authorized_user_file(path)
    if creds.expired and creds.refresh_token: creds.refresh(Request())
    return GoogleWorkspace(creds)

class Instruction(Strict):
    instruction: str=Field(min_length=1,max_length=5000)
class Decision(Strict):
    approve: bool
class Execute(Strict):
    token: str

def failure(e):
    store.log("error",{"type":type(e).__name__})
    return HTTPException(400,"Operation failed: "+type(e).__name__)

@app.post("/api/run",dependencies=[Depends(authenticate)])
def run(p:Instruction):
    try:
        s=run_agent(p.instruction,workspace())
        ids=[store.add(Action.model_validate(a)) for a in s.get("proposals",[])]
        store.log("run",{"actions":ids,"timeline":s["timeline"]})
        return {"timeline":s["timeline"],"actions":[{"id":i,**a} for i,a in zip(ids,s.get("proposals",[]))],"observations":s.get("observations",{}),"summary":s.get("summary","")}
    except Exception as e: raise failure(e)

@app.post("/api/actions/{id}/decision",dependencies=[Depends(authenticate)])
def decide(id:str,p:Decision):
    try: return {"token":store.decide(id,p.approve)}
    except Exception as e: raise failure(e)

@app.put("/api/actions/{id}",dependencies=[Depends(authenticate)])
def edit(id:str,p:Action):
    try: store.edit(id,p); return {"ok":True}
    except Exception as e: raise failure(e)

@app.post("/api/actions/{id}/execute",dependencies=[Depends(authenticate)])
def execute(id:str,p:Execute):
    try: return store.execute(id,p.token,workspace())
    except Exception as e: raise failure(e)

@app.get("/api/audit",dependencies=[Depends(authenticate)])
def audit(): return store.logs()

if os.path.isdir("frontend/dist"):
    app.mount("/",StaticFiles(directory="frontend/dist",html=True),name="ui")
