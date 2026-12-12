from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False, default="User")
    email = Column(String, unique=True, nullable=False, index=True)
    phone = Column(String, nullable=False, default="")
    password_hash = Column(String, nullable=False, default="")
    reset_code = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, default="default-user", index=True)
    filename = Column(String, nullable=False)
    size = Column(Integer, nullable=False)
    status = Column(String, nullable=False, default="uploaded")
    encrypted = Column(Boolean, default=False)
    uploaded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(String, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String, nullable=False, default="default-user", index=True)
    date = Column(String, nullable=False, index=True)
    narration = Column(Text, nullable=False)
    entity = Column(String, nullable=True, index=True)
    debit = Column(Float, default=0.0)
    credit = Column(Float, default=0.0)
    balance = Column(Float, default=0.0)
    source_file = Column(String, nullable=False)
    page = Column(Integer, nullable=False)
    uncertain = Column(Boolean, default=False)


class Entity(Base):
    __tablename__ = "entities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    normalized_name = Column(String, nullable=False, unique=True, index=True)
    aliases = Column(Text, nullable=True)
    confidence = Column(Float, default=1.0)
