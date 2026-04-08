"""
Alerts API endpoints.
Handles alert management and notifications.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from datetime import datetime

from database.models import db, Alert, Machine

alerts_bp = Blueprint('alerts', __name__, url_prefix='/api/alerts')


@alerts_bp.route('', methods=['GET'])
@jwt_required()
def list_alerts():
    """List all alerts with pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    severity = request.args.get('severity')
    machine_id = request.args.get('machine_id', type=int)
    
    query = Alert.query.order_by(Alert.created_at.desc())
    
    if severity:
        query = query.filter_by(severity=severity)
    if machine_id:
        query = query.filter_by(machine_id=machine_id)
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # Get machine info for each alert
    alerts_with_machine = []
    for alert in pagination.items:
        alert_dict = alert.to_dict()
        machine = Machine.query.get(alert.machine_id)
        if machine:
            alert_dict['machine_code'] = machine.machine_id
            alert_dict['machine_name'] = machine.name
        alerts_with_machine.append(alert_dict)
    
    return jsonify({
        'success': True,
        'alerts': alerts_with_machine,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': pagination.total,
            'pages': pagination.pages,
            'has_next': pagination.has_next,
            'has_prev': pagination.has_prev
        }
    }), 200


@alerts_bp.route('/active', methods=['GET'])
@jwt_required()
def get_active_alerts():
    """Get all unacknowledged alerts."""
    alerts = Alert.query.filter_by(is_acknowledged=False)\
        .order_by(Alert.created_at.desc())\
        .all()
    
    # Group by severity
    by_severity = {
        'critical': [],
        'high': [],
        'medium': [],
        'low': []
    }
    
    for alert in alerts:
        alert_dict = alert.to_dict()
        machine = Machine.query.get(alert.machine_id)
        if machine:
            alert_dict['machine_code'] = machine.machine_id
            alert_dict['machine_name'] = machine.name
        
        severity = alert.severity.lower()
        if severity in by_severity:
            by_severity[severity].append(alert_dict)
    
    return jsonify({
        'success': True,
        'alerts': [a.to_dict() for a in alerts],
        'by_severity': by_severity,
        'total': len(alerts),
        'summary': {
            'critical': len(by_severity['critical']),
            'high': len(by_severity['high']),
            'medium': len(by_severity['medium']),
            'low': len(by_severity['low'])
        }
    }), 200


@alerts_bp.route('/<int:alert_id>', methods=['GET'])
@jwt_required()
def get_alert(alert_id):
    """Get a specific alert."""
    alert = Alert.query.get(alert_id)
    
    if not alert:
        return jsonify({'success': False, 'error': 'Alert not found'}), 404
    
    alert_dict = alert.to_dict()
    machine = Machine.query.get(alert.machine_id)
    if machine:
        alert_dict['machine'] = machine.to_dict()
    
    return jsonify({
        'success': True,
        'alert': alert_dict
    }), 200


@alerts_bp.route('/<int:alert_id>/acknowledge', methods=['POST'])
@jwt_required()
def acknowledge_alert(alert_id):
    """Mark an alert as acknowledged."""
    current_user_id = get_jwt_identity()
    
    alert = Alert.query.get(alert_id)
    
    if not alert:
        return jsonify({'success': False, 'error': 'Alert not found'}), 404
    
    if alert.is_acknowledged:
        return jsonify({'success': False, 'error': 'Alert already acknowledged'}), 400
    
    alert.is_acknowledged = True
    alert.acknowledged_by = current_user_id
    alert.acknowledged_at = datetime.utcnow()
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Alert acknowledged',
        'alert': alert.to_dict()
    }), 200


@alerts_bp.route('/acknowledge-multiple', methods=['POST'])
@jwt_required()
def acknowledge_multiple_alerts():
    """Acknowledge multiple alerts at once."""
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    alert_ids = data.get('alert_ids', [])
    
    if not alert_ids:
        return jsonify({'success': False, 'error': 'No alert IDs provided'}), 400
    
    updated = 0
    for alert_id in alert_ids:
        alert = Alert.query.get(alert_id)
        if alert and not alert.is_acknowledged:
            alert.is_acknowledged = True
            alert.acknowledged_by = current_user_id
            alert.acknowledged_at = datetime.utcnow()
            updated += 1
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'{updated} alerts acknowledged',
        'acknowledged_count': updated
    }), 200


@alerts_bp.route('/<int:alert_id>', methods=['DELETE'])
@jwt_required()
def delete_alert(alert_id):
    """Delete an alert."""
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'engineer']:
        return jsonify({'success': False, 'error': 'Insufficient permissions'}), 403
    
    alert = Alert.query.get(alert_id)
    
    if not alert:
        return jsonify({'success': False, 'error': 'Alert not found'}), 404
    
    db.session.delete(alert)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Alert deleted'
    }), 200


@alerts_bp.route('', methods=['POST'])
@jwt_required()
def create_alert():
    """
    Create a new alert manually.
    
    Expected JSON:
    {
        "machine_id": 1,  // Database ID of machine
        "severity": "high",  // low, medium, high, critical
        "title": "Manual Alert",
        "message": "Description of the issue"
    }
    """
    claims = get_jwt()
    if claims.get('role') not in ['admin', 'engineer']:
        return jsonify({'success': False, 'error': 'Insufficient permissions'}), 403
    
    data = request.get_json()
    
    # Validate required fields
    required = ['machine_id', 'severity', 'title']
    for field in required:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
    
    # Validate severity
    valid_severities = ['low', 'medium', 'high', 'critical']
    if data['severity'] not in valid_severities:
        return jsonify({'success': False, 'error': f'Invalid severity. Must be one of: {valid_severities}'}), 400
    
    # Check machine exists
    machine = Machine.query.get(data['machine_id'])
    if not machine:
        return jsonify({'success': False, 'error': 'Machine not found'}), 404
    
    alert = Alert(
        machine_id=data['machine_id'],
        severity=data['severity'],
        title=data['title'],
        message=data.get('message', '')
    )
    
    db.session.add(alert)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Alert created',
        'alert': alert.to_dict()
    }), 201


@alerts_bp.route('/statistics', methods=['GET'])
@jwt_required()
def get_alert_statistics():
    """Get alert statistics for dashboard."""
    from sqlalchemy import func
    
    # Total alerts
    total = Alert.query.count()
    
    # Unacknowledged alerts
    unacknowledged = Alert.query.filter_by(is_acknowledged=False).count()
    
    # Alerts by severity
    by_severity = db.session.query(
        Alert.severity,
        func.count(Alert.id)
    ).group_by(Alert.severity).all()
    
    severity_counts = {s: c for s, c in by_severity}
    
    # Alerts by machine (top 5)
    by_machine = db.session.query(
        Machine.machine_id,
        func.count(Alert.id).label('count')
    ).join(Alert, Machine.id == Alert.machine_id)\
     .group_by(Machine.machine_id)\
     .order_by(func.count(Alert.id).desc())\
     .limit(5).all()
    
    top_machines = [{'machine_id': m, 'alert_count': c} for m, c in by_machine]
    
    # Recent alerts (last 24 hours)
    from datetime import timedelta
    recent_time = datetime.utcnow() - timedelta(hours=24)
    recent_count = Alert.query.filter(Alert.created_at >= recent_time).count()
    
    return jsonify({
        'success': True,
        'statistics': {
            'total_alerts': total,
            'unacknowledged': unacknowledged,
            'by_severity': severity_counts,
            'top_machines_with_alerts': top_machines,
            'alerts_last_24h': recent_count
        }
    }), 200
