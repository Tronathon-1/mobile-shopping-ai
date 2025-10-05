from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
import uvicorn
import os
from dotenv import load_dotenv

from database import get_db, init_db, seed_database, Phone, Conversation, Message
from langchain_agent import MobileChatAgent

# Load environment variables
load_dotenv()

# DB Setup
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Initializing database...")
    init_db()
    print("Seeding database...")
    seed_database()
    print("Application startup complete!")
    yield
    # Shutdown
    print("Application shutdown")

app = FastAPI(
    title="Mobile Shopping Chat Agent API",
    version="2.0.0",
    description="AI-powered mobile phone shopping assistant with LangChain/LangGraph",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize chat agent
chat_agent = MobileChatAgent()

# Pydantic models
class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = "default"

class ChatResponse(BaseModel):
    text: str
    type: str
    phones: Optional[List[dict]] = None
    session_id: str

class PhoneResponse(BaseModel):
    id: int
    brand: str
    model: str
    price: int
    ram: str
    storage: str
    camera: str
    battery: str
    os: str
    display: str
    processor: str
    rating: float
    features: List[str]
    description: Optional[str] = None
    in_stock: bool

# API Endpoints
@app.get("/")
async def root():
    return {
        "message": "Mobile Shopping Chat Agent API with LangChain/LangGraph",
        "version": "2.0.0",
        "status": "running",
        "features": [
            "LangChain-powered conversational AI",
            "LangGraph state management",
            "PostgreSQL database",
            "Advanced intent classification",
            "Semantic search capabilities"
        ]
    }

@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint"""
    try:
        # Check database connection
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
        
        # Check if tables exist
        phone_count = db.query(Phone).count()
        
        return {
            "status": "healthy",
            "database": "connected",
            "phones_in_db": phone_count,
            "llm_configured": bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")),
            "llm_provider": "Google Gemini (Free Tier)"
        }
    except Exception as e:
        import traceback
        print(f"Health check error: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")

@app.get("/phones", response_model=List[PhoneResponse])
async def get_all_phones(
    skip: int = 0,
    limit: int = 20,
    min_price: Optional[int] = None,
    max_price: Optional[int] = None,
    brand: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get all phones with optional filtering"""
    query = db.query(Phone).filter(Phone.in_stock == True)
    
    if min_price:
        query = query.filter(Phone.price >= min_price)
    if max_price:
        query = query.filter(Phone.price <= max_price)
    if brand:
        query = query.filter(Phone.brand.ilike(f"%{brand}%"))
    
    phones = query.offset(skip).limit(limit).all()
    return phones

@app.get("/phones/{phone_id}", response_model=PhoneResponse)
async def get_phone_by_id(phone_id: int, db: Session = Depends(get_db)):
    """Get specific phone by ID"""
    phone = db.query(Phone).filter(Phone.id == phone_id).first()
    if not phone:
        raise HTTPException(status_code=404, detail="Phone not found")
    return phone

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(message: ChatMessage, db: Session = Depends(get_db)):
    """
    Main chat endpoint using LangChain/LangGraph
    
    Examples:
    - "Best camera phone under ₹30,000?"
    - "Compare Pixel 8a vs OnePlus 12R"
    - "Explain OIS vs EIS"
    - "Gaming phone with good battery"
    """
    try:
        if not message.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # Process query with LangChain agent
        response = await chat_agent.process_query(
            user_query=message.message,
            session_id=message.session_id,
            db=db
        )
        
        return ChatResponse(**response)
    
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )

@app.get("/conversation/{session_id}")
async def get_conversation(session_id: str, db: Session = Depends(get_db)):
    """Get conversation history for a session"""
    conversation = db.query(Conversation).filter(
        Conversation.session_id == session_id
    ).first()
    
    if not conversation:
        return {"messages": [], "session_id": session_id}
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation.id
    ).order_by(Message.created_at).all()
    
    return {
        "session_id": session_id,
        "messages": [
            {
                "role": msg.role,
                "content": msg.content,
                "created_at": msg.created_at.isoformat(),
                "meta_data": msg.meta_data
            }
            for msg in messages
        ]
    }

@app.delete("/conversation/{session_id}")
async def clear_conversation(session_id: str, db: Session = Depends(get_db)):

    """Clear conversation history for a session"""

    conversation = db.query(Conversation).filter(
        Conversation.session_id == session_id
    ).first()
    
    if conversation:
        db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).delete()
        db.delete(conversation)
        db.commit()
    
    return {"message": "Conversation cleared", "session_id": session_id}

@app.get("/brands")
async def get_brands(db: Session = Depends(get_db)):
    """Get all available phone brands"""
    from sqlalchemy import distinct
    brands = db.query(distinct(Phone.brand)).all()
    return {"brands": [brand[0] for brand in brands]}

@app.get("/price-range")
async def get_price_range(db: Session = Depends(get_db)):
    """Get min and max prices in database"""
    from sqlalchemy import func
    result = db.query(
        func.min(Phone.price).label('min_price'),
        func.max(Phone.price).label('max_price')
    ).first()
    
    return {
        "min_price": result.min_price,
        "max_price": result.max_price
    }

@app.post("/phones/search")
async def search_phones(
    query: str,
    budget: Optional[int] = None,
    brands: Optional[List[str]] = None,
    features: Optional[List[str]] = None,
    db: Session = Depends(get_db)
):
    """
    Advanced phone search with multiple filters
    """
    phone_query = db.query(Phone).filter(Phone.in_stock == True)
    
    if budget:
        phone_query = phone_query.filter(Phone.price <= budget)
    
    if brands:
        from sqlalchemy import or_
        brand_filters = [Phone.brand.ilike(f"%{brand}%") for brand in brands]
        phone_query = phone_query.filter(or_(*brand_filters))
    
    # Text search in model, brand, or description
    if query:
        search_term = f"%{query}%"
        phone_query = phone_query.filter(
            or_(
                Phone.brand.ilike(search_term),
                Phone.model.ilike(search_term),
                Phone.description.ilike(search_term)
            )
        )
    
    phones = phone_query.order_by(Phone.rating.desc()).limit(10).all()
    
    return {
        "query": query,
        "count": len(phones),
        "phones": [phone.to_dict() for phone in phones]
    }

@app.get("/stats")
async def get_statistics(db: Session = Depends(get_db)):
    """Get database statistics"""
    from sqlalchemy import func
    
    total_phones = db.query(func.count(Phone.id)).scalar()
    total_conversations = db.query(func.count(Conversation.id)).scalar()
    total_messages = db.query(func.count(Message.id)).scalar()
    
    avg_price = db.query(func.avg(Phone.price)).scalar()
    avg_rating = db.query(func.avg(Phone.rating)).scalar()
    
    return {
        "total_phones": total_phones,
        "total_conversations": total_conversations,
        "total_messages": total_messages,
        "average_price": round(avg_price, 2) if avg_price else 0,
        "average_rating": round(avg_rating, 2) if avg_rating else 0
    }

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return {
        "error": exc.detail,
        "status_code": exc.status_code
    }

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return {
        "error": "Internal server error",
        "detail": str(exc),
        "status_code": 500
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )