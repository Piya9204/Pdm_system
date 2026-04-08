"""
Explainable AI (XAI) Module for Predictive Maintenance.
Uses SHAP and LIME to explain model predictions.
"""

import numpy as np
import pandas as pd
import shap
import lime
import lime.lime_tabular
from typing import Dict, List, Optional, Any, Tuple
import matplotlib.pyplot as plt
import io
import base64


class XAIExplainer:
    """
    Provides explanations for model predictions using SHAP and LIME.
    
    Helps maintenance engineers understand:
    - Which sensors contributed most to a failure prediction
    - Why the model made a specific decision
    - Feature importance across the entire dataset
    """
    
    def __init__(self, model, feature_names: List[str], model_type: str = 'random_forest'):
        """
        Initialize the explainer.
        
        Args:
            model: Trained model (sklearn or keras)
            feature_names: List of feature column names
            model_type: Type of model ('random_forest', 'svm', 'lstm')
        """
        self.model = model
        self.feature_names = feature_names
        self.model_type = model_type
        self.shap_explainer = None
        self.lime_explainer = None
        self.background_data = None
        
    def _get_prediction_function(self):
        """Get the appropriate prediction function for the model type."""
        if self.model_type == 'lstm':
            def predict_fn(X):
                X_lstm = X.reshape((X.shape[0], 1, X.shape[1]))
                return self.model.predict(X_lstm, verbose=0).flatten()
            return predict_fn
        else:
            return lambda X: self.model.predict_proba(X)[:, 1]
    
    def _get_predict_proba_function(self):
        """Get predict_proba function for LIME (needs 2D output)."""
        if self.model_type == 'lstm':
            def predict_proba(X):
                X_lstm = X.reshape((X.shape[0], 1, X.shape[1]))
                probs = self.model.predict(X_lstm, verbose=0).flatten()
                return np.column_stack([1 - probs, probs])
            return predict_proba
        else:
            return self.model.predict_proba
    
    def initialize_shap(self, background_data: np.ndarray, sample_size: int = 100):
        """
        Initialize SHAP explainer with background data.
        
        Args:
            background_data: Training data for background distribution
            sample_size: Number of samples to use for background
        """
        # Sample background data if too large
        if len(background_data) > sample_size:
            indices = np.random.choice(len(background_data), sample_size, replace=False)
            self.background_data = background_data[indices]
        else:
            self.background_data = background_data
        
        predict_fn = self._get_prediction_function()
        
        # Use KernelExplainer for model-agnostic explanations
        self.shap_explainer = shap.KernelExplainer(predict_fn, self.background_data)
        
    def initialize_lime(self, training_data: np.ndarray, class_names: List[str] = None):
        """
        Initialize LIME explainer.
        
        Args:
            training_data: Training data for LIME statistics
            class_names: Names of classes ['HEALTHY', 'FAIL']
        """
        if class_names is None:
            class_names = ['HEALTHY', 'FAIL']
        
        self.lime_explainer = lime.lime_tabular.LimeTabularExplainer(
            training_data,
            feature_names=self.feature_names,
            class_names=class_names,
            mode='classification',
            discretize_continuous=True
        )
    
    def explain_shap(self, instance: np.ndarray, num_samples: int = 100) -> Dict:
        """
        Generate SHAP explanation for a single prediction.
        
        Args:
            instance: Single instance to explain (1D array)
            num_samples: Number of samples for SHAP calculation
        
        Returns:
            Dictionary with SHAP values and interpretation
        """
        if self.shap_explainer is None:
            raise ValueError("SHAP explainer not initialized. Call initialize_shap() first.")
        
        # Ensure instance is 2D
        if instance.ndim == 1:
            instance = instance.reshape(1, -1)
        
        # Calculate SHAP values
        shap_values = self.shap_explainer.shap_values(instance, nsamples=num_samples)
        
        # Handle different SHAP output formats
        if isinstance(shap_values, list):
            shap_values = shap_values[0]
        
        shap_values_flat = shap_values.flatten()
        
        # Create feature contribution dictionary
        contributions = {}
        total_abs_contribution = np.sum(np.abs(shap_values_flat))
        
        for i, (name, value) in enumerate(zip(self.feature_names, shap_values_flat)):
            contribution_pct = abs(value) / total_abs_contribution if total_abs_contribution > 0 else 0
            contributions[name] = {
                'shap_value': float(value),
                'contribution_percentage': float(contribution_pct),
                'direction': 'increases_risk' if value > 0 else 'decreases_risk',
                'feature_value': float(instance[0, i])
            }
        
        # Sort by absolute contribution
        sorted_contributions = dict(
            sorted(contributions.items(), key=lambda x: abs(x[1]['shap_value']), reverse=True)
        )
        
        # Get top contributors
        top_contributors = {}
        for i, (name, data) in enumerate(sorted_contributions.items()):
            if i >= 5:  # Top 5 features
                break
            top_contributors[name] = data['contribution_percentage']
        
        return {
            'method': 'SHAP',
            'base_value': float(self.shap_explainer.expected_value) if hasattr(self.shap_explainer, 'expected_value') else 0.5,
            'contributions': sorted_contributions,
            'top_contributors': top_contributors,
            'shap_values': shap_values_flat.tolist()
        }
    
    def explain_lime(self, instance: np.ndarray, num_features: int = 10, num_samples: int = 1000) -> Dict:
        """
        Generate LIME explanation for a single prediction.
        
        Args:
            instance: Single instance to explain (1D array)
            num_features: Number of top features to show
            num_samples: Number of samples for LIME
        
        Returns:
            Dictionary with LIME explanation
        """
        if self.lime_explainer is None:
            raise ValueError("LIME explainer not initialized. Call initialize_lime() first.")
        
        # Ensure instance is 1D for LIME
        if instance.ndim > 1:
            instance = instance.flatten()
        
        predict_fn = self._get_predict_proba_function()
        
        # Generate explanation
        explanation = self.lime_explainer.explain_instance(
            instance,
            predict_fn,
            num_features=num_features,
            num_samples=num_samples
        )
        
        # Extract explanation data
        exp_list = explanation.as_list()
        exp_map = explanation.as_map()
        
        # Create feature contributions
        contributions = {}
        for feature_desc, weight in exp_list:
            # Parse feature description to get name
            feature_name = feature_desc.split(' ')[0].strip('<=>')
            contributions[feature_desc] = {
                'weight': float(weight),
                'direction': 'increases_risk' if weight > 0 else 'decreases_risk'
            }
        
        # Get prediction probability from explanation
        local_pred = explanation.local_pred[0] if hasattr(explanation, 'local_pred') else None
        
        return {
            'method': 'LIME',
            'intercept': float(explanation.intercept[1]) if hasattr(explanation, 'intercept') else 0,
            'local_prediction': float(local_pred) if local_pred is not None else None,
            'contributions': contributions,
            'feature_importance': exp_list,
            'model_prediction_probability': float(explanation.predict_proba[1]) if hasattr(explanation, 'predict_proba') else None
        }
    
    def get_global_feature_importance(self, X_sample: np.ndarray, num_samples: int = 100) -> Dict:
        """
        Calculate global feature importance using SHAP.
        
        Args:
            X_sample: Sample of data to calculate importance
            num_samples: Number of samples per instance
        
        Returns:
            Dictionary of feature importances
        """
        if self.shap_explainer is None:
            raise ValueError("SHAP explainer not initialized. Call initialize_shap() first.")
        
        # Calculate SHAP values for all samples
        shap_values = self.shap_explainer.shap_values(X_sample, nsamples=num_samples)
        
        if isinstance(shap_values, list):
            shap_values = shap_values[0]
        
        # Calculate mean absolute SHAP values
        mean_abs_shap = np.mean(np.abs(shap_values), axis=0)
        
        # Create importance dictionary
        importance = {}
        for name, value in zip(self.feature_names, mean_abs_shap):
            importance[name] = float(value)
        
        # Sort by importance
        importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))
        
        # Normalize to percentages
        total = sum(importance.values())
        importance_pct = {k: v / total for k, v in importance.items()}
        
        return {
            'raw_importance': importance,
            'percentage_importance': importance_pct,
            'method': 'SHAP (mean |SHAP value|)'
        }
    
    def generate_shap_plot(self, instance: np.ndarray, num_samples: int = 100) -> str:
        """
        Generate a SHAP waterfall plot as base64 image.
        
        Returns:
            Base64 encoded PNG image
        """
        if self.shap_explainer is None:
            raise ValueError("SHAP explainer not initialized.")
        
        if instance.ndim == 1:
            instance = instance.reshape(1, -1)
        
        shap_values = self.shap_explainer.shap_values(instance, nsamples=num_samples)
        
        if isinstance(shap_values, list):
            shap_values = shap_values[0]
        
        # Create plot
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Create horizontal bar chart
        values = shap_values.flatten()
        sorted_idx = np.argsort(np.abs(values))[::-1][:10]  # Top 10 features
        
        colors = ['red' if v > 0 else 'blue' for v in values[sorted_idx]]
        
        y_pos = np.arange(len(sorted_idx))
        ax.barh(y_pos, values[sorted_idx], color=colors, alpha=0.7)
        ax.set_yticks(y_pos)
        ax.set_yticklabels([self.feature_names[i] for i in sorted_idx])
        ax.set_xlabel('SHAP Value (impact on prediction)')
        ax.set_title('Feature Contributions to Prediction')
        ax.axvline(x=0, color='black', linestyle='-', linewidth=0.5)
        
        # Add legend
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor='red', alpha=0.7, label='Increases failure risk'),
            Patch(facecolor='blue', alpha=0.7, label='Decreases failure risk')
        ]
        ax.legend(handles=legend_elements, loc='lower right')
        
        plt.tight_layout()
        
        # Convert to base64
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.getvalue()).decode()
        plt.close(fig)
        
        return image_base64
    
    def generate_lime_plot(self, instance: np.ndarray, num_features: int = 10) -> str:
        """
        Generate a LIME explanation plot as base64 image.
        
        Returns:
            Base64 encoded PNG image
        """
        if self.lime_explainer is None:
            raise ValueError("LIME explainer not initialized.")
        
        if instance.ndim > 1:
            instance = instance.flatten()
        
        predict_fn = self._get_predict_proba_function()
        
        explanation = self.lime_explainer.explain_instance(
            instance,
            predict_fn,
            num_features=num_features
        )
        
        # Generate plot
        fig = explanation.as_pyplot_figure()
        fig.set_size_inches(10, 6)
        plt.tight_layout()
        
        # Convert to base64
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.getvalue()).decode()
        plt.close(fig)
        
        return image_base64
    
    def explain_prediction(
        self, 
        instance: np.ndarray, 
        methods: List[str] = ['shap', 'lime'],
        include_plots: bool = False
    ) -> Dict:
        """
        Generate comprehensive explanation using multiple methods.
        
        Args:
            instance: Single instance to explain
            methods: List of methods to use ('shap', 'lime')
            include_plots: Whether to include base64 encoded plots
        
        Returns:
            Combined explanation dictionary
        """
        result = {
            'explanations': {}
        }
        
        if 'shap' in methods and self.shap_explainer is not None:
            result['explanations']['shap'] = self.explain_shap(instance)
            if include_plots:
                result['explanations']['shap']['plot'] = self.generate_shap_plot(instance)
        
        if 'lime' in methods and self.lime_explainer is not None:
            result['explanations']['lime'] = self.explain_lime(instance)
            if include_plots:
                result['explanations']['lime']['plot'] = self.generate_lime_plot(instance)
        
        # Combine top contributors from both methods
        if 'shap' in result['explanations']:
            result['top_contributors'] = result['explanations']['shap'].get('top_contributors', {})
        
        return result
