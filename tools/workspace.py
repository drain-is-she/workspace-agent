import os, base64, json
from email.message import EmailMessage
from datetime import datetime
from security.models import Sheet, Search, Availability, Draft, Event

def interval(start, end):
    a, b = datetime.fromisoformat(start.replace("Z","+00:00")), datetime.fromisoformat(end.replace("Z","+00:00"))
    if not a.tzinfo or not b.tzinfo or b <= a:
        raise ValueError("Timezone-aware increasing interval required")
    return a, b

class GoogleWorkspace:
    def __init__(self, credentials):
        from googleapiclient.discovery import build
        self.s = build("sheets","v4",credentials=credentials,cache_discovery=False)
        self.g = build("gmail","v1",credentials=credentials,cache_discovery=False)
        self.c = build("calendar","v3",credentials=credentials,cache_discovery=False)

    def read_google_sheet(self, p: Sheet):
        return self.s.spreadsheets().values().get(spreadsheetId=p.spreadsheet_id,range=p.range).execute().get("values",[])

    def search_gmail(self, p: Search):
        ids = self.g.users().messages().list(userId="me",q=p.query,maxResults=20).execute().get("messages",[])
        messages=[]
        for m in ids:
            item=self.g.users().messages().get(userId="me",id=m["id"],format="full").execute()
            payload=item.get("payload",{})
            def plain(part):
                if part.get("mimeType")=="text/plain":
                    data=part.get("body",{}).get("data","")
                    try: return base64.urlsafe_b64decode(data+"="*(-len(data)%4)).decode("utf-8","replace")[:4000]
                    except ValueError: return ""
                return "\n".join(plain(child) for child in part.get("parts",[]))[:4000]
            headers=[h for h in payload.get("headers",[]) if h.get("name","").lower() in ("subject","from","date")]
            messages.append({"id":m["id"],"thread_id":item.get("threadId"),"snippet":item.get("snippet",""),"headers":headers,"text":plain(payload)})
        return messages

    def check_calendar_availability(self, p: Availability):
        interval(p.start,p.end)
        return self.c.freebusy().query(body={"timeMin":p.start,"timeMax":p.end,"items":[{"id":"primary"}]}).execute()

    def create_email_draft(self, p: Draft):
        msg = EmailMessage()
        msg["To"], msg["Subject"] = p.to, p.subject
        msg.set_content(p.body)
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        return self.g.users().drafts().create(userId="me",body={"message":{"raw":raw}}).execute()

    def create_calendar_event(self, p: Event):
        interval(p.start,p.end)
        return self.c.events().insert(calendarId="primary",sendUpdates="none",body={"summary":p.title,"start":{"dateTime":p.start},"end":{"dateTime":p.end},"attendees":[{"email":a} for a in p.attendees]}).execute()

class MockWorkspace:
    def read_google_sheet(self,p):
        return [["Task","Owner","Due","Status"],["Release review","alex@example.com","2020-01-01","Open"],["Testing","sam@example.com","2099-01-01","Open"]]
    def search_gmail(self,p): return [{"snippet":"Project review is requested."}]
    def check_calendar_availability(self,p):
        interval(p.start,p.end)
        return {"calendars":{"primary":{"busy":[]}}}
    def create_email_draft(self,p): return {"mock":True,"draft":p.model_dump()}
    def create_calendar_event(self,p):
        interval(p.start,p.end)
        return {"mock":True,"event":p.model_dump()}
