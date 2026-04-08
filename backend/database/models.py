"""
SQLAlchemy Database Models for Predictive Maintenance System.
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model):
    """User model for authentication and authorization."""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='operator')  # admin, engineer, operator
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    predictions = db.relationship('Prediction', backref='user', lazy=True)
    
    def set_password(self, password: str):
        """Hash and set the password."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password: str) -> bool:
        """Verify the password."""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'is_active': self.is_active
        }


class Machine(db.Model):
    """Machine model representing industrial equipment."""
    __tablename__ = 'machines'
    
    id = db.Column(db.Integer, primary_key=True)
    machine_id = db.Column(db.String(20), unique=True, nullable=False)  # e.g., A-01, B-02
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50))  # e.g., CNC Machine, Conveyor, Pump
    location = db.Column(db.String(100))
    status = db.Column(db.String(20), default='healthy')  # healthy, warning, critical, maintenance
    last_maintenance = db.Column(db.DateTime)
    next_scheduled_maintenance = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Latest sensor readings (cached for quick dashboard display)
    latest_vibration = db.Column(db.Float)
    latest_temperature = db.Column(db.Float)
    latest_pressure = db.Column(db.Float)
    latest_rpm = db.Column(db.Float)
    latest_reading_at = db.Column(db.DateTime)
    
    # Relationships
    predictions = db.relationship('Prediction', backref='machine', lazy=True)
    alerts = db.relationship('Alert', backref='machine', lazy=True)
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'machine_id': self.machine_id,
            'name': self.name,
            'type': self.type,
            'location': self.location,
            'status': self.status,
            'last_maintenance': self.last_maintenance.isoformat() if self.last_maintenance else None,
            'next_scheduled_maintenance': self.next_scheduled_maintenance.isoformat() if self.next_scheduled_maintenance else None,
            'latest_readings': {
                'vibration': self.latest_vibration,
                'temperature': self.latest_temperature,
                'pressure': self.latest_pressure,
                'rpm': self.latest_rpm,
                'timestamp': self.latest_reading_at.isoformat() if self.latest_reading_at else None
            },
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Prediction(db.Model):
    """Prediction history model."""
    __tablename__ = 'predictions'
    
    id = db.Column(db.Integer, primary_key=True)
    machine_id = db.Column(db.Integer, db.ForeignKey('machines.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Input sensor values
    vibration = db.Column(db.Float, nullable=False)
    temperature = db.Column(db.Float, nullable=False)
    pressure = db.Column(db.Float, nullable=False)
    rpm = db.Column(db.Float, nullable=False)
    
    # Prediction results
    prediction = db.Column(db.String(10), nullable=False)  # FAIL or HEALTHY
    probability = db.Column(db.Float, nullable=False)
    confidence = db.Column(db.String(10))  # HIGH, MEDIUM, LOW
    time_to_failure_hours = db.Column(db.Integer)
    recommendation = db.Column(db.Text)
    
    # Model info
    model_type = db.Column(db.String(20))  # random_forest, svm, lstm
    
    # Top contributing factors (stored as JSON string)
    contributing_factors = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        import json
        factors = {}
        if self.contributing_factors:
            try:
                factors = json.loads(self.contributing_factors)
            except:
                pass
        
        return {
            'id': self.id,
            'machine_id': self.machine_id,
            'user_id': self.user_id,
            'sensor_values': {
                'vibration': self.vibration,
                'temperature': self.temperature,
                'pressure': self.pressure,
                'rpm': self.rpm
            },
            'prediction': self.prediction,
            'probability': self.probability,
            'confidence': self.confidence,
            'time_to_failure_hours': self.time_to_failure_hours,
            'recommendation': self.recommendation,
            'model_type': self.model_type,
            'contributing_factors': factors,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Alert(db.Model):
    """Alert model for maintenance notifications."""
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    machine_id = db.Column(db.Integer, db.ForeignKey('machines.id'), nullable=False)
    prediction_id = db.Column(db.Integer, db.ForeignKey('predictions.id'))
    
    severity = db.Column(db.String(20), nullable=False)  # low, medium, high, critical
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text)
    
    is_acknowledged = db.Column(db.Boolean, default=False)
    acknowledged_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    acknowledged_at = db.Column(db.DateTime)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'machine_id': self.machine_id,
            'prediction_id': self.prediction_id,
            'severity': self.severity,
            'title': self.title,
            'message': self.message,
            'is_acknowledged': self.is_acknowledged,
            'acknowledged_by': self.acknowledged_by,
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Dataset(db.Model):
    """Dataset model for uploaded training data."""
    __tablename__ = 'datasets'
    
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    
    # Dataset statistics
    rows = db.Column(db.Integer)
    columns = db.Column(db.Integer)
    size_bytes = db.Column(db.Integer)
    
    # Data quality info
    is_preprocessed = db.Column(db.Boolean, default=False)
    preprocessing_report = db.Column(db.Text)  # JSON string
    
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        import json
        report = {}
        if self.preprocessing_report:
            try:
                report = json.loads(self.preprocessing_report)
            except:
                pass
        
        return {
            'id': self.id,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'rows': self.rows,
            'columns': self.columns,
            'size_bytes': self.size_bytes,
            'is_preprocessed': self.is_preprocessed,
            'preprocessing_report': report,
            'uploaded_by': self.uploaded_by,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class TrainedModel(db.Model):
    """Model for tracking trained ML models."""
    __tablename__ = 'trained_models'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    model_type = db.Column(db.String(20), nullable=False)  # random_forest, svm, lstm
    file_path = db.Column(db.String(500), nullable=False)
    
    # Training info
    dataset_id = db.Column(db.Integer, db.ForeignKey('datasets.id'))
    training_samples = db.Column(db.Integer)
    training_time_seconds = db.Column(db.Float)
    
    # Performance metrics
    accuracy = db.Column(db.Float)
    precision = db.Column(db.Float)
    recall = db.Column(db.Float)
    f1_score = db.Column(db.Float)
    roc_auc = db.Column(db.Float)
    
    # Status
    is_active = db.Column(db.Boolean, default=False)  # Currently active model
    
    trained_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'name': self.name,
            'model_type': self.model_type,
            'dataset_id': self.dataset_id,
            'training_samples': self.training_samples,
            'training_time_seconds': self.training_time_seconds,
            'metrics': {
                'accuracy': self.accuracy,
                'precision': self.precision,
                'recall': self.recall,
                'f1_score': self.f1_score,
                'roc_auc': self.roc_auc
            },
            'is_active': self.is_active,
            'trained_by': self.trained_by,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


def init_db(app):
    """Initialize the database with the Flask app."""
    db.init_app(app)
    with app.app_context():
        db.create_all()
        
        # Create default admin user if not exists
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                email='admin@pdm.local',
                role='admin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
        
        # Create sample machines if not exist
        sample_machines = [
            {'machine_id': 'A-01', 'name': 'CNC Machine Alpha', 'type': 'CNC Machine', 'location': 'Floor 1 - Zone A'},
            {'machine_id': 'A-02', 'name': 'CNC Machine Beta', 'type': 'CNC Machine', 'location': 'Floor 1 - Zone A'},
            {'machine_id': 'B-01', 'name': 'Hydraulic Press 1', 'type': 'Press', 'location': 'Floor 1 - Zone B'},
            {'machine_id': 'B-02', 'name': 'Hydraulic Press 2', 'type': 'Press', 'location': 'Floor 1 - Zone B'},
            {'machine_id': 'C-01', 'name': 'Conveyor System', 'type': 'Conveyor', 'location': 'Floor 2'},
        ]
        
        for machine_data in sample_machines:
            if not Machine.query.filter_by(machine_id=machine_data['machine_id']).first():
                machine = Machine(**machine_data)
                db.session.add(machine)
        
        db.session.commit()
