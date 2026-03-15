from sqlalchemy import Column, String, Integer, DateTime, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy import create_engine
import datetime
import os

DB_URL = "sqlite:///./analysis_sessions.db"
engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class SessionMetadata(Base):
    __tablename__ = "session_metadata"
    
    id = Column(String, primary_key=True, index=True) # table_id
    filename = Column(String)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    columns = Column(JSON)
    total_rows = Column(Integer)
    anomalies = relationship("AnomalyRecord", back_populates="session")

class AnomalyRecord(Base):
    __tablename__ = "anomaly_records"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, ForeignKey("session_metadata.id"))
    row_id = Column(Integer)
    data = Column(JSON)
    reason = Column(String)
    status = Column(String, default="pending") # pending, resolved, ignored, deleted
    
    session = relationship("SessionMetadata", back_populates="anomalies")

def init_db():
    Base.metadata.create_all(bind=engine)

init_db()
