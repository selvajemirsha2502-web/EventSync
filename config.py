
import os

class Config:
    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "eventsync-development-secret-key"
    )

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///eventsync.db"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
