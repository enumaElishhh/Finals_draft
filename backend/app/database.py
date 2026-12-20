# DATABASE
# Sets up the SQLite database (one file: alawabalo.db) using SQLModel.

from pathlib import Path

from sqlmodel import SQLModel, Session, create_engine

DB_FILE = Path(__file__).resolve().parent.parent / "alawabalo.db"
engine = create_engine(f"sqlite:///{DB_FILE}", connect_args={"check_same_thread": False})


def create_db_and_tables():
    # Makes the tables if they are not there yet.
    SQLModel.metadata.create_all(engine)


def get_session():
    # Gives each request its own database session, then closes it.
    with Session(engine) as session:
        yield session
