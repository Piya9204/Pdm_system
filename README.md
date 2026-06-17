# Predictive Maintenance System

A full-stack web application for manufacturing industries that predicts machine failure before breakdown.  
It combines ML-based risk prediction, explainable AI, alerts, and cost analysis in one operational dashboard.

## Core Modules

- Dashboard with live machine health, alerts, and trends
- Dataset upload + preprocessing for model-ready training input
- Random Forest model training and activation
- Single and batch predictions with maintenance guidance
- Explainability using SHAP and LIME
- Alert tracking and acknowledgement workflow
- Cost-benefit analysis (reactive vs predictive maintenance)

## Tech Stack

- **Frontend:** React + Vite, Tailwind CSS, Recharts
- **Backend:** Flask, SQLAlchemy, JWT Authentication
- **ML/XAI:** Scikit-learn, SHAP, LIME
- **Database:** SQLite

## Quick Start

```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

```bash
# Frontend
cd frontend
npm install
npm run dev
```

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:5000`
- Default login: `admin / admin123`

## Output Preview

### 1) Landing Page
The landing page introduces the project objective and quickly directs users to login or registration.  
It presents a clean, industrial-themed UI focused on predictive maintenance in manufacturing.

![Landing Page](docs/images/output/screen-01.png)

### 2) Introduction Section
This section explains what predictive maintenance is and how data mining supports early fault detection.  
It gives project context for evaluators before they enter the secured dashboard area.

![Introduction](docs/images/output/screen-02.png)

### 3) Dashboard Command Center
The dashboard shows key KPIs such as total machines, high-risk alerts, active model accuracy, and estimated savings.  
Action buttons allow rapid workflow: upload data, train model, run prediction, and refresh metrics.

![Dashboard Overview](docs/images/output/screen-03.png)

### 4) Machine Grid and Alert Stream
Machine cards display current sensor readings and health status, while alert feed highlights urgent equipment.  
This enables fast operational monitoring and prioritization of maintenance tasks.

![Machine Grid and Alerts](docs/images/output/screen-04.png)

### 5) Predictions Module
Users select a machine, enter sensor inputs, and run instant failure-risk prediction.  
The right panel links prediction context with service schedule and machine metadata.

![Prediction Input](docs/images/output/screen-06.png)

### 6) Historical Maintenance + Next Service
The system integrates uploaded maintenance logs to show service history and recommended next service date.  
It bridges model output with practical maintenance planning for engineering teams.

![Maintenance Timeline](docs/images/output/screen-09.png)

### 7) Explainable AI
SHAP and LIME outputs show why a prediction was made by ranking sensor feature contributions.  
This helps engineers trust model decisions and validate risk drivers.

![Explainability](docs/images/output/screen-13.png)

### 8) Alerts Management
The alerts screen centralizes severity-wise incidents and supports acknowledgement flow.  
It improves response tracking for critical and unacknowledged machine events.

![Alerts Page](docs/images/output/screen-15.png)

### 9) Cost-Benefit Summary
This module compares reactive and predictive maintenance with ROI, savings, and downtime reduction.  
It translates technical predictions into business impact for decision makers.

![Cost Analysis Summary](docs/images/output/screen-17.png)

### 10) Cost Charts
Bar and pie charts visualize comparative spend and savings percentage with clear assumptions.  
These visuals are presentation-ready for project reviews and final demonstrations.

![Cost Charts](docs/images/output/screen-18.png)

## Repository

GitHub: [Piya9204/Pdm_system](https://github.com/Piya9204/Pdm_system)
