"""
Machine Learning Models for Predictive Maintenance.
Implements Random Forest, SVM, and LSTM models.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_auc_score, roc_curve
)
from sklearn.model_selection import cross_val_score
import joblib
import os
from typing import Dict, Tuple, Optional, List, Any
from datetime import datetime
import json

# TensorFlow imports
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import LSTM, Dense, Dropout, BatchNormalization
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau


class ModelTrainer:
    """
    Trains and evaluates machine learning models for predictive maintenance.
    
    Supports:
    - Random Forest (ensemble learning)
    - Support Vector Machine (SVM)
    - LSTM Neural Network (deep learning for time-series)
    """
    
    SUPPORTED_MODELS = ['random_forest', 'svm', 'lstm']
    
    def __init__(self, model_type: str = 'random_forest'):
        """
        Initialize the model trainer.
        
        Args:
            model_type: One of 'random_forest', 'svm', 'lstm'
        """
        if model_type not in self.SUPPORTED_MODELS:
            raise ValueError(f"Model type must be one of {self.SUPPORTED_MODELS}")
        
        self.model_type = model_type
        self.model = None
        self.is_trained = False
        self.training_history: Dict = {}
        self.metrics: Dict = {}
        self.feature_importances: Optional[np.ndarray] = None
        
    def _create_random_forest(self, **kwargs) -> RandomForestClassifier:
        """Create a Random Forest classifier with sensible defaults."""
        default_params = {
            'n_estimators': 100,
            'max_depth': 10,
            'min_samples_split': 5,
            'min_samples_leaf': 2,
            'random_state': 42,
            'n_jobs': -1,
            'class_weight': 'balanced'
        }
        default_params.update(kwargs)
        return RandomForestClassifier(**default_params)
    
    def _create_svm(self, **kwargs) -> SVC:
        """Create an SVM classifier with probability estimates."""
        default_params = {
            'kernel': 'rbf',
            'C': 1.0,
            'gamma': 'scale',
            'probability': True,  # Required for probability predictions
            'random_state': 42,
            'class_weight': 'balanced'
        }
        default_params.update(kwargs)
        return SVC(**default_params)
    
    def _create_lstm(self, input_shape: Tuple[int, int], **kwargs) -> Sequential:
        """
        Create an LSTM neural network for time-series classification.
        
        Args:
            input_shape: (timesteps, features) - for single predictions, (1, num_features)
        """
        units = kwargs.get('units', 64)
        dropout = kwargs.get('dropout', 0.3)
        
        model = Sequential([
            # LSTM layers for temporal patterns
            LSTM(units, return_sequences=True, input_shape=input_shape),
            Dropout(dropout),
            BatchNormalization(),
            
            LSTM(units // 2, return_sequences=False),
            Dropout(dropout),
            BatchNormalization(),
            
            # Dense layers for classification
            Dense(32, activation='relu'),
            Dropout(dropout / 2),
            Dense(1, activation='sigmoid')  # Binary classification
        ])
        
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy', keras.metrics.AUC(name='auc')]
        )
        
        return model
    
    def train(
        self, 
        X_train: np.ndarray, 
        y_train: np.ndarray,
        X_val: Optional[np.ndarray] = None,
        y_val: Optional[np.ndarray] = None,
        **kwargs
    ) -> Dict:
        """
        Train the model on the provided data.
        
        Args:
            X_train: Training features
            y_train: Training labels
            X_val: Validation features (optional, used for LSTM)
            y_val: Validation labels (optional, used for LSTM)
            **kwargs: Model-specific hyperparameters
        
        Returns:
            Training report dictionary
        """
        start_time = datetime.now()
        
        if self.model_type == 'random_forest':
            self.model = self._create_random_forest(**kwargs)
            self.model.fit(X_train, y_train)
            self.feature_importances = self.model.feature_importances_
            
        elif self.model_type == 'svm':
            self.model = self._create_svm(**kwargs)
            self.model.fit(X_train, y_train)
            
        elif self.model_type == 'lstm':
            # Reshape for LSTM: (samples, timesteps=1, features)
            X_train_lstm = X_train.reshape((X_train.shape[0], 1, X_train.shape[1]))
            
            if X_val is not None and y_val is not None:
                X_val_lstm = X_val.reshape((X_val.shape[0], 1, X_val.shape[1]))
                validation_data = (X_val_lstm, y_val)
            else:
                validation_data = None
            
            self.model = self._create_lstm(
                input_shape=(1, X_train.shape[1]),
                **kwargs
            )
            
            # Callbacks for training
            callbacks = [
                EarlyStopping(
                    monitor='val_loss' if validation_data else 'loss',
                    patience=10,
                    restore_best_weights=True
                ),
                ReduceLROnPlateau(
                    monitor='val_loss' if validation_data else 'loss',
                    factor=0.5,
                    patience=5,
                    min_lr=0.0001
                )
            ]
            
            epochs = kwargs.get('epochs', 50)
            batch_size = kwargs.get('batch_size', 32)
            
            history = self.model.fit(
                X_train_lstm, y_train,
                epochs=epochs,
                batch_size=batch_size,
                validation_data=validation_data,
                callbacks=callbacks,
                verbose=1
            )
            
            self.training_history = {
                'loss': [float(x) for x in history.history['loss']],
                'accuracy': [float(x) for x in history.history['accuracy']],
                'auc': [float(x) for x in history.history['auc']]
            }
            if validation_data:
                self.training_history['val_loss'] = [float(x) for x in history.history['val_loss']]
                self.training_history['val_accuracy'] = [float(x) for x in history.history['val_accuracy']]
        
        end_time = datetime.now()
        self.is_trained = True
        
        training_report = {
            'model_type': self.model_type,
            'training_samples': len(y_train),
            'training_time_seconds': (end_time - start_time).total_seconds(),
            'timestamp': end_time.isoformat()
        }
        
        if self.model_type == 'lstm':
            training_report['epochs_completed'] = len(self.training_history['loss'])
            training_report['final_loss'] = self.training_history['loss'][-1]
        
        return training_report
    
    def evaluate(self, X_test: np.ndarray, y_test: np.ndarray) -> Dict:
        """
        Evaluate the trained model on test data.
        
        Returns:
            Dictionary containing all evaluation metrics
        """
        if not self.is_trained:
            raise ValueError("Model has not been trained yet.")
        
        # Get predictions
        if self.model_type == 'lstm':
            X_test_lstm = X_test.reshape((X_test.shape[0], 1, X_test.shape[1]))
            y_prob = self.model.predict(X_test_lstm, verbose=0).flatten()
            y_pred = (y_prob > 0.5).astype(int)
        else:
            y_pred = self.model.predict(X_test)
            y_prob = self.model.predict_proba(X_test)[:, 1]
        
        # Calculate metrics
        self.metrics = {
            'accuracy': float(accuracy_score(y_test, y_pred)),
            'precision': float(precision_score(y_test, y_pred, zero_division=0)),
            'recall': float(recall_score(y_test, y_pred, zero_division=0)),
            'f1_score': float(f1_score(y_test, y_pred, zero_division=0)),
            'roc_auc': float(roc_auc_score(y_test, y_prob)),
            'confusion_matrix': confusion_matrix(y_test, y_pred).tolist(),
            'classification_report': classification_report(y_test, y_pred, output_dict=True)
        }
        
        # Calculate ROC curve points
        fpr, tpr, thresholds = roc_curve(y_test, y_prob)
        self.metrics['roc_curve'] = {
            'fpr': fpr.tolist(),
            'tpr': tpr.tolist()
        }
        
        return self.metrics
    
    def cross_validate(self, X: np.ndarray, y: np.ndarray, cv: int = 5) -> Dict:
        """
        Perform cross-validation (only for sklearn models).
        
        Returns:
            Cross-validation scores
        """
        if self.model_type == 'lstm':
            return {'message': 'Cross-validation not supported for LSTM models'}
        
        if self.model is None:
            if self.model_type == 'random_forest':
                self.model = self._create_random_forest()
            else:
                self.model = self._create_svm()
        
        cv_scores = cross_val_score(self.model, X, y, cv=cv, scoring='accuracy')
        
        return {
            'cv_scores': cv_scores.tolist(),
            'cv_mean': float(cv_scores.mean()),
            'cv_std': float(cv_scores.std())
        }
    
    def predict(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Make predictions on new data.
        
        Returns:
            Tuple of (predictions, probabilities)
        """
        if not self.is_trained:
            raise ValueError("Model has not been trained yet.")
        
        if self.model_type == 'lstm':
            X_lstm = X.reshape((X.shape[0], 1, X.shape[1]))
            probabilities = self.model.predict(X_lstm, verbose=0).flatten()
            predictions = (probabilities > 0.5).astype(int)
        else:
            predictions = self.model.predict(X)
            probabilities = self.model.predict_proba(X)[:, 1]
        
        return predictions, probabilities
    
    def predict_single(self, X: np.ndarray) -> Dict:
        """
        Make a single prediction with detailed output.
        
        Returns:
            Dictionary with prediction details
        """
        predictions, probabilities = self.predict(X)
        
        prediction = int(predictions[0])
        probability = float(probabilities[0])
        
        # Determine confidence level
        if probability > 0.85 or probability < 0.15:
            confidence = "HIGH"
        elif probability > 0.7 or probability < 0.3:
            confidence = "MEDIUM"
        else:
            confidence = "LOW"
        
        # Estimate time to failure based on probability
        if prediction == 1:
            if probability > 0.9:
                time_to_failure = 6
            elif probability > 0.8:
                time_to_failure = 12
            elif probability > 0.7:
                time_to_failure = 24
            else:
                time_to_failure = 48
            recommendation = f"Schedule maintenance within {time_to_failure} hours"
        else:
            time_to_failure = None
            recommendation = "Continue normal operations. Monitor sensor readings."
        
        return {
            'prediction': 'FAIL' if prediction == 1 else 'HEALTHY',
            'prediction_code': prediction,
            'probability': probability,
            'confidence': confidence,
            'time_to_failure_hours': time_to_failure,
            'recommendation': recommendation
        }
    
    def get_feature_importance(self, feature_names: List[str]) -> Dict[str, float]:
        """
        Get feature importance scores (only for Random Forest).
        
        Returns:
            Dictionary mapping feature names to importance scores
        """
        if self.model_type != 'random_forest':
            return {'message': f'Feature importance not available for {self.model_type}'}
        
        if self.feature_importances is None:
            return {'message': 'Model not trained yet'}
        
        importance_dict = {}
        for name, importance in zip(feature_names, self.feature_importances):
            importance_dict[name] = float(importance)
        
        # Sort by importance
        importance_dict = dict(sorted(importance_dict.items(), key=lambda x: x[1], reverse=True))
        
        return importance_dict
    
    def save(self, filepath: str):
        """Save the trained model to disk."""
        if not self.is_trained:
            raise ValueError("Model has not been trained yet.")
        
        save_data = {
            'model_type': self.model_type,
            'metrics': self.metrics,
            'training_history': self.training_history,
            'feature_importances': self.feature_importances.tolist() if self.feature_importances is not None else None
        }
        
        # Save metadata
        meta_path = filepath.replace('.pkl', '_meta.json').replace('.h5', '_meta.json')
        with open(meta_path, 'w') as f:
            json.dump(save_data, f, indent=2)
        
        # Save model
        if self.model_type == 'lstm':
            # Keras models use .h5 format
            if not filepath.endswith('.h5'):
                filepath = filepath.replace('.pkl', '.h5')
            self.model.save(filepath)
        else:
            # Sklearn models use joblib
            if not filepath.endswith('.pkl'):
                filepath = filepath + '.pkl'
            joblib.dump(self.model, filepath)
        
        return filepath
    
    def load(self, filepath: str):
        """Load a trained model from disk."""
        # Load metadata
        meta_path = filepath.replace('.pkl', '_meta.json').replace('.h5', '_meta.json')
        if os.path.exists(meta_path):
            with open(meta_path, 'r') as f:
                save_data = json.load(f)
                self.model_type = save_data['model_type']
                self.metrics = save_data.get('metrics', {})
                self.training_history = save_data.get('training_history', {})
                fi = save_data.get('feature_importances')
                self.feature_importances = np.array(fi) if fi else None
        
        # Load model
        if filepath.endswith('.h5') or self.model_type == 'lstm':
            self.model = load_model(filepath)
        else:
            self.model = joblib.load(filepath)
        
        self.is_trained = True


