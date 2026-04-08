# Predictive Maintenance System

A complete web-based application that predicts when manufacturing machines will fail BEFORE they actually break down. The system analyzes sensor data (temperature, vibration, pressure, RPM) using machine learning and alerts maintenance engineers to potential failures.

## Features

- **User Authentication** - JWT-based auth with role-based access (Admin, Engineer, Operator)
- **Dashboard** - Real-time KPIs, machine health status, sensor trends, and alert feed
- **Data Management** - Upload CSV/Excel datasets, preview, and preprocess for training
- **Model Training** - Train Random Forest, SVM, and LSTM models with performance comparison
- **Predictions** - Make failure predictions with probability and time-to-failure estimates
- **Explainable AI** - SHAP and LIME explanations for model predictions
- **Alerts** - Automatic alert generation and acknowledgment workflow
- **Cost Analysis** - Compare reactive vs predictive maintenance costs with ROI

## Tech Stack

### Backend
- Python 3.10+
- Flask 2.x with Flask-JWT-Extended
- SQLAlchemy with SQLite
- Scikit-learn, TensorFlow/Keras
- SHAP, LIME for explainability

### Frontend
- React 18 with Vite
- Tailwind CSS
- Recharts for visualization
- React Router for navigation
- Axios for API calls

## Project Structure

```
├── backend/
│   ├── api/                 # Flask API endpoints
│   │   ├── auth.py          # Authentication endpoints
│   │   ├── machines.py      # Machine management
│   │   ├── predictions.py   # Prediction endpoints
│   │   ├── datasets.py      # Data management
│   │   ├── training.py      # Model training
│   │   ├── alerts.py        # Alert management
│   │   ├── dashboard.py     # Dashboard statistics
│   │   └── explain.py       # XAI endpoints
│   ├── ml_engine/           # Machine learning modules
│   │   ├── preprocessor.py  # Data preprocessing
│   │   ├── models.py        # ML model training
│   │   └── explainer.py     # SHAP/LIME explanations
│   ├── database/
│   │   └── models.py        # SQLAlchemy models
│   ├── data/
│   │   ├── uploaded/        # Uploaded datasets
│   │   ├── processed/       # Preprocessed data
│   │   └── sample/          # Sample data generator
│   ├── models/              # Saved ML models
│   ├── app.py               # Flask application
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/      # Reusable UI components
│   │   ├── pages/           # Page components
│   │   ├── services/        # API service layer
│   │   ├── context/         # React context providers
│   │   └── App.jsx          # Main app with routing
│   └── package.json
│
└── notebooks/               # Jupyter notebooks for experimentation
```

## Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+
- npm or yarn

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Generate sample data
python data/sample/generate_sample_data.py

# Run the Flask server
python app.py
```

The API will be available at `http://localhost:5000`

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will be available at `http://localhost:5173`

## Default Login

- **Username:** admin
- **Password:** admin123

## API Documentation

Visit `http://localhost:5000/api/docs` for the full API documentation.

### Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/login` | POST | User authentication |
| `/api/predict` | POST | Make failure prediction |
| `/api/upload-dataset` | POST | Upload training data |
| `/api/models/train` | POST | Train ML model |
| `/api/dashboard/stats` | GET | Dashboard KPIs |
| `/api/explain/shap` | POST | Get SHAP explanation |

## Workflow

1. **Upload Dataset** - Upload CSV with sensor data (vibration, temperature, pressure, rpm, failure_label)
2. **Preprocess** - Clean data, handle missing values, engineer features
3. **Train Models** - Train RF, SVM, or LSTM models
4. **Activate Model** - Set the best model as active
5. **Make Predictions** - Enter sensor readings to get failure predictions
6. **View Explanations** - Understand why predictions were made

## Sample Data Format

```csv
timestamp,machine_id,vibration,temperature,pressure,rpm,failure_label
2024-01-15 10:30,A-01,0.45,68.5,52.3,1450,0
2024-01-15 10:35,A-01,0.52,71.2,53.1,1460,0
2024-01-15 10:40,A-01,0.89,82.4,58.7,1520,1
```

## ML Models

### Random Forest
- Ensemble learning with decision trees
- Best for feature importance analysis
- Fast training and prediction

### Support Vector Machine (SVM)
- Classification with hyperplane separation
- Good for smaller datasets
- Probability estimates available

### LSTM Neural Network
- Deep learning for time-series patterns
- Captures temporal dependencies
- Requires more training data

## Explainable AI

The system uses two XAI techniques:

- **SHAP (SHapley Additive exPlanations)** - Shows feature contributions to predictions
- **LIME (Local Interpretable Model-agnostic Explanations)** - Provides local explanations

## License

This project is for educational purposes (B.E. Final Year Project).
