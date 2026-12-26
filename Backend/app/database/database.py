from collections.abc import Generator
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings
from app.core.logging_config import get_logger

logger = get_logger(__name__)



class Base(DeclarativeBase):   pass
  
   
def _ensure_sqlite_directory(database_url: str) -> None:

    if database_url.startswith("sqlite:///") and database_url != "sqlite:///:memory:":
        db_path = Path(database_url.removeprefix("sqlite:///"))
        db_path.parent.mkdir(parents=True, exist_ok=True)


def _create_database_engine(database_url: str) -> Engine:
   
    is_sqlite = database_url.startswith("sqlite")
    if is_sqlite:  _ensure_sqlite_directory(database_url)
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine = create_engine(database_url, connect_args=connect_args,echo=False,) 
      
       
    # Turn ON foreign-key enforcement on every new SQLite connection
    if is_sqlite:
        @event.listens_for(engine, "connect")
        def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


#
database_engine = _create_database_engine(settings.DATABASE_URL)

SessionLocal = sessionmaker(
    bind=database_engine,
    autocommit=False,  # explicitly call db.commit() when saving changes
    autoflush=False,   # Avoids surprise automatic SQL flushes mid-query
    class_=Session,
)



def init_db() -> None:
   
    from app.database import models 
    Base.metadata.create_all(bind=database_engine)
    logger.info("Database initialized (%s)", settings.DATABASE_URL)


def get_db() -> Generator[Session, None, None]:
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()