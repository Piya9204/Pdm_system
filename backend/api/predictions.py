"""
Prediction API endpoints.
Handles making predictions and retrieving prediction history.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
import json
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import db, Machine, Prediction, Alert

predictions_bp = Blueprint('predictions', __name__, url_prefix='/api')

# Global prediction engine (loaded on first use)
_prediction_engine = None
_explainer = None


def get_prediction_engine():
    """Lazy load the prediction engine."""
    global _prediction_engine
    if _prediction_engine is None:
        from ml_engine.models import PredictionEngine
        _prediction_engine = PredictionEngine(model_dir='models')
        
        # Try to load the default model
        try:
            _prediction_engine.load_model('random_forest')
        except FileNotFoundError:
            pass  # No model trained yet
    
    return _prediction_engine


def get_explainer():
    """Lazy load the XAI explainer."""
    global _explainer
    if _explainer is None:
        try:
            engine = get_prediction_engine()
            if engine.active_model is not None:
                from ml_engine.explainer import XAIExplainer
                _explainer = XAIExplainer(
                    engine.active_model.model,
                    engine.preprocessor.feature_names,
                    engine.active_model_type
                )
        except:
            pass
    return _explainer


@predictions_bp.route('/predict', methods=['POST'])
@jwt_required()
def make_prediction():
    """
    Make a failure prediction based on sensor readings.
    
    Expected JSON:
    {
        "machine_id": "A-01",  // or machine database ID
        "vibration": 0.85,
        "temperature": 78.5,
        "pressure": 55.2,
        "rpm": 1520
    }
    """
    data = request.get_json()
    current_user_id = get_jwt_identity()
    
    # Validate required sensor fields
    required_sensors = ['vibration', 'temperature', 'pressure', 'rpm']
    for sensor in required_sensors:
        if sensor not in data:
            return jsonify({'success': False, 'error': f'Missing required sensor: {sensor}'}), 400
    
    # Get machine (optional but recommended)
    machine = None
    machine_db_id = None
    if 'machine_id' in data:
        # Try to find by machine_id code (e.g., "A-01")
        if isinstance(data['machine_id'], str):
            machine = Machine.query.filter_by(machine_id=data['machine_id']).first()
        else:
            machine = Machine.query.get(data['machine_id'])
        
        if machine:
            machine_db_id = machine.id
    
    # Prepare sensor data
    sensor_data = {
        'vibration': float(data['vibration']),
        'temperature': float(data['temperature']),
        'pressure': float(data['pressure']),
        'rpm': float(data['rpm'])
    }
    
    # Get prediction engine
    engine = get_prediction_engine()
    
    if engine.active_model is None:
        # No model loaded - use rule-based prediction as fallback
        prediction_result = rule_based_prediction(sensor_data)
    else:
        try:
            prediction_result = engine.predict(sensor_data)
        except Exception as e:
            return jsonify({'success': False, 'error': f'Prediction failed: {str(e)}'}), 500
    
    # Get explanation if available
    contributing_factors = {}
    try:
        explainer = get_explainer()
        if explainer is not None:
            X = engine.preprocessor.prepare_single_prediction(sensor_data)
            explanation = explainer.explain_shap(X)
            contributing_factors = explanation.get('top_contributors', {})
    except Exception as e:
        contributing_factors = estimate_contributions(sensor_data)
    
    if not contributing_factors:
        contributing_factors = estimate_contributions(sensor_data)
    
    # Save prediction to database
    prediction_record = Prediction(
        machine_id=machine_db_id,
        user_id=current_user_id,
        vibration=sensor_data['vibration'],
        temperature=sensor_data['temperature'],
        pressure=sensor_data['pressure'],
        rpm=sensor_data['rpm'],
        prediction=prediction_result['prediction'],
        probability=prediction_result['probability'],
        confidence=prediction_result['confidence'],
        time_to_failure_hours=prediction_result.get('time_to_failure_hours'),
        recommendation=prediction_result['recommendation'],
        model_type=prediction_result.get('model_type', 'rule_based'),
        contributing_factors=json.dumps(contributing_factors)
    )
    
    db.session.add(prediction_record)
    
    # Update machine status and create alert if needed
    if machine and prediction_result['prediction'] == 'FAIL':
        if prediction_result['probability'] > 0.8:
            machine.status = 'critical'
            severity = 'critical'
        elif prediction_result['probability'] > 0.6:
            machine.status = 'warning'
            severity = 'high'
        else:
            machine.status = 'warning'
            severity = 'medium'
        
        # Create alert
        alert = Alert(
            machine_id=machine.id,
            severity=severity,
            title=f'Failure Predicted: {machine.machine_id}',
            message=f"{prediction_result['recommendation']}. Probability: {prediction_result['probability']*100:.1f}%"
        )
        db.session.add(alert)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'prediction': {
            'id': prediction_record.id,
            'result': prediction_result['prediction'],
            'probability': prediction_result['probability'],
            'confidence': prediction_result['confidence'],
            'time_to_failure_hours': prediction_result.get('time_to_failure_hours'),
            'recommendation': prediction_result['recommendation'],
            'contributing_factors': contributing_factors,
            'model_type': prediction_result.get('model_type', 'rule_based')
        },
        'timestamp': datetime.utcnow().isoformat()
    }), 200


def rule_based_prediction(sensor_data: dict) -> dict:
    """
    Fallback rule-based prediction when no ML model is available.
    Uses domain knowledge about sensor thresholds.
    """
    vibration = sensor_data['vibration']
    temperature = sensor_data['temperature']
    pressure = sensor_data['pressure']
    rpm = sensor_data['rpm']
    
    # Calculate risk score based on thresholds
    risk_score = 0.0
    
    # Vibration risk
    if vibration > 0.8:
        risk_score += 0.35
    elif vibration > 0.6:
        risk_score += 0.2
    elif vibration > 0.5:
        risk_score += 0.1
    
    # Temperature risk
    if temperature > 85:
        risk_score += 0.3
    elif temperature > 75:
        risk_score += 0.15
    elif temperature > 70:
        risk_score += 0.05
    
    # Pressure risk
    if pressure > 70:
        risk_score += 0.2
    elif pressure > 60:
        risk_score += 0.1
    
    # RPM risk
    if rpm > 1600:
        risk_score += 0.15
    elif rpm > 1550:
        risk_score += 0.05
    
    # Determine prediction
    probability = min(risk_score, 1.0)
    prediction = 'FAIL' if probability > 0.5 else 'HEALTHY'
    
    # Confidence based on how clear the decision is
    if probability > 0.8 or probability < 0.2:
        confidence = 'HIGH'
    elif probability > 0.65 or probability < 0.35:
        confidence = 'MEDIUM'
    else:
        confidence = 'LOW'
    
    # Time to failure estimate
    if prediction == 'FAIL':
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
        'prediction': prediction,
        'probability': probability,
        'confidence': confidence,
        'time_to_failure_hours': time_to_failure,
        'recommendation': recommendation,
        'model_type': 'rule_based'
    }


def estimate_contributions(sensor_data: dict) -> dict:
    """Estimate sensor contributions based on deviation from normal ranges."""
    normal_ranges = {
        'vibration': (0.1, 0.5),
        'temperature': (45, 70),
        'pressure': (45, 60),
        'rpm': (1400, 1550)
    }
    
    deviations = {}
    for sensor, value in sensor_data.items():
        if sensor in normal_ranges:
            low, high = normal_ranges[sensor]
            if value > high:
                deviation = (value - high) / (high - low)
            elif value < low:
                deviation = (low - value) / (high - low)
            else:
                deviation = 0
            deviations[sensor] = max(0, min(1, deviation))
    
    # Normalize to percentages
    total = sum(deviations.values())
    if total > 0:
        contributions = {k: v / total for k, v in deviations.items()}
    else:
        contributions = {k: 0.25 for k in sensor_data.keys() if k in normal_ranges}
    
    return contributions


@predictions_bp.route('/predict/batch', methods=['POST'])
@jwt_required()
def batch_prediction():
    """
    Make predictions for multiple sensor readings from uploaded file.
    
    Expected: multipart/form-data with 'file' field (CSV)
    """
    import pandas as pd
    
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    
    if not file.filename.endswith('.csv'):
        return jsonify({'success': False, 'error': 'Only CSV files are supported'}), 400
    
    try:
        df = pd.read_csv(file)
    except Exception as e:
        return jsonify({'success': False, 'error': f'Failed to read CSV: {str(e)}'}), 400
    
    # Validate required columns
    required_cols = ['vibration', 'temperature', 'pressure', 'rpm']
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        return jsonify({'success': False, 'error': f'Missing columns: {missing}'}), 400
    
    # Make predictions
    engine = get_prediction_engine()
    results = []
    
    for idx, row in df.iterrows():
        sensor_data = {
            'vibration': float(row['vibration']),
            'temperature': float(row['temperature']),
            'pressure': float(row['pressure']),
            'rpm': float(row['rpm'])
        }
        
        if engine.active_model is None:
            prediction = rule_based_prediction(sensor_data)
        else:
            prediction = engine.predict(sensor_data)
        
        results.append({
            'index': idx,
            'machine_id': row.get('machine_id', 'unknown'),
            'prediction': prediction['prediction'],
            'probability': prediction['probability'],
            'confidence': prediction['confidence']
        })
    
    # Summary statistics
    fail_count = sum(1 for r in results if r['prediction'] == 'FAIL')
    healthy_count = len(results) - fail_count
    
    return jsonify({
        'success': True,
        'total_predictions': len(results),
        'summary': {
            'failures_predicted': fail_count,
            'healthy_predicted': healthy_count,
            'failure_rate': fail_count / len(results) if results else 0
        },
        'predictions': results
    }), 200


@predictions_bp.route('/predictions/history', methods=['GET'])
@jwt_required()
def get_prediction_history():
    """Get prediction history with pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    machine_id = request.args.get('machine_id', type=int)
    
    query = Prediction.query.order_by(Prediction.created_at.desc())
    
    if machine_id:
        query = query.filter_by(machine_id=machine_id)
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'success': True,
        'predictions': [p.to_dict() for p in pagination.items],
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': pagination.total,
            'pages': pagination.pages,
            'has_next': pagination.has_next,
            'has_prev': pagination.has_prev
        }
    }), 200


@predictions_bp.route('/predictions/<int:prediction_id>', methods=['GET'])
@jwt_required()
def get_prediction_detail(prediction_id):
    """Get detailed information about a specific prediction."""
    prediction = Prediction.query.get(prediction_id)
    
    if not prediction:
        return jsonify({'success': False, 'error': 'Prediction not found'}), 404
    
    return jsonify({
        'success': True,
        'prediction': prediction.to_dict()
    }), 200
