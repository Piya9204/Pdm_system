"""
Data Preprocessing Module for Predictive Maintenance.
Handles data cleaning, feature engineering, and normalization.
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.model_selection import train_test_split
from imblearn.over_sampling import SMOTE
from typing import Tuple, Dict, Optional, List
import joblib
import os


class DataPreprocessor:
    """
    Handles all data preprocessing tasks for the ML pipeline.
    
    Key responsibilities:
    - Load and validate CSV/Excel data
    - Handle missing values
    - Feature engineering (rolling statistics, lag features)
    - Normalization and scaling
    - Train/test split with stratification
    - Handle class imbalance with SMOTE
    """
    
    REQUIRED_COLUMNS = ['vibration', 'temperature', 'pressure', 'rpm', 'failure_label']
    FEATURE_COLUMNS = ['vibration', 'temperature', 'pressure', 'rpm']
    TARGET_COLUMN = 'failure_label'
    
    def __init__(self, scaler_type: str = 'standard'):
        """
        Initialize the preprocessor.
        
        Args:
            scaler_type: 'standard' for StandardScaler, 'minmax' for MinMaxScaler
        """
        self.scaler_type = scaler_type
        self.scaler = StandardScaler() if scaler_type == 'standard' else MinMaxScaler()
        self.is_fitted = False
        self.feature_names: List[str] = []
        self.data_quality_report: Dict = {}
        
    def load_data(self, file_path: str) -> pd.DataFrame:
        """
        Load data from CSV or Excel file.
        
        Args:
            file_path: Path to the data file
            
        Returns:
            Loaded DataFrame
        """
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        elif file_path.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file_path)
        else:
            raise ValueError(f"Unsupported file format. Use CSV or Excel.")
        
        return df
    
    def validate_data(self, df: pd.DataFrame) -> Dict:
        """
        Validate that the data has required columns and proper data types.
        
        Returns:
            Validation report dictionary
        """
        report = {
            'is_valid': True,
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'missing_columns': [],
            'issues': []
        }
        
        # Check for required columns
        for col in self.REQUIRED_COLUMNS:
            if col not in df.columns:
                report['missing_columns'].append(col)
                report['is_valid'] = False
        
        if report['missing_columns']:
            report['issues'].append(f"Missing required columns: {report['missing_columns']}")
        
        # Check data types for numeric columns
        if report['is_valid']:
            for col in self.FEATURE_COLUMNS:
                if not np.issubdtype(df[col].dtype, np.number):
                    report['issues'].append(f"Column '{col}' should be numeric")
                    report['is_valid'] = False
        
        # Check target column values
        if self.TARGET_COLUMN in df.columns:
            unique_values = df[self.TARGET_COLUMN].unique()
            if not set(unique_values).issubset({0, 1}):
                report['issues'].append(f"Target column should only contain 0 and 1")
                report['is_valid'] = False
        
        return report
    
    def clean_data(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """
        Clean the data by handling missing values and outliers.
        
        Returns:
            Cleaned DataFrame and cleaning report
        """
        cleaning_report = {
            'original_rows': len(df),
            'missing_values': {},
            'rows_after_cleaning': 0,
            'actions_taken': []
        }
        
        # Record missing values per column
        for col in df.columns:
            missing_count = df[col].isnull().sum()
            if missing_count > 0:
                cleaning_report['missing_values'][col] = missing_count
        
        # Handle missing values
        df_clean = df.copy()
        
        # For numeric columns, fill with median (robust to outliers)
        for col in self.FEATURE_COLUMNS:
            if col in df_clean.columns and df_clean[col].isnull().any():
                median_val = df_clean[col].median()
                df_clean[col].fillna(median_val, inplace=True)
                cleaning_report['actions_taken'].append(
                    f"Filled {cleaning_report['missing_values'].get(col, 0)} missing values in '{col}' with median ({median_val:.2f})"
                )
        
        # For timestamp, forward fill then back fill
        if 'timestamp' in df_clean.columns:
            df_clean['timestamp'].fillna(method='ffill', inplace=True)
            df_clean['timestamp'].fillna(method='bfill', inplace=True)
        
        # For machine_id, fill with most common value
        if 'machine_id' in df_clean.columns and df_clean['machine_id'].isnull().any():
            most_common = df_clean['machine_id'].mode()[0]
            df_clean['machine_id'].fillna(most_common, inplace=True)
        
        # Drop rows where target is missing (can't train without labels)
        if self.TARGET_COLUMN in df_clean.columns:
            rows_before = len(df_clean)
            df_clean = df_clean.dropna(subset=[self.TARGET_COLUMN])
            dropped = rows_before - len(df_clean)
            if dropped > 0:
                cleaning_report['actions_taken'].append(
                    f"Dropped {dropped} rows with missing target values"
                )
        
        cleaning_report['rows_after_cleaning'] = len(df_clean)
        
        return df_clean, cleaning_report
    
    def engineer_features(self, df: pd.DataFrame, include_rolling: bool = True) -> pd.DataFrame:
        """
        Create additional features for better predictions.
        
        Features created:
        - Rolling statistics (mean, std) for sensor readings
        - Lag features for time-series patterns
        - Interaction features (e.g., vibration * temperature)
        """
        df_features = df.copy()
        
        # Sort by timestamp if available for proper rolling calculations
        if 'timestamp' in df_features.columns:
            df_features = df_features.sort_values('timestamp').reset_index(drop=True)
        
        if include_rolling and len(df_features) >= 5:
            # Rolling statistics (window of 5 readings)
            for col in self.FEATURE_COLUMNS:
                if col in df_features.columns:
                    df_features[f'{col}_rolling_mean'] = df_features[col].rolling(window=5, min_periods=1).mean()
                    df_features[f'{col}_rolling_std'] = df_features[col].rolling(window=5, min_periods=1).std().fillna(0)
        
        # Interaction features
        if 'vibration' in df_features.columns and 'temperature' in df_features.columns:
            df_features['vibration_temp_interaction'] = df_features['vibration'] * df_features['temperature']
        
        if 'pressure' in df_features.columns and 'rpm' in df_features.columns:
            df_features['pressure_rpm_ratio'] = df_features['pressure'] / (df_features['rpm'] + 1)
        
        # Fill any NaN values created by rolling operations
        df_features = df_features.fillna(method='bfill').fillna(method='ffill').fillna(0)
        
        return df_features
    
    def get_feature_columns(self, df: pd.DataFrame) -> List[str]:
        """Get all numeric feature columns (excluding target and non-numeric)."""
        exclude_cols = [self.TARGET_COLUMN, 'timestamp', 'machine_id']
        feature_cols = [col for col in df.columns 
                       if col not in exclude_cols and np.issubdtype(df[col].dtype, np.number)]
        return feature_cols
    
    def scale_features(self, X: np.ndarray, fit: bool = True) -> np.ndarray:
        """
        Scale features using the configured scaler.
        
        Args:
            X: Feature array
            fit: If True, fit the scaler on this data (use for training data)
        """
        if fit:
            X_scaled = self.scaler.fit_transform(X)
            self.is_fitted = True
        else:
            if not self.is_fitted:
                raise ValueError("Scaler has not been fitted. Call with fit=True first.")
            X_scaled = self.scaler.transform(X)
        
        return X_scaled
    
    def prepare_data(
        self, 
        df: pd.DataFrame, 
        test_size: float = 0.2,
        apply_smote: bool = True,
        include_rolling_features: bool = True
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, Dict]:
        """
        Complete preprocessing pipeline: clean, engineer features, scale, and split.
        
        Returns:
            X_train, X_test, y_train, y_test, preprocessing_report
        """
        report = {}
        
        # Step 1: Validate
        validation_report = self.validate_data(df)
        report['validation'] = validation_report
        if not validation_report['is_valid']:
            raise ValueError(f"Data validation failed: {validation_report['issues']}")
        
        # Step 2: Clean
        df_clean, cleaning_report = self.clean_data(df)
        report['cleaning'] = cleaning_report
        
        # Step 3: Feature engineering
        df_features = self.engineer_features(df_clean, include_rolling=include_rolling_features)
        
        # Step 4: Extract features and target
        self.feature_names = self.get_feature_columns(df_features)
        X = df_features[self.feature_names].values
        y = df_features[self.TARGET_COLUMN].values
        
        report['features'] = {
            'feature_names': self.feature_names,
            'num_features': len(self.feature_names),
            'num_samples': len(y)
        }
        
        # Step 5: Train/test split (stratified to maintain class balance)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )
        
        report['split'] = {
            'train_samples': len(y_train),
            'test_samples': len(y_test),
            'train_positive_rate': y_train.mean(),
            'test_positive_rate': y_test.mean()
        }
        
        # Step 6: Handle class imbalance with SMOTE (only on training data)
        if apply_smote:
            smote = SMOTE(random_state=42)
            X_train, y_train = smote.fit_resample(X_train, y_train)
            report['smote'] = {
                'applied': True,
                'train_samples_after_smote': len(y_train),
                'train_positive_rate_after_smote': y_train.mean()
            }
        
        # Step 7: Scale features
        X_train = self.scale_features(X_train, fit=True)
        X_test = self.scale_features(X_test, fit=False)
        
        report['scaling'] = {
            'scaler_type': self.scaler_type,
            'fitted': True
        }
        
        self.data_quality_report = report
        
        return X_train, X_test, y_train, y_test, report
    
    def prepare_single_prediction(self, sensor_data: Dict) -> np.ndarray:
        """
        Prepare a single sensor reading for prediction.
        
        Args:
            sensor_data: Dictionary with sensor values
                        {'vibration': 0.5, 'temperature': 72.0, 'pressure': 55.0, 'rpm': 1500}
        
        Returns:
            Scaled feature array ready for prediction
        """
        if not self.is_fitted:
            raise ValueError("Preprocessor not fitted. Load a trained scaler or fit on training data first.")
        
        # Create a DataFrame with single row
        df = pd.DataFrame([sensor_data])
        
        # Engineer features (without rolling for single prediction)
        df_features = self.engineer_features(df, include_rolling=False)
        
        # Extract features in the correct order
        X = df_features[self.feature_names].values
        
        # Scale
        X_scaled = self.scale_features(X, fit=False)
        
        return X_scaled
    
    def save(self, filepath: str):
        """Save the fitted preprocessor to disk."""
        save_data = {
            'scaler': self.scaler,
            'scaler_type': self.scaler_type,
            'feature_names': self.feature_names,
            'is_fitted': self.is_fitted
        }
        joblib.dump(save_data, filepath)
    
    def load(self, filepath: str):
        """Load a fitted preprocessor from disk."""
        save_data = joblib.load(filepath)
        self.scaler = save_data['scaler']
        self.scaler_type = save_data['scaler_type']
        self.feature_names = save_data['feature_names']
        self.is_fitted = save_data['is_fitted']
    
    def get_data_quality_report(self) -> Dict:
        """Return the data quality report from the last preprocessing run."""
        return self.data_quality_report
