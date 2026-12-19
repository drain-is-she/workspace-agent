from unittest.mock import MagicMock
from tools.workspace import GoogleWorkspace
from security.models import Sheet,Search,Availability,Draft,Event

def test_google_adapter_requests():
    g=GoogleWorkspace.__new__(GoogleWorkspace)
    g.s,g.g,g.c=MagicMock(),MagicMock(),MagicMock()
    g.read_google_sheet(Sheet(spreadsheet_id="abc",range="Tasks!A:D"))
    g.s.spreadsheets.return_value.values.return_value.get.assert_called_once_with(spreadsheetId="abc",range="Tasks!A:D")
    g.search_gmail(Search(query="project"))
    g.g.users.return_value.messages.return_value.list.assert_called_once_with(userId="me",q="project",maxResults=20)
    g.check_calendar_availability(Availability(start="2030-01-01T09:00:00Z",end="2030-01-01T10:00:00Z"))
    g.create_email_draft(Draft(to="alex@example.com",subject="Review",body="Hello"))
    g.g.users.return_value.drafts.return_value.create.assert_called_once()
    g.create_calendar_event(Event(title="Review",start="2030-01-01T09:00:00Z",end="2030-01-01T10:00:00Z"))
    g.c.events.return_value.insert.assert_called_once()
