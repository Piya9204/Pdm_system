"""
Machine Management API endpoints.
Handles CRUD operations for machines and sensor data.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from datetime import datetime
from database.models import db, Machine, Prediction, Alert

machines_bp = Blueprint('machines', __name__, url_prefix='/api/machines')


def require_role(*roles):
    """Decorator to require specific roles."""
    def decorator(fn):
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            if claims.get('role') not in roles:
                return jsonify({'success': False, 'error': 'Insufficient permissions'}), 403
            return fn(*args, **kwargs)
        wrapper.__name__ = fn.__name__
        return wrapper
    return decorator


@machines_bp.route('', methods=['GET'])
@jwt_required()
def list_machines():
    """List all machines with their current status."""
    machines = Machine.query.all()
    
    return jsonify({
        'success': True,
        'machines': [machine.to_dict() for machine in machines],
        'total': len(machines)
    }), 200


@machines_bp.route('/<int:machine_id>', methods=['GET'])
@jwt_required()
def get_machine(machine_id):
    """Get detailed information about a specific machine."""
    machine = Machine.query.get(machine_id)
    
    if not machine:
        return jsonify({'success': False, 'error': 'Machine not found'}), 404
    
    # Get recent predictions for this machine
    recent_predictions = Prediction.query.filter_by(machine_id=machine_id)\
        .order_by(Prediction.created_at.desc())\
        .limit(10)\
        .all()
    
    # Get active alerts for this machine
    active_alerts = Alert.query.filter_by(machine_id=machine_id, is_acknowledged=False)\
        .order_by(Alert.created_at.desc())\
        .all()
    
    return jsonify({
        'success': True,
        'machine': machine.to_dict(),
        'recent_predictions': [p.to_dict() for p in recent_predictions],
        'active_alerts': [a.to_dict() for a in active_alerts]
    }), 200


@machines_bp.route('/by-code/<string:machine_code>', methods=['GET'])
@jwt_required()
def get_machine_by_code(machine_code):
    """Get machine by its machine_id code (e.g., 'A-01')."""
    machine = Machine.query.filter_by(machine_id=machine_code).first()
    
    if not machine:
        return jsonify({'success': False, 'error': 'Machine not found'}), 404
    
    return jsonify({
        'success': True,
        'machine': machine.to_dict()
    }), 200


@machines_bp.route('', methods=['POST'])
@jwt_required()
@require_role('admin')
def create_machine():
    """
    Create a new machine (admin only).
    
    Expected JSON:
    {
        "machine_id": "D-01",
        "name": "New Machine",
        "type": "CNC Machine",
        "location": "Floor 3"
    }
    """
    data = request.get_json()
    
    # Validate required fields
    if 'machine_id' not in data or 'name' not in data:
        return jsonify({'success': False, 'error': 'machine_id and name are required'}), 400
    
    # Check if machine_id already exists
    if Machine.query.filter_by(machine_id=data['machine_id']).first():
        return jsonify({'success': False, 'error': 'Machine ID already exists'}), 409
    
    machine = Machine(
        machine_id=data['machine_id'],
        name=data['name'],
        type=data.get('type'),
        location=data.get('location'),
        status='healthy'
    )
    
    db.session.add(machine)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Machine created successfully',
        'machine': machine.to_dict()
    }), 201


@machines_bp.route('/<int:machine_id>', methods=['PUT'])
@jwt_required()
@require_role('admin', 'engineer')
def update_machine(machine_id):
    """Update machine information."""
    machine = Machine.query.get(machine_id)
    
    if not machine:
        return jsonify({'success': False, 'error': 'Machine not found'}), 404
    
    data = request.get_json()
    
    # Update allowed fields
    if 'name' in data:
        machine.name = data['name']
    if 'type' in data:
        machine.type = data['type']
    if 'location' in data:
        machine.location = data['location']
    if 'status' in data:
        valid_statuses = ['healthy', 'warning', 'critical', 'maintenance']
        if data['status'] not in valid_statuses:
            return jsonify({'success': False, 'error': f'Invalid status. Must be one of: {valid_statuses}'}), 400
        machine.status = data['status']
    if 'last_maintenance' in data:
        machine.last_maintenance = datetime.fromisoformat(data['last_maintenance'])
    if 'next_scheduled_maintenance' in data:
        machine.next_scheduled_maintenance = datetime.fromisoformat(data['next_scheduled_maintenance'])
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Machine updated successfully',
        'machine': machine.to_dict()
    }), 200


@machines_bp.route('/<int:machine_id>', methods=['DELETE'])
@jwt_required()
@require_role('admin')
def delete_machine(machine_id):
    """Delete a machine (admin only)."""
    machine = Machine.query.get(machine_id)
    
    if not machine:
        return jsonify({'success': False, 'error': 'Machine not found'}), 404
    
    db.session.delete(machine)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Machine deleted successfully'
    }), 200


@machines_bp.route('/<int:machine_id>/readings', methods=['POST'])
@jwt_required()
def update_sensor_readings(machine_id):
    """
    Update latest sensor readings for a machine.
    
    Expected JSON:
    {
        "vibration": 0.45,
        "temperature": 68.5,
        "pressure": 52.3,
        "rpm": 1450
    }
    """
    machine = Machine.query.get(machine_id)
    
    if not machine:
        return jsonify({'success': False, 'error': 'Machine not found'}), 404
    
    data = request.get_json()
    
    # Update sensor readings
    if 'vibration' in data:
        machine.latest_vibration = data['vibration']
    if 'temperature' in data:
        machine.latest_temperature = data['temperature']
    if 'pressure' in data:
        machine.latest_pressure = data['pressure']
    if 'rpm' in data:
        machine.latest_rpm = data['rpm']
    
    machine.latest_reading_at = datetime.utcnow()
    
    # Auto-update status based on readings
    if data.get('vibration', 0) > 0.8 or data.get('temperature', 0) > 85:
        machine.status = 'critical'
    elif data.get('vibration', 0) > 0.6 or data.get('temperature', 0) > 75:
        machine.status = 'warning'
    else:
        machine.status = 'healthy'
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Sensor readings updated',
        'machine': machine.to_dict()
    }), 200


@machines_bp.route('/status-summary', methods=['GET'])
@jwt_required()
def get_status_summary():
    """Get a summary of all machine statuses."""
    total = Machine.query.count()
    healthy = Machine.query.filter_by(status='healthy').count()
    warning = Machine.query.filter_by(status='warning').count()
    critical = Machine.query.filter_by(status='critical').count()
    maintenance = Machine.query.filter_by(status='maintenance').count()
    
    return jsonify({
        'success': True,
        'summary': {
            'total': total,
            'healthy': healthy,
            'warning': warning,
            'critical': critical,
            'maintenance': maintenance
        }
    }), 200
