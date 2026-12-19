"""Run locally to authorize the single-user Google account."""
import os
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES=[
 "https://www.googleapis.com/auth/spreadsheets.readonly",
 "https://www.googleapis.com/auth/gmail.readonly",
 "https://www.googleapis.com/auth/gmail.compose",
 "https://www.googleapis.com/auth/calendar.freebusy",
 "https://www.googleapis.com/auth/calendar.events",
]
if __name__=="__main__":
    flow=InstalledAppFlow.from_client_secrets_file(os.environ["GOOGLE_CLIENT_FILE"],SCOPES)
    credentials=flow.run_local_server(port=0)
    path=os.environ["GOOGLE_TOKEN_FILE"]
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,"w") as f: f.write(credentials.to_json())