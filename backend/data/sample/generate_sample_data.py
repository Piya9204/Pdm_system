"""
Generate realistic sample sensor data for predictive maintenance.
This creates synthetic data that mimics real manufacturing sensor readings.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

# Constants for data generation
MACHINES = ['A-01', 'A-02', 'B-01', 'B-02', 'C-01']
SAMPLE_SIZE = 10000  # Total rows to generate
FAILURE_RATE = 0.15  # 15% of readings lead to failure (realistic class imbalance)

# Sensor normal operating ranges
SENSOR_RANGES = {
    'vibration': {'min': 0.1, 'max': 0.5, 'fail_min': 0.6, 'fail_max': 1.0},
    'temperature': {'min': 45, 'max': 70, 'fail_min': 75, 'fail_max': 95},
    'pressure': {'min': 45, 'max': 60, 'fail_min': 62, 'fail_max': 80},
    'rpm': {'min': 1400, 'max': 1550, 'fail_min': 1560, 'fail_max': 1800}
}


def generate_normal_reading(sensor: str) -> float:
    """Generate a normal (healthy) sensor reading."""
    ranges = SENSOR_RANGES[sensor]
    return np.random.uniform(ranges['min'], ranges['max'])


def generate_failure_reading(sensor: str) -> float:
    """Generate an anomalous (pre-failure) sensor reading."""
    ranges = SENSOR_RANGES[sensor]
    return np.random.uniform(ranges['fail_min'], ranges['fail_max'])


def add_noise(value: float, noise_level: float = 0.05) -> float:
    """Add realistic sensor noise to a reading."""
    noise = np.random.normal(0, noise_level * value)
    return max(0, value + noise)


def generate_dataset(num_samples: int = SAMPLE_SIZE) -> pd.DataFrame:
    """
    Generate a complete predictive maintenance dataset.
    
    The data simulates:
    - Multiple machines with different IDs
    - Time-series sensor readings (5-minute intervals)
    - Gradual degradation patterns before failures
    - Realistic noise and variations
    """
    data = []
    start_time = datetime(2024, 1, 1, 0, 0, 0)
    
    for i in range(num_samples):
        timestamp = start_time + timedelta(minutes=5 * i)
        machine_id = np.random.choice(MACHINES)
        
        # Determine if this is a failure case
        is_failure = np.random.random() < FAILURE_RATE
        
        if is_failure:
            # Generate readings trending toward failure
            # Use a degradation factor (0.3 to 1.0) to show gradual worsening
            degradation = np.random.uniform(0.3, 1.0)
            
            vibration = generate_normal_reading('vibration') + \
                        degradation * (generate_failure_reading('vibration') - generate_normal_reading('vibration'))
            temperature = generate_normal_reading('temperature') + \
                         degradation * (generate_failure_reading('temperature') - generate_normal_reading('temperature'))
            pressure = generate_normal_reading('pressure') + \
                      degradation * (generate_failure_reading('pressure') - generate_normal_reading('pressure'))
            rpm = generate_normal_reading('rpm') + \
                  degradation * (generate_failure_reading('rpm') - generate_normal_reading('rpm'))
        else:
            # Normal operation
            vibration = generate_normal_reading('vibration')
            temperature = generate_normal_reading('temperature')
            pressure = generate_normal_reading('pressure')
            rpm = generate_normal_reading('rpm')
        
        # Add realistic sensor noise
        vibration = add_noise(vibration, 0.03)
        temperature = add_noise(temperature, 0.02)
        pressure = add_noise(pressure, 0.02)
        rpm = add_noise(rpm, 0.01)
        
        data.append({
            'timestamp': timestamp,
            'machine_id': machine_id,
            'vibration': round(vibration, 4),
            'temperature': round(temperature, 2),
            'pressure': round(pressure, 2),
            'rpm': round(rpm, 1),
            'failure_label': 1 if is_failure else 0
        })
    
    df = pd.DataFrame(data)
    
    # Sort by timestamp for time-series consistency
    df = df.sort_values('timestamp').reset_index(drop=True)
    
    return df


def generate_time_series_patterns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add time-series patterns to make data more realistic.
    Includes daily cycles and gradual equipment degradation.
    """
    # Add hour-based variations (machines run hotter during peak hours)
    df['hour'] = df['timestamp'].dt.hour
    
    # Simulate daily temperature cycle (higher during day shift)
    day_factor = df['hour'].apply(lambda h: 1.0 + 0.1 * np.sin(np.pi * (h - 6) / 12) if 6 <= h <= 18 else 1.0)
    df['temperature'] = df['temperature'] * day_factor
    
    # Remove helper column
    df = df.drop('hour', axis=1)
    
    return df


def create_sample_dataset(output_dir: str = None):
    """
    Main function to generate and save the sample dataset.
    """
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))
    
    print("Generating predictive maintenance dataset...")
    print(f"  - Sample size: {SAMPLE_SIZE}")
    print(f"  - Machines: {MACHINES}")
    print(f"  - Target failure rate: {FAILURE_RATE * 100}%")
    
    # Generate base dataset
    df = generate_dataset()
    
    # Add time-series patterns
    df = generate_time_series_patterns(df)
    
    # Round values for cleaner output
    df['temperature'] = df['temperature'].round(2)
    
    # Save to CSV
    output_path = os.path.join(output_dir, 'maintenance_data.csv')
    df.to_csv(output_path, index=False)
    
    # Print summary statistics
    print("\nDataset generated successfully!")
    print(f"Output: {output_path}")
    print(f"\nDataset Summary:")
    print(f"  - Total samples: {len(df)}")
    print(f"  - Failure cases: {df['failure_label'].sum()} ({df['failure_label'].mean()*100:.1f}%)")
    print(f"  - Healthy cases: {len(df) - df['failure_label'].sum()}")
    print(f"  - Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    print(f"\nSensor Statistics:")
    for col in ['vibration', 'temperature', 'pressure', 'rpm']:
        print(f"  - {col}: min={df[col].min():.2f}, max={df[col].max():.2f}, mean={df[col].mean():.2f}")
    
    return df


if __name__ == "__main__":
    create_sample_dataset()
