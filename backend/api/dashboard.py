"""
Dashboard API endpoints.
Provides aggregated data for the main dashboard.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from datetime import datetime, timedelta
from sqlalchemy import func
import random

from database.models import db, Machine, Prediction, Alert, TrainedModel

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/api/dashboard')


@dashboard_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    """
    Get main KPI statistics for dashboard.
    
    Returns:
    - Total machines
    - High-risk alerts count
    - Model accuracy (active model)
    - Estimated cost saved
    """
    # Total machines
    total_machines = Machine.query.count()
    
    # High-risk alerts (critical + high severity, unacknowledged)
    high_risk_alerts = Alert.query.filter(
        Alert.is_acknowledged == False,
        Alert.severity.in_(['critical', 'high'])
    ).count()
    
    # Get active model accuracy
    active_model = TrainedModel.query.filter_by(is_active=True).first()
    model_accuracy = active_model.accuracy if active_model else None
    
    # Calculate estimated cost saved
    # Based on predictions that caught failures before they happened
    total_predictions = Prediction.query.count()
    failure_predictions = Prediction.query.filter_by(prediction='FAIL').count()
    
    # Assume each caught failure saves ₹5-10 lakhs
    # This is a simplified calculation for demo purposes
    avg_savings_per_failure = 750000  # ₹7.5 lakhs average
    estimated_savings = failure_predictions * avg_savings_per_failure * 0.7  # 70% of predicted failures caught in time
    
    return jsonify({
        'success': True,
        'stats': {
            'total_machines': total_machines,
            'high_risk_alerts': high_risk_alerts,
            'model_accuracy': round(model_accuracy * 100, 1) if model_accuracy else None,
            'estimated_cost_saved': round(estimated_savings),
            'total_predictions': total_predictions,
            'failures_predicted': failure_predictions
        }
    }), 200


@dashboard_bp.route('/machine-health', methods=['GET'])
@jwt_required()
def get_machine_health():
    """Get health status overview of all machines."""
    machines = Machine.query.all()
    
    health_data = []
    for machine in machines:
        # Calculate health score based on latest readings
        health_score = calculate_health_score(machine)
        
        health_data.append({
            'id': machine.id,
            'machine_id': machine.machine_id,
            'name': machine.name,
            'status': machine.status,
            'health_score': health_score,
            'latest_readings': {
                'vibration': machine.latest_vibration,
                'temperature': machine.latest_temperature,
                'pressure': machine.latest_pressure,
                'rpm': machine.latest_rpm,
                'timestamp': machine.latest_reading_at.isoformat() if machine.latest_reading_at else None
            }
        })
    
    # Summary
    status_summary = {
        'healthy': sum(1 for m in health_data if m['status'] == 'healthy'),
        'warning': sum(1 for m in health_data if m['status'] == 'warning'),
        'critical': sum(1 for m in health_data if m['status'] == 'critical'),
        'maintenance': sum(1 for m in health_data if m['status'] == 'maintenance')
    }
    
    return jsonify({
        'success': True,
        'machines': health_data,
        'summary': status_summary
    }), 200


def calculate_health_score(machine):
    """Calculate a health score (0-100) based on sensor readings."""
    if not machine.latest_vibration:
        return None
    
    score = 100.0
    
    # Vibration impact (0-0.5 good, 0.5-0.8 warning, >0.8 critical)
    if machine.latest_vibration:
        if machine.latest_vibration > 0.8:
            score -= 40
        elif machine.latest_vibration > 0.6:
            score -= 25
        elif machine.latest_vibration > 0.5:
            score -= 10
    
    # Temperature impact (45-70 good, 70-80 warning, >80 critical)
    if machine.latest_temperature:
        if machine.latest_temperature > 85:
            score -= 35
        elif machine.latest_temperature > 75:
            score -= 20
        elif machine.latest_temperature > 70:
            score -= 10
    
    # Pressure impact (45-60 good, 60-70 warning, >70 critical)
    if machine.latest_pressure:
        if machine.latest_pressure > 75:
            score -= 15
        elif machine.latest_pressure > 65:
            score -= 8
        elif machine.latest_pressure > 60:
            score -= 3
    
    # RPM impact (1400-1550 good, otherwise warning)
    if machine.latest_rpm:
        if machine.latest_rpm > 1650 or machine.latest_rpm < 1350:
            score -= 10
        elif machine.latest_rpm > 1600 or machine.latest_rpm < 1380:
            score -= 5
    
    return max(0, min(100, round(score)))


@dashboard_bp.route('/trends', methods=['GET'])
@jwt_required()
def get_sensor_trends():
    """
    Get sensor reading trends over time.
    
    Query params:
    - machine_id: Filter by machine (optional)
    - hours: Number of hours to look back (default 24)
    """
    machine_id = request.args.get('machine_id', type=int)
    hours = request.args.get('hours', 24, type=int)
    hours = min(hours, 168)  # Max 1 week
    
    # Since we don't have real-time sensor data storage,
    # we'll generate sample trend data based on predictions
    time_from = datetime.utcnow() - timedelta(hours=hours)
    
    query = Prediction.query.filter(Prediction.created_at >= time_from)
    
    if machine_id:
        query = query.filter_by(machine_id=machine_id)
    
    predictions = query.order_by(Prediction.created_at).all()
    
    # Group data by hour
    trend_data = {}
    for pred in predictions:
        hour_key = pred.created_at.strftime('%Y-%m-%d %H:00')
        if hour_key not in trend_data:
            trend_data[hour_key] = {
                'timestamp': hour_key,
                'vibration': [],
                'temperature': [],
                'pressure': [],
                'rpm': []
            }
        trend_data[hour_key]['vibration'].append(pred.vibration)
        trend_data[hour_key]['temperature'].append(pred.temperature)
        trend_data[hour_key]['pressure'].append(pred.pressure)
        trend_data[hour_key]['rpm'].append(pred.rpm)
    
    # Calculate averages
    trends = []
    for hour_key, data in sorted(trend_data.items()):
        trends.append({
            'timestamp': data['timestamp'],
            'vibration': sum(data['vibration']) / len(data['vibration']) if data['vibration'] else 0,
            'temperature': sum(data['temperature']) / len(data['temperature']) if data['temperature'] else 0,
            'pressure': sum(data['pressure']) / len(data['pressure']) if data['pressure'] else 0,
            'rpm': sum(data['rpm']) / len(data['rpm']) if data['rpm'] else 0
        })
    
    # If no prediction data, generate sample data
    if not trends:
        trends = generate_sample_trends(hours)
    
    return jsonify({
        'success': True,
        'trends': trends,
        'time_range': {
            'from': time_from.isoformat(),
            'to': datetime.utcnow().isoformat()
        }
    }), 200


def generate_sample_trends(hours):
    """Generate sample trend data for demo purposes."""
    trends = []
    now = datetime.utcnow()
    
    for i in range(hours, 0, -1):
        timestamp = now - timedelta(hours=i)
        
        # Base values with some variation
        base_vibration = 0.35 + random.uniform(-0.1, 0.1)
        base_temp = 62 + random.uniform(-5, 10)
        base_pressure = 52 + random.uniform(-3, 5)
        base_rpm = 1480 + random.uniform(-30, 30)
        
        # Add a simulated anomaly every ~20 hours
        if i % 20 < 3:
            base_vibration += 0.2
            base_temp += 10
        
        trends.append({
            'timestamp': timestamp.strftime('%Y-%m-%d %H:00'),
            'vibration': round(base_vibration, 3),
            'temperature': round(base_temp, 1),
            'pressure': round(base_pressure, 1),
            'rpm': round(base_rpm, 0)
        })
    
    return trends


@dashboard_bp.route('/recent-alerts', methods=['GET'])
@jwt_required()
def get_recent_alerts():
    """Get recent alerts for the dashboard alert feed."""
    limit = request.args.get('limit', 10, type=int)
    limit = min(limit, 50)
    
    alerts = Alert.query.order_by(Alert.created_at.desc()).limit(limit).all()
    
    alert_list = []
    for alert in alerts:
        alert_dict = alert.to_dict()
        machine = Machine.query.get(alert.machine_id)
        if machine:
            alert_dict['machine_code'] = machine.machine_id
            alert_dict['machine_name'] = machine.name
        alert_list.append(alert_dict)
    
    return jsonify({
        'success': True,
        'alerts': alert_list
    }), 200


@dashboard_bp.route('/prediction-summary', methods=['GET'])
@jwt_required()
def get_prediction_summary():
    """Get summary of recent predictions."""
    hours = request.args.get('hours', 24, type=int)
    time_from = datetime.utcnow() - timedelta(hours=hours)
    
    # Get predictions in time range
    predictions = Prediction.query.filter(Prediction.created_at >= time_from).all()
    
    total = len(predictions)
    failures = sum(1 for p in predictions if p.prediction == 'FAIL')
    healthy = total - failures
    
    # Average probability for failure predictions
    failure_probs = [p.probability for p in predictions if p.prediction == 'FAIL']
    avg_failure_prob = sum(failure_probs) / len(failure_probs) if failure_probs else 0
    
    # High confidence predictions
    high_confidence = sum(1 for p in predictions if p.confidence == 'HIGH')
    
    return jsonify({
        'success': True,
        'summary': {
            'total_predictions': total,
            'failures_predicted': failures,
            'healthy_predicted': healthy,
            'failure_rate': failures / total if total > 0 else 0,
            'avg_failure_probability': round(avg_failure_prob, 3),
            'high_confidence_predictions': high_confidence
        },
        'time_range_hours': hours
    }), 200


@dashboard_bp.route('/cost-analysis', methods=['GET'])
@jwt_required()
def get_cost_analysis():
    """
    Get cost-benefit analysis comparing reactive vs predictive maintenance.
    """
    # Cost assumptions (can be made configurable)
    UNPLANNED_DOWNTIME_COST_PER_HOUR = 100000  # ₹1 lakh per hour
    PLANNED_MAINTENANCE_COST = 50000  # ₹50,000 per scheduled maintenance
    AVERAGE_UNPLANNED_DOWNTIME_HOURS = 8
    AVERAGE_PLANNED_MAINTENANCE_HOURS = 2
    
    # Get failure predictions
    total_predictions = Prediction.query.count()
    failure_predictions = Prediction.query.filter_by(prediction='FAIL').count()
    
    # Assume 70% of predicted failures would have occurred without intervention
    estimated_prevented_failures = int(failure_predictions * 0.7)
    
    # Reactive maintenance costs (if we didn't predict)
    reactive_cost = estimated_prevented_failures * (
        UNPLANNED_DOWNTIME_COST_PER_HOUR * AVERAGE_UNPLANNED_DOWNTIME_HOURS
    )
    
    # Predictive maintenance costs
    predictive_cost = estimated_prevented_failures * PLANNED_MAINTENANCE_COST
    
    # Time saved
    reactive_hours = estimated_prevented_failures * AVERAGE_UNPLANNED_DOWNTIME_HOURS
    predictive_hours = estimated_prevented_failures * AVERAGE_PLANNED_MAINTENANCE_HOURS
    hours_saved = reactive_hours - predictive_hours
    
    # Net savings
    net_savings = reactive_cost - predictive_cost
    
    # ROI calculation
    # Assume system implementation cost of ₹10 lakhs
    implementation_cost = 1000000
    roi_percentage = ((net_savings - implementation_cost) / implementation_cost) * 100 if implementation_cost > 0 else 0
    
    return jsonify({
        'success': True,
        'cost_analysis': {
            'reactive_maintenance': {
                'estimated_failures': estimated_prevented_failures,
                'cost_per_failure': UNPLANNED_DOWNTIME_COST_PER_HOUR * AVERAGE_UNPLANNED_DOWNTIME_HOURS,
                'total_cost': reactive_cost,
                'total_downtime_hours': reactive_hours
            },
            'predictive_maintenance': {
                'planned_maintenances': estimated_prevented_failures,
                'cost_per_maintenance': PLANNED_MAINTENANCE_COST,
                'total_cost': predictive_cost,
                'total_maintenance_hours': predictive_hours
            },
            'savings': {
                'cost_saved': net_savings,
                'hours_saved': hours_saved,
                'roi_percentage': round(roi_percentage, 1)
            },
            'assumptions': {
                'unplanned_downtime_cost_per_hour': UNPLANNED_DOWNTIME_COST_PER_HOUR,
                'planned_maintenance_cost': PLANNED_MAINTENANCE_COST,
                'avg_unplanned_downtime_hours': AVERAGE_UNPLANNED_DOWNTIME_HOURS,
                'avg_planned_maintenance_hours': AVERAGE_PLANNED_MAINTENANCE_HOURS
            }
        }
    }), 200
