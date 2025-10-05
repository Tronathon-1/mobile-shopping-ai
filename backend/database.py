from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, JSON, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# Create engine
engine = create_engine(DATABASE_URL, echo=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Models
class Phone(Base):
    __tablename__ = "phones"
    
    id = Column(Integer, primary_key=True, index=True)
    brand = Column(String(100), nullable=False, index=True)
    model = Column(String(200), nullable=False, index=True)
    price = Column(Integer, nullable=False, index=True)
    ram = Column(String(50))
    storage = Column(String(50))
    camera = Column(String(200))
    battery = Column(String(50))
    os = Column(String(100))
    display = Column(String(200))
    processor = Column(String(200))
    rating = Column(Float, default=0.0)
    features = Column(JSON)  # Store as JSON array
    description = Column(Text)
    image_url = Column(String(500))
    in_stock = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    reviews = relationship("Review", back_populates="phone", cascade="all, delete-orphan")
    specifications = relationship("PhoneSpecification", back_populates="phone", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "brand": self.brand,
            "model": self.model,
            "price": self.price,
            "ram": self.ram,
            "storage": self.storage,
            "camera": self.camera,
            "battery": self.battery,
            "os": self.os,
            "display": self.display,
            "processor": self.processor,
            "rating": self.rating,
            "features": self.features or [],
            "description": self.description,
            "image_url": self.image_url,
            "in_stock": self.in_stock
        }


class PhoneSpecification(Base):
    __tablename__ = "phone_specifications"
    
    id = Column(Integer, primary_key=True, index=True)
    phone_id = Column(Integer, ForeignKey("phones.id"), nullable=False)
    spec_name = Column(String(100), nullable=False)
    spec_value = Column(String(500), nullable=False)
    
    phone = relationship("Phone", back_populates="specifications")


class Review(Base):
    __tablename__ = "reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    phone_id = Column(Integer, ForeignKey("phones.id"), nullable=False)
    user_name = Column(String(100))
    rating = Column(Float, nullable=False)
    review_text = Column(Text)
    helpful_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    phone = relationship("Phone", back_populates="reviews")


class Conversation(Base):
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(255), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    role = Column(String(50), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    meta_data = Column(JSON)  # Store intent, phones shown, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    
    conversation = relationship("Conversation", back_populates="messages")


# Database utilities
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database with tables"""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")


def seed_database():
    """Seed database with sample phone data"""
    db = SessionLocal()
    
    # Check if data already exists
    if db.query(Phone).count() > 0:
        print("Database already has data. Skipping seed.")
        db.close()
        return
    
    phones_data = [
        Phone(
            brand="Samsung",
            model="Galaxy S24",
            price=79999,
            ram="8GB",
            storage="128GB",
            camera="50MP + 12MP + 10MP",
            battery="4000mAh",
            os="Android 14",
            display="6.2\" Dynamic AMOLED",
            processor="Exynos 2400",
            rating=4.5,
            features=["5G", "Wireless Charging", "IP68", "OIS"],
            description="Premium flagship with excellent camera and performance",
            in_stock=True
        ),
        Phone(
            brand="OnePlus",
            model="12R",
            price=39999,
            ram="8GB",
            storage="128GB",
            camera="50MP + 8MP + 2MP",
            battery="5400mAh",
            os="OxygenOS 14",
            display="6.78\" LTPO4 AMOLED",
            processor="Snapdragon 8 Gen 2",
            rating=4.3,
            features=["5G", "100W Fast Charging", "Alert Slider"],
            description="Best value flagship with incredible battery life",
            in_stock=True
        ),
        Phone(
            brand="Google",
            model="Pixel 8a",
            price=52999,
            ram="8GB",
            storage="128GB",
            camera="64MP + 13MP",
            battery="4492mAh",
            os="Android 14",
            display="6.1\" OLED",
            processor="Google Tensor G3",
            rating=4.4,
            features=["5G", "Wireless Charging", "IP67", "AI Features"],
            description="Best camera phone with Google AI magic",
            in_stock=True
        ),
        Phone(
            brand="Xiaomi",
            model="Redmi Note 13 Pro",
            price=24999,
            ram="8GB",
            storage="128GB",
            camera="200MP + 8MP + 2MP",
            battery="5100mAh",
            os="MIUI 14",
            display="6.67\" AMOLED",
            processor="Snapdragon 7s Gen 2",
            rating=4.2,
            features=["5G", "67W Fast Charging", "IP54"],
            description="Budget king with amazing 200MP camera",
            in_stock=True
        ),
        Phone(
            brand="Apple",
            model="iPhone 15",
            price=79900,
            ram="6GB",
            storage="128GB",
            camera="48MP + 12MP",
            battery="3349mAh",
            os="iOS 17",
            display="6.1\" Super Retina XDR",
            processor="A16 Bionic",
            rating=4.6,
            features=["5G", "Wireless Charging", "IP68", "Dynamic Island"],
            description="Premium iOS experience with Dynamic Island",
            in_stock=True
        ),
        Phone(
            brand="Realme",
            model="GT 6T",
            price=32999,
            ram="8GB",
            storage="256GB",
            camera="50MP + 8MP",
            battery="5500mAh",
            os="Realme UI 5.0",
            display="6.78\" LTPO AMOLED",
            processor="Snapdragon 7+ Gen 3",
            rating=4.1,
            features=["5G", "120W Fast Charging", "GT Mode"],
            description="Gaming beast with 120W charging",
            in_stock=True
        ),
        Phone(
            brand="Samsung",
            model="Galaxy A54",
            price=38999,
            ram="8GB",
            storage="128GB",
            camera="50MP + 12MP + 5MP",
            battery="5000mAh",
            os="Android 13",
            display="6.4\" Super AMOLED",
            processor="Exynos 1380",
            rating=4.3,
            features=["5G", "IP67", "OIS"],
            description="Mid-range champion with flagship features",
            in_stock=True
        ),
        Phone(
            brand="Motorola",
            model="Edge 40",
            price=29999,
            ram="8GB",
            storage="256GB",
            camera="50MP + 13MP",
            battery="4400mAh",
            os="Android 13",
            display="6.55\" OLED",
            processor="MediaTek Dimensity 8020",
            rating=4.0,
            features=["5G", "68W Fast Charging", "Curved Display"],
            description="Sleek design with clean Android experience",
            in_stock=True
        )
    ]
    
    try:
        db.add_all(phones_data)
        db.commit()
        print(f"Successfully seeded {len(phones_data)} phones!")
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    print("Seeding database...")
    seed_database()
    print("Database setup complete!")