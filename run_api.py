"""
Run the FastAPI server.
This is Terminal 3 (after RabbitMQ and Celery Worker).
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn
from app.config import API_HOST, API_PORT


def main():
    print("=" * 60)
    print("        ML Model Retraining Service - API Server")
    print("=" * 60)
    print()
    print("Stack: FastAPI + Celery + RabbitMQ + scikit-learn")
    print()
    print("IMPORTANT: Make sure these are running first:")
    print("  1. RabbitMQ Server (on port 5672)")
    print("  2. Celery Worker: python run_worker.py")
    print("  3. Celery Beat: python run_beat.py")
    print()
    print(f"Starting API server at: http://localhost:{API_PORT}")
    print(f"API Documentation at:   http://localhost:{API_PORT}/docs")
    print()
    print("=" * 60)
    
    uvicorn.run(
        "app.main:app",
        host=API_HOST,
        port=API_PORT,
        reload=False,
        log_level="info"
    )


if __name__ == "__main__":
    main()
