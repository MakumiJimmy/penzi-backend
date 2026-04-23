from sqlalchemy import Column, Integer, String, Text, DateTime, CheckConstraint
from sqlalchemy.sql import func
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    phone_number = Column(String(15), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String(10), nullable=False)
    county = Column(String(50), nullable=False)
    town = Column(String(50), nullable=False)
    level_of_education = Column(String(50))
    profession = Column(String(50))
    marital_status = Column(String(20))
    religion = Column(String(30))
    ethnicity = Column(String(30))
    self_description = Column(Text)
    created_at = Column(DateTime, server_default=func.now())


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    sender_phone = Column(String(15), nullable=False)
    receiver_phone = Column(String(15), nullable=False)
    message_content = Column(Text, nullable=False)
    message_type = Column(String(30), nullable=False)
    direction = Column(String(10), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
