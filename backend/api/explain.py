"""
Explainable AI (XAI) API endpoints.
Provides explanations for model predictions using SHAP and LIME.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
import os
import json
import numpy as np

explain_bp = Blueprint('explain', __name__, url_prefix='/api/explain')


def get_explainer():
    """Load the XAI explainer with the current active model."""
    from ml_engine.models import PredictionEngine
    from ml_engine.explainer import XAIExplainer
    from ml_engine.preprocessor import DataPreprocessor
    
    models_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')
    
    # Load preprocessor
    preprocessor_path = os.path.join(models_dir, 'preprocessor.pkl')
    if not os.path.exists(preprocessor_path):
        return None, None, "Preprocessor not found. Train a model first."
    
    preprocessor = DataPreprocessor()
    preprocessor.load(preprocessor_path)
    
    # Try to load Random Forest model (best for explanations)
    model_path = os.path.join(models_dir, 'random_forest_model.pkl')
    if not os.path.exists(model_path):
        return None, None, "No trained model found. Train a model first."
    
    from ml_engine.models import ModelTrainer
    trainer = ModelTrainer('random_forest')
    trainer.load(model_path)
    
    # Create explainer
    explainer = XAIExplainer(
        trainer.model,
        preprocessor.feature_names,
        'random_forest'
    )
    
    return explainer, preprocessor, None


def load_background_data():
    """Load background data for SHAP explainer."""
    processed_folder = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), 
        'data', 'processed'
    )
    
    # Find most recent processed file
    if not os.path.exists(processed_folder):
        return None
    
    processed_files = [f for f in os.listdir(processed_folder) if f.endswith('.npz')]
    if not processed_files:
        return None
    
    processed_files.sort(reverse=True)
    npz_data = np.load(os.path.join(processed_folder, processed_files[0]))
    
    return npz_data['X_train']


@explain_bp.route('/shap', methods=['POST'])
@jwt_required()
def explain_with_shap():
    """
    Get SHAP explanation for sensor readings.
    
    Expected JSON:
    {
        "vibration": 0.85,
        "temperature": 78.5,
        "pressure": 55.2,
        "rpm": 1520
    }
    """
    data = request.get_json()
    
    # Validate required fields
    required = ['vibration', 'temperature', 'pressure', 'rpm']
    for field in required:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing field: {field}'}), 400
    
    explainer, preprocessor, error = get_explainer()
    if error:
        return jsonify({'success': False, 'error': error}), 400
    
    try:
        # Prepare input
        sensor_data = {
            'vibration': float(data['vibration']),
            'temperature': float(data['temperature']),
            'pressure': float(data['pressure']),
            'rpm': float(data['rpm'])
        }
        
        X = preprocessor.prepare_single_prediction(sensor_data)
        
        # Load background data for SHAP
        background_data = load_background_data()
        if background_data is None:
            return jsonify({
                'success': False, 
                'error': 'No training data available for SHAP explanation'
            }), 400
        
        # Initialize SHAP explainer
        explainer.initialize_shap(background_data, sample_size=50)
        
        # Get explanation
        include_plot = data.get('include_plot', False)
        explanation = explainer.explain_shap(X)
        
        if include_plot:
            explanation['plot'] = explainer.generate_shap_plot(X)
        
        return jsonify({
            'success': True,
            'explanation': explanation
        }), 200
        
    except Exception as e:
        import traceback
        return jsonify({
            'success': False, 
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@explain_bp.route('/lime', methods=['POST'])
@jwt_required()
def explain_with_lime():
    """
    Get LIME explanation for sensor readings.
    
    Expected JSON:
    {
        "vibration": 0.85,
        "temperature": 78.5,
        "pressure": 55.2,
        "rpm": 1520
    }
    """
    data = request.get_json()
    
    # Validate required fields
    required = ['vibration', 'temperature', 'pressure', 'rpm']
    for field in required:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing field: {field}'}), 400
    
    explainer, preprocessor, error = get_explainer()
    if error:
        return jsonify({'success': False, 'error': error}), 400
    
    try:
        # Prepare input
        sensor_data = {
            'vibration': float(data['vibration']),
            'temperature': float(data['temperature']),
            'pressure': float(data['pressure']),
            'rpm': float(data['rpm'])
        }
        
        X = preprocessor.prepare_single_prediction(sensor_data)
        
        # Load training data for LIME
        background_data = load_background_data()
        if background_data is None:
            return jsonify({
                'success': False, 
                'error': 'No training data available for LIME explanation'
            }), 400
        
        # Initialize LIME explainer
        explainer.initialize_lime(background_data)
        
        # Get explanation
        include_plot = data.get('include_plot', False)
        explanation = explainer.explain_lime(X.flatten())
        
        if include_plot:
            explanation['plot'] = explainer.generate_lime_plot(X.flatten())
        
        return jsonify({
            'success': True,
            'explanation': explanation
        }), 200
        
    except Exception as e:
        import traceback
        return jsonify({
            'success': False, 
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@explain_bp.route('/features', methods=['GET'])
@jwt_required()
def get_feature_importance():
    """Get global feature importance from the active model."""
    explainer, preprocessor, error = get_explainer()
    if error:
        return jsonify({'success': False, 'error': error}), 400
    
    try:
        # For Random Forest, we can get feature importance directly
        from ml_engine.models import ModelTrainer
        models_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')
        
        model_path = os.path.join(models_dir, 'random_forest_model.pkl')
        trainer = ModelTrainer('random_forest')
        trainer.load(model_path)
        
        importance = trainer.get_feature_importance(preprocessor.feature_names)
        
        return jsonify({
            'success': True,
            'feature_importance': importance,
            'feature_names': preprocessor.feature_names
        }), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@explain_bp.route('/combined', methods=['POST'])
@jwt_required()
def get_combined_explanation():
    """
    Get combined explanation using both SHAP and LIME.
    
    Expected JSON:
    {
        "vibration": 0.85,
        "temperature": 78.5,
        "pressure": 55.2,
        "rpm": 1520,
        "include_plots": false
    }
    """
    data = request.get_json()
    
    # Validate required fields
    required = ['vibration', 'temperature', 'pressure', 'rpm']
    for field in required:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing field: {field}'}), 400
    
    explainer, preprocessor, error = get_explainer()
    if error:
        return jsonify({'success': False, 'error': error}), 400
    
    try:
        # Prepare input
        sensor_data = {
            'vibration': float(data['vibration']),
            'temperature': float(data['temperature']),
            'pressure': float(data['pressure']),
            'rpm': float(data['rpm'])
        }
        
        X = preprocessor.prepare_single_prediction(sensor_data)
        
        # Load training data
        background_data = load_background_data()
        if background_data is None:
            return jsonify({
                'success': False, 
                'error': 'No training data available'
            }), 400
        
        # Initialize both explainers
        explainer.initialize_shap(background_data, sample_size=50)
        explainer.initialize_lime(background_data)
        
        # Get combined explanation
        include_plots = data.get('include_plots', False)
        explanation = explainer.explain_prediction(
            X,
            methods=['shap', 'lime'],
            include_plots=include_plots
        )
        
        return jsonify({
            'success': True,
            'explanation': explanation
        }), 200
        
    except Exception as e:
        import traceback
        return jsonify({
            'success': False, 
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500
