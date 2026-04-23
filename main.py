"""
Penzi Dating Service — FastAPI Backend
"""

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import get_db
from schemas import ChatRequest, ChatResponse, MessageOut, UserOut, AdminStats
from penzi_service import process_message
from models import User, Message

app = FastAPI(
    title="Penzi Dating Service API",
    description="Backend API for the Penzi dating chatbot",
    version="1.0.0",
)

# ✅ Root route (fixes 404 on "/")
@app.get("/")
def root():
    return {
        "message": "Penzi API is running 🚀",
        "docs": "/docs"
    }

# CORS — allow React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:5176",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5176",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ Health check
@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "Penzi Dating Service"}

# ✅ Chat endpoint
@app.post("/api/chat", response_model=list[ChatResponse])
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    if not request.phone_number or not request.message:
        raise HTTPException(status_code=400, detail="phone_number and message are required")

    replies = process_message(db, request.phone_number, request.message)

    return [
        ChatResponse(
            reply=r["reply"],
            message_type=r["message_type"]
        )
        for r in replies
    ]

# ✅ Get all messages for a user
@app.get("/api/messages/{phone_number}", response_model=list[MessageOut])
def get_messages(phone_number: str, db: Session = Depends(get_db)):
    messages = db.query(Message).filter(
        (Message.sender_phone == phone_number) |
        (Message.receiver_phone == phone_number)
    ).order_by(Message.created_at.asc()).all()

    return messages

# ✅ Get notifications
@app.get("/api/notifications/{phone_number}", response_model=list[MessageOut])
def get_notifications(phone_number: str, db: Session = Depends(get_db)):
    messages = db.query(Message).filter(
        Message.receiver_phone == phone_number,
        Message.message_type == "INTEREST_NOTIFICATION",
    ).order_by(Message.created_at.desc()).all()

    return messages

# ✅ Admin stats
@app.get("/api/admin/stats", response_model=AdminStats)
def get_admin_stats(db: Session = Depends(get_db)):
    total_users = db.query(User).count()
    total_messages = db.query(Message).count()
    male_users = db.query(User).filter(User.gender == "Male").count()
    female_users = db.query(User).filter(User.gender == "Female").count()

    return AdminStats(
        total_users=total_users,
        total_messages=total_messages,
        male_users=male_users,
        female_users=female_users
    )

# ✅ Admin users
@app.get("/api/admin/users", response_model=list[UserOut])
def get_all_users(db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return users

# ✅ Admin messages
@app.get("/api/admin/messages", response_model=list[MessageOut])
def get_all_messages(limit: int = 50, db: Session = Depends(get_db)):
    messages = db.query(Message).order_by(
        Message.created_at.desc()
    ).limit(limit).all()

    return messages