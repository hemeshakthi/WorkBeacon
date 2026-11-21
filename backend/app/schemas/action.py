from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

class ActionCardOut(BaseModel):
    id: str
    priority: int
    category: str
    title: str
    description: str
    target_route: str
    target_id: Optional[str] = None
    reason: str

class TodayActionsOut(BaseModel):
    readiness_state: str
    work_rights_verification: str
    cards: List[ActionCardOut]

class ReminderIn(BaseModel):
    title: str
    description: Optional[str] = None
    due_date: datetime
    related_entity_type: Optional[str] = "contact"
    related_entity_id: Optional[str] = None
    contact_id: Optional[str] = None
    timezone: Optional[str] = "Australia/Sydney"
    channel: Optional[str] = "chrome_alarm"

class ReminderUpdateIn(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    is_completed: Optional[bool] = None
    status: Optional[str] = None # active, completed, dismissed, snoozed
    timezone: Optional[str] = None

class ReminderOut(ReminderIn):
    id: str
    user_id: str
    is_completed: bool
    status: str = "active"
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
