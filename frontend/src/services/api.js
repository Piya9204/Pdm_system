/**
 * API Service for Predictive Maintenance System
 * Handles all HTTP requests to the backend
 */

import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000/api';

// Create axios instance with default config
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // If token expired, try to refresh
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        try {
          const response = await axios.post(`${API_BASE_URL}/auth/refresh`, {}, {
            headers: { Authorization: `Bearer ${refreshToken}` }
          });
          
          const { access_token } = response.data;
          localStorage.setItem('access_token', access_token);
          
          originalRequest.headers.Authorization = `Bearer ${access_token}`;
          return api(originalRequest);
        } catch (refreshError) {
          // Refresh failed, logout user
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          localStorage.removeItem('user');
          window.location.href = '/login';
        }
      }
    }
    
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: (credentials) => api.post('/auth/login', credentials),
  register: (userData) => api.post('/auth/register', userData),
  logout: () => api.post('/auth/logout'),
  getCurrentUser: () => api.get('/auth/me'),
  refreshToken: () => api.post('/auth/refresh'),
};

// Machine API
export const machineAPI = {
  getAll: () => api.get('/machines'),
  getById: (id) => api.get(`/machines/${id}`),
  getByCode: (code) => api.get(`/machines/by-code/${code}`),
  create: (data) => api.post('/machines', data),
  update: (id, data) => api.put(`/machines/${id}`, data),
  delete: (id) => api.delete(`/machines/${id}`),
  updateReadings: (id, readings) => api.post(`/machines/${id}/readings`, readings),
  getStatusSummary: () => api.get('/machines/status-summary'),
};

// Prediction API
export const predictionAPI = {
  predict: (sensorData) => api.post('/predict', sensorData),
  batchPredict: (formData) => api.post('/predict/batch', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  getHistory: (params) => api.get('/predictions/history', { params }),
  getById: (id) => api.get(`/predictions/${id}`),
};

// Dataset API
export const datasetAPI = {
  upload: (formData) => api.post('/upload-dataset', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  getAll: () => api.get('/datasets'),
  getById: (id) => api.get(`/datasets/${id}`),
  preview: (id, rows = 10) => api.get(`/datasets/${id}/preview`, { params: { rows } }),
  preprocess: (id, options) => api.post(`/datasets/${id}/preprocess`, options),
  delete: (id) => api.delete(`/datasets/${id}`),
  getStatistics: (id) => api.get(`/datasets/${id}/statistics`),
};

// Model Training API
export const modelAPI = {
  getAll: () => api.get('/models'),
  getById: (id) => api.get(`/models/${id}`),
  train: (config) => api.post('/models/train', config),
  getMetrics: (id) => api.get(`/models/${id}/metrics`),
  activate: (id) => api.post(`/models/${id}/activate`),
  delete: (id) => api.delete(`/models/${id}`),
  compare: () => api.get('/models/compare'),
  getFeatureImportance: (id) => api.get(`/models/feature-importance/${id}`),
};

// Alert API
export const alertAPI = {
  getAll: (params) => api.get('/alerts', { params }),
  getActive: () => api.get('/alerts/active'),
  getById: (id) => api.get(`/alerts/${id}`),
  acknowledge: (id) => api.post(`/alerts/${id}/acknowledge`),
  acknowledgeMultiple: (alertIds) => api.post('/alerts/acknowledge-multiple', { alert_ids: alertIds }),
  create: (data) => api.post('/alerts', data),
  delete: (id) => api.delete(`/alerts/${id}`),
  getStatistics: () => api.get('/alerts/statistics'),
};

// Dashboard API
export const dashboardAPI = {
  getStats: () => api.get('/dashboard/stats'),
  getMachineHealth: () => api.get('/dashboard/machine-health'),
  getTrends: (params) => api.get('/dashboard/trends', { params }),
  getRecentAlerts: (limit = 10) => api.get('/dashboard/recent-alerts', { params: { limit } }),
  getPredictionSummary: (hours = 24) => api.get('/dashboard/prediction-summary', { params: { hours } }),
  getCostAnalysis: () => api.get('/dashboard/cost-analysis'),
};

// Explainability API
export const explainAPI = {
  shap: (sensorData) => api.post('/explain/shap', sensorData),
  lime: (sensorData) => api.post('/explain/lime', sensorData),
  combined: (sensorData) => api.post('/explain/combined', sensorData),
  getFeatureImportance: () => api.get('/explain/features'),
};

export default api;
