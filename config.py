import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or "dev-only-key"
    # A relative SQLite path is created inside the instance/ folder.
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or "sqlite:///stocksense.db"
    DEBUG = os.getenv("FLASK_DEBUG") == "1"
