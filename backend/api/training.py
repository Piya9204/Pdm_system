"""
Model Training API endpoints.
Handles training ML models and managing trained models.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from datetime import datetime
import os
import json
import numpy as np
import threading

from database.models import db, Dataset, TrainedModel

training_bp = Blueprint('training', __name__, url_prefix='/api/models')

# Track training jobs in progress
_training_jobs = {}
_training_lock = threading.Lock()


def get_models_dir():
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')


@training_bp.route('', methods=['GET'])
@jwt_required()
def list_models():
    """List all trained models."""
    models = TrainedModel.query.order_by(TrainedModel.created_at.desc()).all()
    
    return jsonify({
        'success': True,
        'models': [m.to_dict() for m in models],
        'total': len(models)
    }), 200


@training_bp.route('/train', methods=['POST'])
@jwt_required()
def train_model():
    """
    Train a new ML model.
    
    Expected JSON:
    {
        "model_type": "random_forest",  // random_forest, svm, lstm
        "dataset_id": 1,  // ID of preprocessed dataset
        "name": "RF Model v1",  // Optional custom name
        "hyperparameters": {  // Optional model-specific params
            "n_estimators": 100,
            "max_depth": 10
        }
    }
    """
    from ml_engine.models import ModelTrainer
    from ml_engine.preprocessor import DataPreprocessor
    
    current_user_id = get_jwt_identity()
    claims = get_jwt()
    
    # Only admins and engineers can train models
    if claims.get('role') not in ['admin', 'engineer']:
        return jsonify({'success': False, 'error': 'Insufficient permissions'}), 403
    
    data = request.get_json()
    
    # Validate model type
    model_type = data.get('model_type', 'random_forest')
    if model_type not in ModelTrainer.SUPPORTED_MODELS:
        return jsonify({
            'success': False, 
            'error': f'Invalid model type. Supported: {ModelTrainer.SUPPORTED_MODELS}'
        }), 400
    
    # Get dataset
    dataset_id = data.get('dataset_id')
    if not dataset_id:
        return jsonify({'success': False, 'error': 'dataset_id is required'}), 400
    
    dataset = Dataset.query.get(dataset_id)
    if not dataset:
        return jsonify({'success': False, 'error': 'Dataset not found'}), 404
    
    if not dataset.is_preprocessed:
        return jsonify({'success': False, 'error': 'Dataset must be preprocessed first'}), 400
    
    # Find preprocessed data file
    processed_folder = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'processed')
    processed_files = [f for f in os.listdir(processed_folder) if f.startswith(f'processed_{dataset_id}_')]
    
    if not processed_files:
        return jsonify({'success': False, 'error': 'Preprocessed data not found. Please preprocess the dataset again.'}), 404
    
    # Use most recent preprocessed file
    processed_files.sort(reverse=True)
    processed_path = os.path.join(processed_folder, processed_files[0])
    
    try:
        # Load preprocessed data
        npz_data = np.load(processed_path)
        X_train = npz_data['X_train']
        X_test = npz_data['X_test']
        y_train = npz_data['y_train']
        y_test = npz_data['y_test']
        
        # Initialize trainer
        trainer = ModelTrainer(model_type)
        
        # Get hyperparameters
        hyperparams = data.get('hyperparameters', {})
        
        # Train the model
        training_report = trainer.train(
            X_train, y_train,
            X_val=X_test, y_val=y_test,
            **hyperparams
        )
        
        # Evaluate the model
        metrics = trainer.evaluate(X_test, y_test)
        
        # Save the model
        models_dir = get_models_dir()
        os.makedirs(models_dir, exist_ok=True)
        
        model_filename = f'{model_type}_model'
        if model_type == 'lstm':
            model_path = os.path.join(models_dir, f'{model_filename}.h5')
        else:
            model_path = os.path.join(models_dir, f'{model_filename}.pkl')
        
        trainer.save(model_path)
        
        # Custom name for the model
        model_name = data.get('name', f'{model_type.upper()} - {datetime.now().strftime("%Y-%m-%d %H:%M")}')
        
        # Save to database
        trained_model = TrainedModel(
            name=model_name,
            model_type=model_type,
            file_path=model_path,
            dataset_id=dataset_id,
            training_samples=len(y_train),
            training_time_seconds=training_report.get('training_time_seconds'),
            accuracy=metrics.get('accuracy'),
            precision=metrics.get('precision'),
            recall=metrics.get('recall'),
            f1_score=metrics.get('f1_score'),
            roc_auc=metrics.get('roc_auc'),
            trained_by=current_user_id
        )
        
        db.session.add(trained_model)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'{model_type} model trained successfully',
            'model': trained_model.to_dict(),
            'training_report': training_report,
            'metrics': {
                'accuracy': metrics.get('accuracy'),
                'precision': metrics.get('precision'),
                'recall': metrics.get('recall'),
                'f1_score': metrics.get('f1_score'),
                'roc_auc': metrics.get('roc_auc'),
                'confusion_matrix': metrics.get('confusion_matrix')
            }
        }), 201
        
    except Exception as e:
        import traceback
        return jsonify({
            'success': False, 
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@training_bp.route('/<int:model_id>', methods=['GET'])
@jwt_required()
def get_model(model_id):
    """Get information about a specific trained model."""
    model = TrainedModel.query.get(model_id)
    
    if not model:
        return jsonify({'success': False, 'error': 'Model not found'}), 404
    
    return jsonify({
        'success': True,
        'model': model.to_dict()
    }), 200


@training_bp.route('/<int:model_id>/metrics', methods=['GET'])
@jwt_required()
def get_model_metrics(model_id):
    """Get detailed metrics for a trained model."""
    model = TrainedModel.query.get(model_id)
    
    if not model:
        return jsonify({'success': False, 'error': 'Model not found'}), 404
    
    # Try to load additional metrics from the model file
    meta_path = model.file_path.replace('.pkl', '_meta.json').replace('.h5', '_meta.json')
    
    additional_metrics = {}
    if os.path.exists(meta_path):
        with open(meta_path, 'r') as f:
            meta = json.load(f)
            additional_metrics = meta.get('metrics', {})
    
    return jsonify({
        'success': True,
        'model_id': model_id,
        'model_type': model.model_type,
        'metrics': {
            'accuracy': model.accuracy,
            'precision': model.precision,
            'recall': model.recall,
            'f1_score': model.f1_score,
            'roc_auc': model.roc_auc,
            **additional_metrics
        }
    }), 200


@training_bp.route('/<int:model_id>/activate', methods=['POST'])
@jwt_required()
def activate_model(model_id):
    """Set a model as the active model for predictions."""
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'engineer']:
        return jsonify({'success': False, 'error': 'Insufficient permissions'}), 403
    
    model = TrainedModel.query.get(model_id)
    
    if not model:
        return jsonify({'success': False, 'error': 'Model not found'}), 404
    
    # Deactivate all other models of the same type
    TrainedModel.query.filter_by(model_type=model.model_type).update({'is_active': False})
    
    # Activate this model
    model.is_active = True
    db.session.commit()
    
    # Reload the prediction engine with the new model
    from api.predictions import _prediction_engine
    if _prediction_engine is not None:
        try:
            _prediction_engine.load_model(model.model_type)
        except:
            pass
    
    return jsonify({
        'success': True,
        'message': f'Model {model.name} is now active',
        'model': model.to_dict()
    }), 200


@training_bp.route('/<int:model_id>', methods=['DELETE'])
@jwt_required()
def delete_model(model_id):
    """Delete a trained model."""
    claims = get_jwt()
    if claims.get('role') != 'admin':
        return jsonify({'success': False, 'error': 'Admin access required'}), 403
    
    model = TrainedModel.query.get(model_id)
    
    if not model:
        return jsonify({'success': False, 'error': 'Model not found'}), 404
    
    # Delete model files
    if os.path.exists(model.file_path):
        os.remove(model.file_path)
    
    meta_path = model.file_path.replace('.pkl', '_meta.json').replace('.h5', '_meta.json')
    if os.path.exists(meta_path):
        os.remove(meta_path)
    
    # Delete from database
    db.session.delete(model)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Model deleted successfully'
    }), 200


@training_bp.route('/compare', methods=['GET'])
@jwt_required()
def compare_models():
    """Compare all trained models side by side."""
    models = TrainedModel.query.order_by(TrainedModel.created_at.desc()).all()
    
    comparison = []
    for model in models:
        comparison.append({
            'id': model.id,
            'name': model.name,
            'type': model.model_type,
            'is_active': model.is_active,
            'accuracy': model.accuracy,
            'precision': model.precision,
            'recall': model.recall,
            'f1_score': model.f1_score,
            'roc_auc': model.roc_auc,
            'training_time': model.training_time_seconds,
            'created_at': model.created_at.isoformat() if model.created_at else None
        })
    
    # Find best model by each metric
    best_by_metric = {}
    for metric in ['accuracy', 'precision', 'recall', 'f1_score', 'roc_auc']:
        valid_models = [m for m in comparison if m.get(metric) is not None]
        if valid_models:
            best = max(valid_models, key=lambda x: x[metric])
            best_by_metric[metric] = {
                'model_id': best['id'],
                'model_name': best['name'],
                'value': best[metric]
            }
    
    return jsonify({
        'success': True,
        'models': comparison,
        'best_by_metric': best_by_metric,
        'total': len(comparison)
    }), 200


@training_bp.route('/feature-importance/<int:model_id>', methods=['GET'])
@jwt_required()
def get_feature_importance(model_id):
    """Get feature importance for a Random Forest model."""
    from ml_engine.models import ModelTrainer
    from ml_engine.preprocessor import DataPreprocessor
    
    model = TrainedModel.query.get(model_id)
    
    if not model:
        return jsonify({'success': False, 'error': 'Model not found'}), 404
    
    if model.model_type != 'random_forest':
        return jsonify({
            'success': False, 
            'error': 'Feature importance only available for Random Forest models'
        }), 400
    
    try:
        # Load the model
        trainer = ModelTrainer('random_forest')
        trainer.load(model.file_path)
        
        # Load preprocessor to get feature names
        preprocessor = DataPreprocessor()
        preprocessor_path = os.path.join(get_models_dir(), 'preprocessor.pkl')
        preprocessor.load(preprocessor_path)
        
        # Get feature importance
        importance = trainer.get_feature_importance(preprocessor.feature_names)
        
        return jsonify({
            'success': True,
            'model_id': model_id,
            'feature_importance': importance
        }), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
