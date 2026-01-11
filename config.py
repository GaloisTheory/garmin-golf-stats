import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(
        os.path.dirname(os.path.abspath(__file__)), 'data', 'golf_stats.db'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Garmin credentials
    GARMIN_EMAIL = os.getenv('GARMIN_EMAIL')
    GARMIN_PASSWORD = os.getenv('GARMIN_PASSWORD')

    # Session file for Garmin auth tokens
    GARMIN_SESSION_FILE = os.path.expanduser('~/.garmin_session.json')
