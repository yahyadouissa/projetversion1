from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Chemin vers le fichier base de données (créé automatiquement)
DATABASE_URL = "sqlite:///sensor_data.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}  # obligatoire pour SQLite + Flask
)

SessionLocal = sessionmaker(bind=engine)

class Base(DeclarativeBase):
    pass