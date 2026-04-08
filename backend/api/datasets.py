"""
Dataset Management API endpoints.
Handles file uploads, preprocessing, and data management.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from datetime import datetime
import os
import json
import pandas as pd
import uuid

from database.models import db, Dataset

datasets_bp = Blueprint('datasets', __name__, url_prefix='/api')

# Configure upload settings
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'uploaded')
PROCESSED_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'processed')
ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@datasets_bp.route('/upload-dataset', methods=['POST'])
@jwt_required()
def upload_dataset():
    """
    Upload a CSV or Excel dataset file.
    
    Expected: multipart/form-data with 'file' field
    """
    current_user_id = get_jwt_identity()
    
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({
            'success': False, 
            'error': f'Invalid file type. Allowed: {", ".join(ALLOWED_EXTENSIONS)}'
        }), 400
    
    # Generate unique filename
    original_filename = file.filename
    ext = original_filename.rsplit('.', 1)[1].lower()
    unique_filename = f"{uuid.uuid4().hex}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}"
    
    # Ensure upload directory exists
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
    file.save(file_path)
    
    # Get file stats
    file_size = os.path.getsize(file_path)
    
    # Read and analyze the file
    try:
        if ext == 'csv':
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
        
        rows = len(df)
        columns = len(df.columns)
        column_names = df.columns.tolist()
        
        # Basic data quality check
        quality_report = {
            'columns': column_names,
            'missing_values': df.isnull().sum().to_dict(),
            'data_types': df.dtypes.astype(str).to_dict(),
            'sample_values': df.head(3).to_dict(orient='records')
        }
        
    except Exception as e:
        os.remove(file_path)  # Clean up on failure
        return jsonify({'success': False, 'error': f'Failed to read file: {str(e)}'}), 400
    
    # Save to database
    dataset = Dataset(
        filename=unique_filename,
        original_filename=original_filename,
        file_path=file_path,
        rows=rows,
        columns=columns,
        size_bytes=file_size,
        uploaded_by=current_user_id
    )
    
    db.session.add(dataset)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Dataset uploaded successfully',
        'dataset': {
            'id': dataset.id,
            'filename': original_filename,
            'rows': rows,
            'columns': columns,
            'size_bytes': file_size,
            'column_names': column_names,
            'quality_report': quality_report
        }
    }), 201


@datasets_bp.route('/datasets', methods=['GET'])
@jwt_required()
def list_datasets():
    """List all uploaded datasets."""
    datasets = Dataset.query.order_by(Dataset.created_at.desc()).all()
    
    return jsonify({
        'success': True,
        'datasets': [d.to_dict() for d in datasets],
        'total': len(datasets)
    }), 200


@datasets_bp.route('/datasets/<int:dataset_id>', methods=['GET'])
@jwt_required()
def get_dataset(dataset_id):
    """Get information about a specific dataset."""
    dataset = Dataset.query.get(dataset_id)
    
    if not dataset:
        return jsonify({'success': False, 'error': 'Dataset not found'}), 404
    
    return jsonify({
        'success': True,
        'dataset': dataset.to_dict()
    }), 200


@datasets_bp.route('/datasets/<int:dataset_id>/preview', methods=['GET'])
@jwt_required()
def preview_dataset(dataset_id):
    """Preview first N rows of a dataset."""
    dataset = Dataset.query.get(dataset_id)
    
    if not dataset:
        return jsonify({'success': False, 'error': 'Dataset not found'}), 404
    
    rows = request.args.get('rows', 10, type=int)
    rows = min(rows, 100)  # Limit preview size
    
    try:
        if dataset.file_path.endswith('.csv'):
            df = pd.read_csv(dataset.file_path, nrows=rows)
        else:
            df = pd.read_excel(dataset.file_path, nrows=rows)
        
        preview_data = df.to_dict(orient='records')
        columns = df.columns.tolist()
        
    except Exception as e:
        return jsonify({'success': False, 'error': f'Failed to read dataset: {str(e)}'}), 500
    
    return jsonify({
        'success': True,
        'preview': {
            'columns': columns,
            'rows': preview_data,
            'total_rows_in_file': dataset.rows
        }
    }), 200


@datasets_bp.route('/datasets/<int:dataset_id>/preprocess', methods=['POST'])
@jwt_required()
def preprocess_dataset(dataset_id):
    """
    Preprocess a dataset for model training.
    
    Optional JSON body:
    {
        "include_rolling_features": true,
        "test_size": 0.2,
        "apply_smote": true
    }
    """
    from ml_engine.preprocessor import DataPreprocessor
    
    dataset = Dataset.query.get(dataset_id)
    
    if not dataset:
        return jsonify({'success': False, 'error': 'Dataset not found'}), 404
    
    data = request.get_json() or {}
    
    try:
        # Load the dataset
        if dataset.file_path.endswith('.csv'):
            df = pd.read_csv(dataset.file_path)
        else:
            df = pd.read_excel(dataset.file_path)
        
        # Initialize preprocessor
        preprocessor = DataPreprocessor()
        
        # Run preprocessing pipeline
        X_train, X_test, y_train, y_test, report = preprocessor.prepare_data(
            df,
            test_size=data.get('test_size', 0.2),
            apply_smote=data.get('apply_smote', True),
            include_rolling_features=data.get('include_rolling_features', True)
        )
        
        # Save preprocessed data
        os.makedirs(PROCESSED_FOLDER, exist_ok=True)
        processed_filename = f"processed_{dataset_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.npz"
        processed_path = os.path.join(PROCESSED_FOLDER, processed_filename)
        
        import numpy as np
        np.savez(
            processed_path,
            X_train=X_train,
            X_test=X_test,
            y_train=y_train,
            y_test=y_test
        )
        
        # Save preprocessor
        preprocessor_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models', 'preprocessor.pkl')
        os.makedirs(os.path.dirname(preprocessor_path), exist_ok=True)
        preprocessor.save(preprocessor_path)
        
        # Update dataset record
        dataset.is_preprocessed = True
        dataset.preprocessing_report = json.dumps(report)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Dataset preprocessed successfully',
            'report': report,
            'processed_file': processed_filename,
            'shapes': {
                'X_train': X_train.shape,
                'X_test': X_test.shape,
                'y_train': y_train.shape,
                'y_test': y_test.shape
            }
        }), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@datasets_bp.route('/datasets/<int:dataset_id>', methods=['DELETE'])
@jwt_required()
def delete_dataset(dataset_id):
    """Delete a dataset."""
    claims = get_jwt()
    if claims.get('role') != 'admin':
        return jsonify({'success': False, 'error': 'Admin access required'}), 403
    
    dataset = Dataset.query.get(dataset_id)
    
    if not dataset:
        return jsonify({'success': False, 'error': 'Dataset not found'}), 404
    
    # Delete the file
    if os.path.exists(dataset.file_path):
        os.remove(dataset.file_path)
    
    # Delete from database
    db.session.delete(dataset)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Dataset deleted successfully'
    }), 200


@datasets_bp.route('/datasets/<int:dataset_id>/statistics', methods=['GET'])
@jwt_required()
def get_dataset_statistics(dataset_id):
    """Get detailed statistics for a dataset."""
    dataset = Dataset.query.get(dataset_id)
    
    if not dataset:
        return jsonify({'success': False, 'error': 'Dataset not found'}), 404
    
    try:
        if dataset.file_path.endswith('.csv'):
            df = pd.read_csv(dataset.file_path)
        else:
            df = pd.read_excel(dataset.file_path)
        
        # Numeric columns statistics
        numeric_stats = df.describe().to_dict()
        
        # Missing values
        missing = df.isnull().sum().to_dict()
        
        # Class distribution (if failure_label exists)
        class_distribution = None
        if 'failure_label' in df.columns:
            class_distribution = df['failure_label'].value_counts().to_dict()
        
        # Correlation matrix for numeric columns
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        if len(numeric_cols) > 1:
            correlation = df[numeric_cols].corr().to_dict()
        else:
            correlation = None
        
        return jsonify({
            'success': True,
            'statistics': {
                'numeric_summary': numeric_stats,
                'missing_values': missing,
                'class_distribution': class_distribution,
                'correlation_matrix': correlation,
                'total_rows': len(df),
                'total_columns': len(df.columns)
            }
        }), 200
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
