"""
Celery task definitions for model retraining.
"""
import logging
from app.celery_app import celery_app
from app.model.trainer import ModelTrainer
from app.config import ACCURACY_THRESHOLD, MIN_SAMPLES_FOR_EVALUATION

logger = logging.getLogger(__name__)

# Shared state for performance monitoring (in-memory for simplicity)
# In production, you'd use Redis or a database
performance_data = {
    "predictions": [],
    "retraining_triggered": False
}


@celery_app.task(bind=True, name="app.tasks.celery_tasks.retrain_model_task")
def retrain_model_task(self, reason: str = "manual"):
    """
    Celery task to retrain the model.
    
    Args:
        reason: Reason for retraining (e.g., 'accuracy_drop', 'manual', 'scheduled')
    
    Returns:
        Training result dictionary
    """
    logger.info(f"[CELERY TASK] Starting model retraining. Reason: {reason}")
    
    try:
        trainer = ModelTrainer()
        result = trainer.retrain(reason=reason)
        
        # Reset performance tracking after retraining
        performance_data["predictions"] = []
        performance_data["retraining_triggered"] = False
        
        logger.info(f"[CELERY TASK] Retraining complete. Accuracy: {result.get('test_accuracy')}")
        return result
        
    except Exception as e:
        logger.error(f"[CELERY TASK] Retraining failed: {e}")
        raise


@celery_app.task(bind=True, name="app.tasks.celery_tasks.check_performance_task")
def check_performance_task(self):
    """
    Celery periodic task to check model performance.
    Triggered by Celery Beat every 30 seconds.
    
    Returns:
        Performance check result
    """
    logger.info("[CELERY BEAT] Running scheduled performance check...")
    
    predictions = performance_data["predictions"]
    sample_count = len(predictions)
    
    result = {
        "sample_count": sample_count,
        "threshold": ACCURACY_THRESHOLD,
        "min_samples": MIN_SAMPLES_FOR_EVALUATION,
        "action": "none"
    }
    
    # Not enough samples yet
    if sample_count < MIN_SAMPLES_FOR_EVALUATION:
        result["action"] = "waiting_for_samples"
        result["message"] = f"Need {MIN_SAMPLES_FOR_EVALUATION - sample_count} more samples"
        logger.info(f"[CELERY BEAT] Waiting for more samples ({sample_count}/{MIN_SAMPLES_FOR_EVALUATION})")
        return result
    
    # Calculate accuracy
    correct = sum(1 for p in predictions if p["correct"])
    current_accuracy = correct / sample_count
    result["current_accuracy"] = round(current_accuracy, 4)
    
    # Check if accuracy is below threshold
    if current_accuracy < ACCURACY_THRESHOLD:
        if not performance_data["retraining_triggered"]:
            # Trigger retraining task
            performance_data["retraining_triggered"] = True
            retrain_model_task.delay(reason="accuracy_drop")
            
            result["action"] = "retraining_triggered"
            result["message"] = f"Accuracy {current_accuracy:.2%} below threshold {ACCURACY_THRESHOLD:.0%}. Retraining started!"
            logger.warning(f"[CELERY BEAT] Performance degraded! Triggering retraining...")
        else:
            result["action"] = "retraining_in_progress"
            result["message"] = "Retraining already triggered"
    else:
        result["action"] = "healthy"
        result["message"] = f"Accuracy {current_accuracy:.2%} is above threshold"
        performance_data["retraining_triggered"] = False
    
    return result


def record_prediction(predicted: int, actual: int) -> None:
    """
    Record a prediction result for performance monitoring.
    Called by the API when predictions are made.
    
    Args:
        predicted: Predicted class
        actual: Actual class
    """
    is_correct = predicted == actual
    performance_data["predictions"].append({
        "predicted": predicted,
        "actual": actual,
        "correct": is_correct
    })
    
    # Keep only last 100 predictions (rolling window)
    if len(performance_data["predictions"]) > 100:
        performance_data["predictions"] = performance_data["predictions"][-100:]


def get_metrics():
    """Get current performance metrics."""
    predictions = performance_data["predictions"]
    sample_count = len(predictions)
    
    if sample_count == 0:
        return {
            "current_accuracy": None,
            "total_predictions": 0,
            "accuracy_threshold": ACCURACY_THRESHOLD,
            "is_healthy": None,
            "retraining_triggered": performance_data["retraining_triggered"]
        }
    
    correct = sum(1 for p in predictions if p["correct"])
    current_accuracy = correct / sample_count
    
    return {
        "current_accuracy": round(current_accuracy, 4),
        "total_predictions": sample_count,
        "accuracy_threshold": ACCURACY_THRESHOLD,
        "is_healthy": current_accuracy >= ACCURACY_THRESHOLD,
        "retraining_triggered": performance_data["retraining_triggered"]
    }


def simulate_drift(drift_percentage: float = 0.5):
    """
    Simulate model performance drift for testing.
    
    Args:
        drift_percentage: Percentage of wrong predictions (0-1)
    """
    import random
    
    num_samples = max(MIN_SAMPLES_FOR_EVALUATION, 15)
    num_wrong = int(num_samples * drift_percentage)
    num_correct = num_samples - num_wrong
    
    # Add correct predictions
    for _ in range(num_correct):
        cls = random.randint(0, 2)
        record_prediction(cls, cls)
    
    # Add wrong predictions
    for _ in range(num_wrong):
        actual = random.randint(0, 2)
        predicted = (actual + 1) % 3
        record_prediction(predicted, actual)
    
    return {
        "simulated_samples": num_samples,
        "correct_added": num_correct,
        "wrong_added": num_wrong,
        "message": f"Added {num_samples} simulated predictions ({num_wrong} incorrect)"
    }


def reset_performance():
    """Reset performance data."""
    performance_data["predictions"] = []
    performance_data["retraining_triggered"] = False
