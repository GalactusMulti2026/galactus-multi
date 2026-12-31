from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def migrate_schema():
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    if "users" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("users")}
        if "neon_auth_user_id" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE users ADD COLUMN neon_auth_user_id VARCHAR(255)"))
        indexes = {index["name"] for index in inspect(engine).get_indexes("users")}
        if "ix_users_neon_auth_user_id" not in indexes:
            with engine.begin() as connection:
                connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_neon_auth_user_id ON users (neon_auth_user_id)"))

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
