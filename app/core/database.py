from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.engine import URL

from app.core.config import settings

load_dotenv()

#read environment variables from .env file
if settings.DATABASE_URL:
    DATABASE_URL = settings.DATABASE_URL
else:
    DATABASE_URL = URL.create(
        drivername="postgresql+psycopg",
        username=settings.DB_USER,
        password=settings.DB_PASSWORD,
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        database=settings.DB_NAME,
    )

#build the SQLAlchemy engine
engine = create_engine(DATABASE_URL, echo=False)

#create a database session
SessionLocal = sessionmaker(autocommit=False, 
    autoflush=False, 
    bind=engine
)

#create a base class for declarative models
class Base(DeclarativeBase):
    pass

#dependency for database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()