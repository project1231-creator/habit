import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-key-change-in-production')
    basedir = os.path.abspath(os.path.dirname(__file__))
    DATABASE = os.environ.get('DATABASE_PATH', os.path.join(basedir, 'habitmaster.db'))
    DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    HOST = '0.0.0.0'
    PORT = int(os.environ.get('PORT', 5000))
