"""
Run the Celery Beat Scheduler.
This schedules periodic tasks (like performance monitoring every 30 seconds).

Run this in Terminal 3 (after RabbitMQ and Worker).
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.celery_app import celery_app


def main():
    print("=" * 60)
    print("        Celery Beat - Task Scheduler")
    print("=" * 60)
    print()
    print("This scheduler will:")
    print("  - Check model performance every 30 seconds")
    print("  - Trigger retraining when accuracy < 80%")
    print()
    print("Make sure RabbitMQ and Celery Worker are running first!")
    print()
    print("=" * 60)
    print()
    
    # Start Celery beat
    celery_app.Beat(loglevel='INFO').run()


if __name__ == "__main__":
    main()
