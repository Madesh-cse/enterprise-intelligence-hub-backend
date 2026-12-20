from collections.abc import Generator
from sqlalchemy.orm import Session
from app.core.database import SessionLocal

# It help to create a seperate session for each user request instead of Global session 
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()