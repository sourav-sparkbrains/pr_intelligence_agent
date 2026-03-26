from pydantic import BaseModel
from typing import Optional

class JiraVerificationResult(BaseModel):
    ticket_id: str
    ticket_summary: str
    code_matches_ticket: bool
    mismatch_details: Optional[str]