class PredictionEngine:
    """
    High-level prediction engine that loads models and preprocessors
    to make predictions on new sensor data.
    """
    
    def __init__(self, model_dir: str = 'models'):
        """
        Initialize the prediction engine.
        
        Args:
            model_dir: Directory containing saved models
        """
        self.model_dir = model_dir
        self.active_model: Optional[ModelTrainer] = None
        self.active_model_type: Optional[str] = None
        self.preprocessor = None
    
    def load_model(self, model_type: str = 'random_forest') -> bool:
        """
        Load a specific model type.
        
        Returns:
            True if model loaded successfully
        """
        from .preprocessor import DataPreprocessor
        
        model_filename = f'{model_type}_model'
        if model_type == 'lstm':
            model_path = os.path.join(self.model_dir, f'{model_filename}.h5')
        else:
            model_path = os.path.join(self.model_dir, f'{model_filename}.pkl')
        
        preprocessor_path = os.path.join(self.model_dir, 'preprocessor.pkl')
        
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model file not found: {model_path}")
        
        if not os.path.exists(preprocessor_path):
            raise FileNotFoundError(f"Preprocessor file not found: {preprocessor_path}")
        
        self.active_model = ModelTrainer(model_type)
        self.active_model.load(model_path)
        
        self.preprocessor = DataPreprocessor()
        self.preprocessor.load(preprocessor_path)
        
        self.active_model_type = model_type
        
        return True
    
    def predict(self, sensor_data: Dict) -> Dict:
        """
        Make a prediction on sensor data.
        
        Args:
            sensor_data: Dictionary with sensor values
                        {'vibration': 0.5, 'temperature': 72.0, 'pressure': 55.0, 'rpm': 1500}
        
        Returns:
            Prediction result dictionary
        """
        if self.active_model is None or self.preprocessor is None:
            raise ValueError("No model loaded. Call load_model() first.")
        
        # Preprocess the input
        X = self.preprocessor.prepare_single_prediction(sensor_data)
        
        # Make prediction
        result = self.active_model.predict_single(X)
        
        # Add model info
        result['model_type'] = self.active_model_type
        result['timestamp'] = datetime.now().isoformat()
        
        return result
    
    def get_available_models(self) -> List[Dict]:
        """
        List all available trained models.
        
        Returns:
            List of model info dictionaries
        """
        models = []
        
        for model_type in ModelTrainer.SUPPORTED_MODELS:
            if model_type == 'lstm':
                model_path = os.path.join(self.model_dir, f'{model_type}_model.h5')
            else:
                model_path = os.path.join(self.model_dir, f'{model_type}_model.pkl')
            
            meta_path = model_path.replace('.pkl', '_meta.json').replace('.h5', '_meta.json')
            
            if os.path.exists(model_path):
                model_info = {
                    'type': model_type,
                    'path': model_path,
                    'available': True
                }
                
                if os.path.exists(meta_path):
                    with open(meta_path, 'r') as f:
                        meta = json.load(f)
                        model_info['metrics'] = meta.get('metrics', {})
                
                models.append(model_info)
        
        return models
