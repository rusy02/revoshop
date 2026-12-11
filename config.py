import os

from dotenv import load_dotenv

# Read variables from the .env file (kept out of Git) into the environment.
load_dotenv()


class Config:
    # Format: postgresql://user:password@host:port/dbname
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "postgresql://postgres:your_password@localhost:5432/revoshop_db",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
