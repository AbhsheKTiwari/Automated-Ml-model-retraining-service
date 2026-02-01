"""
Configuration settings for the ML Retraining Service.
"""
import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Model settings
MODEL_DIR = BASE_DIR / "models"
MODEL_NAME = "iris_classifier.joblib"
MODEL_PATH = MODEL_DIR / MODEL_NAME

# Data directory
DATA_DIR = BASE_DIR / "data"

# Logs directory
LOGS_DIR = BASE_DIR / "logs"
LOG_FILE = LOGS_DIR / "performance.log"

# Performance monitoring settings
ACCURACY_THRESHOLD = 0.80  # Trigger retraining if accuracy falls below 80%
MONITORING_INTERVAL_SECONDS = 30  # Check performance every 30 seconds
MIN_SAMPLES_FOR_EVALUATION = 10  # Minimum samples before evaluating accuracy

# Celery + RabbitMQ settings
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "amqp://guest:guest@localhost:5672//")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "rpc://")

# API settings
API_HOST = "0.0.0.0"
API_PORT = 8000

# Create directories if they don't exist
for directory in [MODEL_DIR, DATA_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)
