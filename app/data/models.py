from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any

Base = declarative_base()

# SQLAlchemy模型
class Order(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True)
    order_number = Column(String(50), unique=True, index=True)
    customer_id = Column(Integer, index=True)
    status = Column(String(20), index=True)
    total_amount = Column(Float)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(200), index=True)
    category = Column(String(50), index=True)
    price = Column(Float)
    description = Column(Text)
    stock = Column(Integer)
    is_active = Column(Boolean, default=True)

class FAQ(Base):
    __tablename__ = "faqs"
    
    id = Column(Integer, primary_key=True)
    question = Column(Text, index=True)
    answer = Column(Text)
    category = Column(String(50), index=True)
    priority = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

class ChatLog(Base):
    __tablename__ = "chat_logs"
    
    id = Column(Integer, primary_key=True)
    session_id = Column(String(100), index=True)
    user_query = Column(Text)
    bot_response = Column(Text)
    intent = Column(String(50))
    retrieval_method = Column(String(20))  # exact, vector
    response_time = Column(Float)
    satisfaction_score = Column(Float, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

# Pydantic模型
class ChatRequest(BaseModel):
    query: str
    session_id: Optional[str] = None
    context: Optional[Dict[str, Any]] = None

class ChatResponse(BaseModel):
    response: str
    session_id: str
    intent: Optional[str] = None
    confidence: float
    retrieval_method: str
    sources: List[Dict[str, Any]] = []
    response_time: float

class Document(BaseModel):
    content: str
    metadata: Dict[str, Any] = {}
    score: Optional[float] = None

class OrderInfo(BaseModel):
    order_number: str
    status: str
    total_amount: float
    created_at: datetime

class ProductInfo(BaseModel):
    name: str
    category: str
    price: float
    description: str
    stock: int