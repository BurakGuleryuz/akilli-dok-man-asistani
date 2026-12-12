from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from datetime import datetime, timezone
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    kullanici_adi = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    sifre_hash = Column(String, nullable=False)
    olusturulma_tarihi = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    dokuman_id = Column(String, index=True, nullable=True)  # None ise "ALL" (Tüm Dokümanlar)
    role = Column(String, nullable=False)  # "user" veya "assistant"
    content = Column(Text, nullable=False)
    sources_json = Column(Text, nullable=True)  # Kaynak atıfları JSON formatında
    olusturulma_tarihi = Column(DateTime, default=lambda: datetime.now(timezone.utc))