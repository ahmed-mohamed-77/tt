from sqlalchemy import Column, Engine, Integer, String, DateTime, func, create_engine, Uuid, Boolean
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from typing import Dict, List, Optional
from config.config import setting
from enum import Enum
import uuid
    


engine: Engine = create_engine(
    url=setting.sqlalchemy_database_uri, future=True
    )

local_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

def get_db() :
    db = local_session()
    try:
        yield db
    finally:
        db.close()

Base = declarative_base()

class UserDetails(Base):
    __tablename__ = "users"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    first_name = Column(String(25), nullable=False)
    last_name = Column(String(25), nullable=False)
    username = Column(String(25), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    password = Column(String(255), nullable=False)
    age = Column(String(3), nullable=False)  # Could also be Integer
    phone = Column(String(15), nullable=False)
    nationality = Column(String(56), nullable=False)
    state = Column(String(56), nullable=False)
    disabled = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    modified_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return (
            f"UserDetails(\n"
            f"\tid={self.id},\n"
            f"\tfirst_name={self.first_name},\n"
            f"\tlast_name={self.last_name},\n"
            f"\tusername={self.username},\n"
            f"\temail={self.email},\n"
            f"\tpassword={'*' * len(self.password) if self.password else None},\n"
            f"\tage={self.age},\n"
            f"\tphone={self.phone},\n"
            f"\tnationality={self.nationality},\n"
            f"\tstate={self.state},\n"
            f"\tdisabled={self.disabled},\n"
            f"\tcreated_at={self.created_at},\n"
            f"\tmodified_at={self.modified_at}\n"
            f")"
        )
    
Base.metadata.create_all(bind=engine)
