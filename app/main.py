"""
FastAPI application for ML Model Retraining Service.
Uses Celery + RabbitMQ for task queue.
"""
import logging
from typing import List
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.config import ACCURACY_THRESHOLD, MONITORING_INTERVAL_SECONDS
from app.model.trainer import ModelTrainer
from app.model.predictor import ModelPredictor
from app.tasks.celery_tasks import (
    retrain_model_task,
    check_performance_task,
    record_prediction,
    get_metrics,
    simulate_drift,
    reset_performance
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global predictor instance
predictor = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - startup and shutdown."""
    global predictor
    
    logger.info("=" * 60)
    logger.info("Starting ML Retraining Service with Celery + RabbitMQ")
    logger.info("=" * 60)
    
    # Initialize predictor
    predictor = ModelPredictor()
    
    logger.info("FastAPI server started!")
    logger.info("NOTE: Start Celery worker and beat separately for full functionality")
    logger.info("API documentation: http://localhost:8000/docs")
    
    yield
    
    logger.info("Service stopped")


# Create FastAPI app
app = FastAPI(
    title="ML Model Retraining Service",
    description="""
    ## Automated ML Model Retraining Service
    
    This service uses **Celery + RabbitMQ** for:
    - Async model retraining tasks
    - Scheduled performance monitoring (every 30 seconds via Celery Beat)
    
    ### Architecture
    ```
    FastAPI → Celery Task → RabbitMQ → Celery Worker → Retrain Model
    ```
    
    ### Components to Run
    1. **RabbitMQ** - Message broker
    2. **Celery Worker** - Processes tasks
    3. **Celery Beat** - Schedules periodic checks
    4. **FastAPI** - API server
    """,
    version="1.0.0",
    lifespan=lifespan
)


# Request/Response Models
class PredictionRequest(BaseModel):
    """Request model for predictions."""
    features: List[float] = Field(
        ...,
        description="List of 4 features: [sepal_length, sepal_width, petal_length, petal_width]",
        min_length=4,
        max_length=4,
        examples=[[5.1, 3.5, 1.4, 0.2]]
    )


class PredictionWithActual(BaseModel):
    """Request for prediction with actual class (for monitoring)."""
    features: List[float] = Field(..., min_length=4, max_length=4)
    actual_class: int = Field(..., ge=0, le=2, description="Actual class (0, 1, or 2)")


# API Endpoints
@app.get("/", tags=["Info"])
async def root():
    """Welcome endpoint with instructions."""
    return {
        "service": "ML Model Retraining Service",
        "version": "1.0.0",
        "technologies": {
            "api": "FastAPI",
            "task_queue": "Celery",
            "message_broker": "RabbitMQ",
            "ml": "scikit-learn"
        },
        "docs": "/docs",
        "how_to_run": {
            "step1": "Install RabbitMQ on Windows",
            "step2": "Run: python run_worker.py (Celery Worker)",
            "step3": "Run: python run_beat.py (Celery Beat Scheduler)",
            "step4": "Run: python run_api.py (FastAPI Server)"
        }
    }


@app.get("/status", tags=["Info"])
async def get_status():
    """Get service status."""
    metrics = get_metrics()
    return {
        "service": "running",
        "model_loaded": predictor.is_model_loaded() if predictor else False,
        "celery_broker": "amqp://localhost:5672",
        "monitoring": {
            "threshold": ACCURACY_THRESHOLD,
            "interval_seconds": MONITORING_INTERVAL_SECONDS,
            "current_accuracy": metrics.get("current_accuracy"),
            "retraining_triggered": metrics.get("retraining_triggered")
        }
    }


@app.post("/train", tags=["Model"])
async def train_model():
    """Train the model synchronously (initial training)."""
    trainer = ModelTrainer()
    result = trainer.train()
    
    if predictor:
        predictor.reload_model()
    reset_performance()
    
    return result


@app.post("/retrain", tags=["Model"])
async def trigger_retrain(reason: str = "manual"):
    """
    Queue async model retraining via Celery.
    
    This sends a task to RabbitMQ which is processed by the Celery Worker.
    """
    task = retrain_model_task.delay(reason=reason)
    
    return {
        "status": "queued",
        "task_id": task.id,
        "message": f"Retraining task queued in RabbitMQ. Reason: {reason}",
        "note": "Check Celery Worker logs to see the task execution"
    }


@app.get("/task/{task_id}", tags=["Model"])
async def get_task_status(task_id: str):
    """Get the status of a Celery task."""
    from app.celery_app import celery_app
    
    task = celery_app.AsyncResult(task_id)
    
    return {
        "task_id": task_id,
        "status": task.status,
        "result": task.result if task.ready() else None,
        "info": str(task.info) if task.info else None
    }


@app.post("/predict", tags=["Prediction"])
async def predict(request: PredictionRequest):
    """Make a prediction using the trained model."""
    if not predictor or not predictor.is_model_loaded():
        raise HTTPException(
            status_code=400,
            detail="Model not trained. Please call /train first."
        )
    
    result = predictor.predict(request.features)
    
    if result.get("status") == "failed":
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    return result


@app.post("/predict-and-record", tags=["Prediction"])
async def predict_and_record(request: PredictionWithActual):
    """
    Make prediction and record for monitoring.
    Celery Beat will check accuracy every 30 seconds.
    """
    if not predictor or not predictor.is_model_loaded():
        raise HTTPException(
            status_code=400,
            detail="Model not trained. Please call /train first."
        )
    
    result = predictor.predict(request.features)
    
    if result.get("status") == "success":
        record_prediction(result["prediction"], request.actual_class)
        result["recorded_for_monitoring"] = True
        result["actual_class"] = request.actual_class
        result["is_correct"] = result["prediction"] == request.actual_class
    
    return result


@app.get("/metrics", tags=["Monitoring"])
async def get_performance_metrics():
    """Get current performance metrics."""
    return get_metrics()


@app.post("/check-performance", tags=["Monitoring"])
async def trigger_performance_check():
    """
    Manually trigger a performance check via Celery.
    (Normally this runs automatically every 30 seconds via Celery Beat)
    """
    task = check_performance_task.delay()
    
    return {
        "status": "triggered",
        "task_id": task.id,
        "message": "Performance check task sent to Celery"
    }


@app.post("/simulate-drift", tags=["Testing"])
async def simulate_performance_drift(drift_percentage: float = 0.5):
    """
    Simulate model performance drift for testing.
    
    Args:
        drift_percentage: Percentage of wrong predictions (0-1), default 0.5
    """
    if not 0 <= drift_percentage <= 1:
        raise HTTPException(status_code=400, detail="drift_percentage must be between 0 and 1")
    
    result = simulate_drift(drift_percentage)
    
    # Also trigger a performance check
    task = check_performance_task.delay()
    result["performance_check_task_id"] = task.id
    result["message"] += ". Performance check triggered!"
    
    return result


@app.post("/reset-monitor", tags=["Monitoring"])
async def reset_monitor():
    """Reset performance monitoring data."""
    reset_performance()
    return {"status": "reset", "message": "Performance monitor reset"}


@app.get("/sample-data", tags=["Testing"])
async def get_sample_data(n_samples: int = 5):
    """Get sample data from Iris dataset for testing."""
    if not predictor:
        raise HTTPException(status_code=500, detail="Predictor not initialized")
    
    return {
        "samples": predictor.get_sample_data(n_samples),
        "usage": "Use these with /predict-and-record to test monitoring"
    }
