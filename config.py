import os

from dotenv import load_dotenv

# Read variables from the .env file (kept out of Git) into the environment.
load_dotenv()


class Config:
    # Format: postgresql+psycopg://user:password@host:port/dbname
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:your_password@localhost:5432/revoshop_db",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Keep the connection pool small enough for PostgreSQL's default limit of 100 connections.
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_size": 10,
        "max_overflow": 20,
        "pool_pre_ping": True,
    }

    # Secret key used to sign sessions and tokens. It must come from the .env file.
    SECRET_KEY = os.getenv("SECRET_KEY")
    # Debug mode is switched with FLASK_DEBUG=1 in the .env file (development only).
    DEBUG = os.getenv("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
