from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ChatRequest(BaseModel):
    phone_number: str
    message: str


class ChatResponse(BaseModel):
    reply: str
    message_type: str


class MessageOut(BaseModel):
    id: int
    sender_phone: str
    receiver_phone: str
    message_content: str
    message_type: str
    direction: str
    created_at: datetime

    class Config:
        orm_mode = True

class UserOut(BaseModel):
    id: int
    phone_number: str
    name: str
    age: int
    gender: str
    county: str
    town: str
    level_of_education: Optional[str] = None
    profession: Optional[str] = None
    marital_status: Optional[str] = None
    religion: Optional[str] = None
    ethnicity: Optional[str] = None
    self_description: Optional[str] = None
    created_at: datetime

    class Config:
        orm_mode = True

class AdminStats(BaseModel):
    total_users: int
    total_messages: int
    male_users: int
    female_users: int
