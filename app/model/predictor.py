"""
Model prediction module.
"""
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

import joblib
import numpy as np
from sklearn.datasets import load_iris

from app.config import MODEL_PATH

logger = logging.getLogger(__name__)


class ModelPredictor:
    """Handles model loading and predictions."""
    
    # Class names for Iris dataset
    CLASS_NAMES = ["setosa", "versicolor", "virginica"]
    
    def __init__(self):
        self.model = None
        self._load_model()
        
    def _load_model(self) -> bool:
        """Load the trained model from disk."""
        if MODEL_PATH.exists():
            try:
                self.model = joblib.load(MODEL_PATH)
                logger.info(f"Model loaded from {MODEL_PATH}")
                return True
            except Exception as e:
                logger.error(f"Error loading model: {e}")
                return False
        else:
            logger.warning("No trained model found. Please train first.")
            return False
            
    def reload_model(self) -> bool:
        """Reload the model (after retraining)."""
        return self._load_model()
    
    def is_model_loaded(self) -> bool:
        """Check if model is loaded."""
        return self.model is not None
    
    def predict(self, features: List[float]) -> Dict[str, Any]:
        """
        Make a prediction for given features.
        
        Args:
            features: List of 4 features [sepal_length, sepal_width, petal_length, petal_width]
            
        Returns:
            Dictionary with prediction results
        """
        if not self.is_model_loaded():
            if not self._load_model():
                return {
                    "error": "Model not loaded. Please train the model first.",
                    "status": "failed"
                }
        
        try:
            # Reshape for single prediction
            X = np.array(features).reshape(1, -1)
            
            # Get prediction and probabilities
            prediction = self.model.predict(X)[0]
            probabilities = self.model.predict_proba(X)[0]
            
            return {
                "status": "success",
                "prediction": int(prediction),
                "class_name": self.CLASS_NAMES[prediction],
                "probabilities": {
                    self.CLASS_NAMES[i]: round(float(prob), 4)
                    for i, prob in enumerate(probabilities)
                },
                "confidence": round(float(max(probabilities)), 4)
            }
            
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return {
                "error": str(e),
                "status": "failed"
            }
    
    def predict_batch(self, features_list: List[List[float]]) -> List[Dict[str, Any]]:
        """Make predictions for multiple samples."""
        return [self.predict(features) for features in features_list]
    
    def get_sample_data(self, n_samples: int = 5) -> List[Dict[str, Any]]:
        """Get sample data from Iris dataset for testing."""
        iris = load_iris()
        indices = np.random.choice(len(iris.data), min(n_samples, len(iris.data)), replace=False)
        
        samples = []
        for idx in indices:
            samples.append({
                "features": iris.data[idx].tolist(),
                "actual_class": int(iris.target[idx]),
                "actual_class_name": self.CLASS_NAMES[iris.target[idx]]
            })
        return samples
