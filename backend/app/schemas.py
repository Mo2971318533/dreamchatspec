from typing import List, Optional

from pydantic import BaseModel


class RegisterRequest(BaseModel):
    username: str
    password: str
    email: str


class LoginRequest(BaseModel):
    account: str
    password: str


class ZodiacRequest(BaseModel):
    birth_date: str
    birth_time: Optional[str] = None
    birth_place: Optional[str] = None
    gender: Optional[str] = None
    love_status: Optional[str] = None
    job: Optional[str] = None
    focus_points: List[str]


class DreamRequest(BaseModel):
    dream_content: str
    dream_time: str
    gender: str
    age_range: str
    job: str
    recent_state: List[str]
    focus_points: List[str]
