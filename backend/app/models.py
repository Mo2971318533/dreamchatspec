from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(20), nullable=False, unique=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    token_version = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=datetime.now)


class ConstellationRecord(Base):
    __tablename__ = "constellation_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    birth_date = Column(String(10), nullable=False)
    birth_time = Column(String(5), nullable=True)
    birth_place = Column(String(100), nullable=True)
    gender = Column(String(10), nullable=True)
    love_status = Column(String(20), nullable=True)
    job = Column(String(100), nullable=True)
    focus_points = Column(Text, nullable=False)
    zodiac_sign = Column(String(20), nullable=False)
    result = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now, index=True)


class DreamRecord(Base):
    __tablename__ = "dream_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    dream_content = Column(Text, nullable=False)
    dream_time = Column(String(20), nullable=False)
    gender = Column(String(10), nullable=False)
    age_range = Column(String(10), nullable=False)
    job = Column(String(100), nullable=False)
    recent_state = Column(Text, nullable=False)
    focus_points = Column(Text, nullable=False)
    result = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now, index=True)


class LoginAttempt(Base):
    __tablename__ = "login_attempts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    account = Column(String(255), nullable=False, unique=True, index=True)
    fail_count = Column(Integer, nullable=False, default=0)
    locked_until = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.now)
