import sqlite3, json, hashlib, secrets, time
from security.models import Action, validate_action

class Store:
    def __init__(self,path):
        self.path=path
        with self.db() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS actions(id TEXT PRIMARY KEY, payload TEXT, status TEXT, token TEXT, expires REAL);
            CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, at REAL, event TEXT, detail TEXT);
            """)
    def db(self):
        c=sqlite3.connect(self.path,timeout=15)
        c.row_factory=sqlite3.Row
        return c
    def log(self,event,detail):
        with self.db() as c:
            c.execute("INSERT INTO audit(at,event,detail) VALUES(?,?,?)",(time.time(),event,json.dumps(detail)))
    def add(self,a):
        validate_action(a)
        id=secrets.token_urlsafe(18)
        with self.db() as c:
            c.execute("INSERT INTO actions VALUES(?,?,?,NULL,NULL)",(id,a.model_dump_json(),"pending"))
        self.log("proposed",{"id":id})
        return id
    def get(self,id):
        with self.db() as c: row=c.execute("SELECT * FROM actions WHERE id=?",(id,)).fetchone()
        if not row: raise ValueError("Unknown action")
        return dict(row)
    def decide(self,id,approve):
        token=secrets.token_urlsafe(32) if approve else None
        digest=hashlib.sha256(token.encode()).hexdigest() if token else None
        with self.db() as c:
            n=c.execute("UPDATE actions SET status=?,token=?,expires=? WHERE id=? AND status IN ('pending','approved')",("approved" if approve else "rejected",digest,time.time()+300,id)).rowcount
            if not n: raise ValueError("Action cannot be decided")
        self.log("approved" if approve else "rejected",{"id":id})
        return token
    def execute(self,id,token,workspace):
        digest=hashlib.sha256(token.encode()).hexdigest()
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            r=c.execute("SELECT * FROM actions WHERE id=?",(id,)).fetchone()
            if not r or r["status"]!="approved" or r["token"]!=digest or r["expires"]<time.time():
                raise ValueError("Approval missing, expired or consumed")
            a=Action.model_validate_json(r["payload"])
            params=validate_action(a)
            c.execute("UPDATE actions SET status='executing',token=NULL WHERE id=?",(id,))
        try:
            from security.models import Draft, Event, Availability
            if a.tool=="create_calendar_event":
                availability=workspace.check_calendar_availability(Availability(start=params["start"],end=params["end"]))
                calendar=availability.get("calendars",{}).get("primary",{})
                if "busy" not in calendar or calendar.get("errors") or calendar["busy"]:
                    raise ValueError("Calendar is unavailable or busy")
            result=getattr(workspace,a.tool)((Draft if a.tool=="create_email_draft" else Event).model_validate(params))
        except Exception:
            with self.db() as c: c.execute("UPDATE actions SET status='failed' WHERE id=?",(id,))
            self.log("failed",{"id":id})
            raise
        with self.db() as c: c.execute("UPDATE actions SET status='completed' WHERE id=?",(id,))
        self.log("completed",{"id":id})
        return result
    def edit(self,id,a):
        validate_action(a)
        with self.db() as c:
            n=c.execute("UPDATE actions SET payload=?,status='pending',token=NULL,expires=NULL WHERE id=? AND status IN ('pending','approved')",(a.model_dump_json(),id)).rowcount
            if not n: raise ValueError("Cannot edit")
        self.log("edited",{"id":id})
    def logs(self):
        with self.db() as c: return [dict(r) for r in c.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 200")]
