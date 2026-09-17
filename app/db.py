from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from pgvector.psycopg import register_vector
from sqlalchemy import event
from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)

@event.listens_for(engine, "connect")
def connect(dbapi_connection, _):
    register_vector(dbapi_connection)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def init_db():
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    from app import models
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
