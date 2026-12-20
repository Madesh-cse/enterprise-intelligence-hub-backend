from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.core.config import settings

# Engine - connectivity to a database
# pool_pre_ping is check the connect alive or not
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
# Session is a unit of work in DB
SessionLocal = sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
# Base model to all inherit model we going to use
class Base(DeclarativeBase):
    pass