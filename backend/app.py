"""
Main Flask Application for Predictive Maintenance System.
Entry point for the backend API.
"""

import os
from datetime import timedelta
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import database
from database.models import db, init_db

# Import API blueprints
from api.auth import auth_bp, is_token_revoked
from api.machines import machines_bp
from api.predictions import predictions_bp
from api.datasets import datasets_bp
from api.training import training_bp
from api.alerts import alerts_bp
from api.dashboard import dashboard_bp
from api.explain import explain_bp


def create_app(config_name='development'):
    """
    Application factory pattern for creating Flask app.
    """
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'dev-secret-key')
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'dev-secret-key')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
    app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)
    
    # Database configuration
    db_path = os.path.join(os.path.dirname(__file__), 'database', 'pdm.db')
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # File upload configuration
    app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max upload
    
    # Initialize extensions
    # CORS - Allow requests from frontend
    allowed_origins = os.getenv('ALLOWED_ORIGINS', 'http://localhost:3000').split(',')
    CORS(app, resources={
        r"/api/*": {
            "origins": allowed_origins,
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }
    })
    
    # JWT
    jwt = JWTManager(app)
    
    # Register token revocation callback
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        return is_token_revoked(jwt_header, jwt_payload)
    
    # JWT error handlers
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({
            'success': False,
            'error': 'Token has expired',
            'error_code': 'TOKEN_EXPIRED'
        }), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({
            'success': False,
            'error': 'Invalid token',
            'error_code': 'INVALID_TOKEN'
        }), 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({
            'success': False,
            'error': 'Authorization token required',
            'error_code': 'MISSING_TOKEN'
        }), 401
    
    # Initialize database
    init_db(app)
    
    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(machines_bp)
    app.register_blueprint(predictions_bp)
    app.register_blueprint(datasets_bp)
    app.register_blueprint(training_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(explain_bp)
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'service': 'Predictive Maintenance API',
            'version': '1.0.0'
        }), 200
    
    # Root endpoint
    @app.route('/', methods=['GET'])
    def root():
        return jsonify({
            'message': 'Predictive Maintenance System API',
            'version': '1.0.0',
            'documentation': '/api/docs',
            'health': '/api/health'
        }), 200
    
    # API documentation endpoint
    @app.route('/api/docs', methods=['GET'])
    def api_docs():
        return jsonify({
            'endpoints': {
                'authentication': {
                    'POST /api/auth/register': 'Register new user',
                    'POST /api/auth/login': 'Login and get JWT token',
                    'POST /api/auth/logout': 'Logout and revoke token',
                    'POST /api/auth/refresh': 'Refresh access token',
                    'GET /api/auth/me': 'Get current user info'
                },
                'machines': {
                    'GET /api/machines': 'List all machines',
                    'GET /api/machines/<id>': 'Get machine details',
                    'POST /api/machines': 'Create machine (admin)',
                    'PUT /api/machines/<id>': 'Update machine',
                    'DELETE /api/machines/<id>': 'Delete machine (admin)'
                },
                'predictions': {
                    'POST /api/predict': 'Make prediction',
                    'POST /api/predict/batch': 'Batch predictions',
                    'GET /api/predictions/history': 'Get prediction history'
                },
                'datasets': {
                    'POST /api/upload-dataset': 'Upload dataset',
                    'GET /api/datasets': 'List datasets',
                    'GET /api/datasets/<id>/preview': 'Preview dataset',
                    'POST /api/datasets/<id>/preprocess': 'Preprocess dataset'
                },
                'models': {
                    'GET /api/models': 'List trained models',
                    'POST /api/models/train': 'Train new model',
                    'GET /api/models/<id>/metrics': 'Get model metrics',
                    'POST /api/models/<id>/activate': 'Activate model'
                },
                'alerts': {
                    'GET /api/alerts': 'List all alerts',
                    'GET /api/alerts/active': 'Get active alerts',
                    'POST /api/alerts/<id>/acknowledge': 'Acknowledge alert'
                },
                'dashboard': {
                    'GET /api/dashboard/stats': 'Get KPI statistics',
                    'GET /api/dashboard/machine-health': 'Get machine health',
                    'GET /api/dashboard/trends': 'Get sensor trends',
                    'GET /api/dashboard/cost-analysis': 'Get cost analysis'
                },
                'explainability': {
                    'POST /api/explain/shap': 'Get SHAP explanation',
                    'POST /api/explain/lime': 'Get LIME explanation',
                    'GET /api/explain/features': 'Get feature importance'
                }
            }
        }), 200
    
    # Global error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'success': False,
            'error': 'Resource not found'
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500
    
    @app.errorhandler(413)
    def request_entity_too_large(error):
        return jsonify({
            'success': False,
            'error': 'File too large. Maximum size is 50MB'
        }), 413
    
    return app


# Create application instance
app = create_app()

if __name__ == '__main__':
    # Ensure data directories exist
    os.makedirs('data/uploaded', exist_ok=True)
    os.makedirs('data/processed', exist_ok=True)
    os.makedirs('data/sample', exist_ok=True)
    os.makedirs('models', exist_ok=True)
    
    # Run the application
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', '1') == '1'
    
    print(f"""
    ╔══════════════════════════════════════════════════════════╗
    ║     Predictive Maintenance System - Backend API          ║
    ╠══════════════════════════════════════════════════════════╣
    ║  Server: http://localhost:{port}                           ║
    ║  Health: http://localhost:{port}/api/health                ║
    ║  Docs:   http://localhost:{port}/api/docs                  ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    app.run(host='0.0.0.0', port=port, debug=debug)
