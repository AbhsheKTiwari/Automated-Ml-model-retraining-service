"""
Run the Celery Worker.
This processes tasks from RabbitMQ queue.

Run this in Terminal 2 (after RabbitMQ).
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.celery_app import celery_app


def main():
    print("=" * 60)
    print("        Celery Worker - Task Processor")
    print("=" * 60)
    print()
    print("This worker will:")
    print("  - Connect to RabbitMQ at localhost:5672")
    print("  - Process retraining tasks")
    print("  - Process performance check tasks")
    print()
    print("Make sure RabbitMQ is running first!")
    print()
    print("=" * 60)
    print()
    
    # Start Celery worker
    celery_app.worker_main([
        "worker",
        "--loglevel=INFO",
        "--pool=solo",  # Required for Windows
    ])


if __name__ == "__main__":
    main()
