import sys
import os

# Add parent directory to sys.path so app and services are easily imported
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app

# Expose WSGI handler for Vercel Serverless
app = app
