"""
Model training module using Iris dataset and LogisticRegression.
"""
import logging
from datetime import datetime
from typing import Dict, Any

import joblib
from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

from app.config import MODEL_PATH, MODEL_DIR

logger = logging.getLogger(__name__)


class ModelTrainer:
    """Handles model training on Iris dataset."""
    
    def __init__(self):
        self.model = None
        self.training_accuracy = None
        self.test_accuracy = None
        
    def train(self, test_size: float = 0.2, random_state: int = None) -> Dict[str, Any]:
        """
        Train the model on Iris dataset.
        
        Args:
            test_size: Fraction of data to use for testing
            random_state: Random seed for reproducibility (None for random)
            
        Returns:
            Dictionary with training results
        """
        logger.info("Starting model training...")
        start_time = datetime.now()
        
        # Load Iris dataset (150 samples, 4 features, 3 classes)
        iris = load_iris()
        X, y = iris.data, iris.target
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state
        )
        
        # Train LogisticRegression model
        self.model = LogisticRegression(max_iter=200, random_state=random_state)
        self.model.fit(X_train, y_train)
        
        # Calculate accuracies
        train_predictions = self.model.predict(X_train)
        test_predictions = self.model.predict(X_test)
        
        self.training_accuracy = accuracy_score(y_train, train_predictions)
        self.test_accuracy = accuracy_score(y_test, test_predictions)
        
        # Save model
        self._save_model()
        
        training_time = (datetime.now() - start_time).total_seconds()
        
        result = {
            "status": "success",
            "model_path": str(MODEL_PATH),
            "training_accuracy": round(self.training_accuracy, 4),
            "test_accuracy": round(self.test_accuracy, 4),
            "training_samples": len(X_train),
            "test_samples": len(X_test),
            "training_time_seconds": round(training_time, 3),
            "trained_at": datetime.now().isoformat()
        }
        
        logger.info(f"Training complete. Test accuracy: {self.test_accuracy:.4f}")
        return result
    
    def _save_model(self) -> None:
        """Save the trained model to disk."""
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.model, MODEL_PATH)
        logger.info(f"Model saved to {MODEL_PATH}")
        
    def retrain(self, reason: str = "manual") -> Dict[str, Any]:
        """
        Retrain the model (wrapper for train with logging).
        
        Args:
            reason: Reason for retraining
            
        Returns:
            Training results with retrain metadata
        """
        logger.info(f"Retraining model. Reason: {reason}")
        result = self.train(random_state=None)  # Use random state for variation
        result["retrain_reason"] = reason
        return result
