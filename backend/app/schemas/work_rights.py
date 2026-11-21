from typing import List, Optional
from datetime import date
from pydantic import BaseModel

class WorkShiftIn(BaseModel):
    employer_label: str
    shift_date: date
    hours: float

class WorkShiftOut(WorkShiftIn):
    id: str
    user_id: str

    class Config:
        from_attributes = True

class WorkRightsProfileUpdate(BaseModel):
    visa_subclass: Optional[str] = None
    stream: Optional[str] = None
    verification_state: Optional[str] = None
    course_in_session: Optional[bool] = None

class WorkRightsProfileOut(BaseModel):
    id: str
    user_id: str
    visa_subclass: str
    visa_name: str
    stream: Optional[str] = None
    condition_codes: List[str] = []
    fortnight_hour_limit: int = 48
    course_in_session: bool = True
    verification_state: str

    class Config:
        from_attributes = True
