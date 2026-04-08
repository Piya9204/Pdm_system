/**
 * Explainability Page Component
 * View XAI explanations using SHAP and LIME
 */

import { useState, useEffect } from 'react';
import { 
  Lightbulb, Play, BarChart3, Info
} from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { explainAPI, modelAPI } from '../services/api';
import toast from 'react-hot-toast';

export default function Explainability() {
  const [sensorData, setSensorData] = useState({
    vibration: 0.65,
    temperature: 75,
    pressure: 58,
    rpm: 1520,
  });
  const [explanation, setExplanation] = useState(null);
  const [featureImportance, setFeatureImportance] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadingFeatures, setLoadingFeatures] = useState(true);

  useEffect(() => {
    fetchFeatureImportance();
  }, []);

  const fetchFeatureImportance = async () => {
    try {
      const response = await explainAPI.getFeatureImportance();
      setFeatureImportance(response.data.feature_importance);
    } catch (error) {
      console.log('Feature importance not available yet');
    } finally {
      setLoadingFeatures(false);
    }
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setSensorData(prev => ({
      ...prev,
      [name]: parseFloat(value)
    }));
  };

  const handleExplain = async () => {
    setLoading(true);
    try {
      const response = await explainAPI.combined({
        ...sensorData,
        include_plots: false
      });
      setExplanation(response.data.explanation);
    } catch (error) {
      toast.error('Explanation not available. Train a model first.');
    } finally {
      setLoading(false);
    }
  };

  const getShapChartData = () => {
    if (!explanation?.explanations?.shap?.contributions) return [];
    
    const contributions = explanation.explanations.shap.contributions;
    return Object.entries(contributions)
      .map(([name, data]) => ({
        name: name,
        value: data.shap_value,
        percentage: data.contribution_percentage * 100,
        direction: data.direction
      }))
      .sort((a, b) => Math.abs(b.value) - Math.abs(a.value))
      .slice(0, 8);
  };

  const getFeatureImportanceData = () => {
    if (!featureImportance) return [];
    
    return Object.entries(featureImportance)
      .filter(([key]) => !key.includes('_rolling') && key !== 'message')
      .map(([name, value]) => ({
        name: name,
        importance: (value * 100).toFixed(1)
      }))
      .sort((a, b) => b.importance - a.importance)
      .slice(0, 8);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-800">Explainable AI</h1>
        <p className="text-gray-500">Understand why the model makes predictions</p>
      </div>

      {/* Info Banner */}
      <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-4">
        <div className="flex items-start space-x-3">
          <Info className="w-5 h-5 text-yellow-600 mt-0.5" />
          <div>
            <h3 className="font-medium text-yellow-800">About Explainable AI</h3>
            <p className="text-sm text-yellow-700 mt-1">
              We use <strong>SHAP</strong> (SHapley Additive exPlanations) and <strong>LIME</strong> 
              (Local Interpretable Model-agnostic Explanations) to explain why the model predicts 
              failure or healthy status. These techniques help maintenance engineers understand 
              which sensors contribute most to a prediction.
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input Form */}
        <div className="bg-white rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-6 flex items-center">
            <Lightbulb className="w-5 h-5 mr-2" />
            Get Prediction Explanation
          </h2>

          <div className="space-y-4 mb-6">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Vibration (0-1)
                </label>
                <input
                  type="number"
                  name="vibration"
                  value={sensorData.vibration}
                  onChange={handleChange}
                  step="0.01"
                  min="0"
                  max="1"
                  className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-primary-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Temperature (°C)
                </label>
                <input
                  type="number"
                  name="temperature"
                  value={sensorData.temperature}
                  onChange={handleChange}
                  step="0.1"
                  className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-primary-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Pressure
                </label>
                <input
                  type="number"
                  name="pressure"
                  value={sensorData.pressure}
                  onChange={handleChange}
                  step="0.1"
                  className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-primary-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  RPM
                </label>
                <input
                  type="number"
                  name="rpm"
                  value={sensorData.rpm}
                  onChange={handleChange}
                  step="1"
                  className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-primary-500"
                />
              </div>
            </div>

            <button
              onClick={handleExplain}
              disabled={loading}
              className="w-full py-3 px-4 bg-primary-600 hover:bg-primary-700 text-white font-medium rounded-lg transition-colors disabled:opacity-50 flex items-center justify-center"
            >
              {loading ? (
                <>
                  <Lightbulb className="w-5 h-5 mr-2 animate-pulse" />
                  Generating Explanation...
                </>
              ) : (
                <>
                  <Play className="w-5 h-5 mr-2" />
                  Explain Prediction
                </>
              )}
            </button>
          </div>

          {/* SHAP Explanation */}
          {explanation?.explanations?.shap && (
            <div className="mt-6">
              <h3 className="font-medium text-gray-800 mb-4">SHAP Analysis</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={getShapChartData()} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis type="number" />
                    <YAxis dataKey="name" type="category" width={100} tick={{ fontSize: 12 }} />
                    <Tooltip formatter={(v) => v.toFixed(4)} />
                    <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                      {getShapChartData().map((entry, index) => (
                        <Cell 
                          key={`cell-${index}`} 
                          fill={entry.direction === 'increases_risk' ? '#ef4444' : '#22c55e'} 
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-4 flex items-center justify-center space-x-6 text-sm">
                <span className="flex items-center">
                  <span className="w-3 h-3 bg-red-500 rounded mr-2"></span>
                  Increases failure risk
                </span>
                <span className="flex items-center">
                  <span className="w-3 h-3 bg-green-500 rounded mr-2"></span>
                  Decreases failure risk
                </span>
              </div>
            </div>
          )}
        </div>

        {/* Global Feature Importance */}
        <div className="bg-white rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-6 flex items-center">
            <BarChart3 className="w-5 h-5 mr-2" />
            Global Feature Importance
          </h2>

          {loadingFeatures ? (
            <div className="h-64 flex items-center justify-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
            </div>
          ) : featureImportance && !featureImportance.message ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={getFeatureImportanceData()} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" tickFormatter={(v) => `${v}%`} />
                  <YAxis dataKey="name" type="category" width={100} tick={{ fontSize: 12 }} />
                  <Tooltip formatter={(v) => `${v}%`} />
                  <Bar dataKey="importance" fill="#3b82f6" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 flex items-center justify-center text-gray-500">
              <div className="text-center">
                <BarChart3 className="w-12 h-12 mx-auto mb-3 opacity-30" />
                <p>Train a Random Forest model to see feature importance</p>
              </div>
            </div>
          )}

          {/* Top Contributors */}
          {explanation?.top_contributors && Object.keys(explanation.top_contributors).length > 0 && (
            <div className="mt-6 p-4 bg-gray-50 rounded-lg">
              <h4 className="font-medium text-gray-800 mb-3">Top Contributors to This Prediction</h4>
              <div className="space-y-2">
                {Object.entries(explanation.top_contributors).map(([factor, value]) => (
                  <div key={factor} className="flex items-center space-x-3">
                    <span className="text-sm text-gray-600 w-28 capitalize">{factor}</span>
                    <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden">
                      <div 
                        className="h-full bg-primary-500"
                        style={{ width: `${value * 100}%` }}
                      />
                    </div>
                    <span className="text-sm font-medium w-12 text-right">
                      {(value * 100).toFixed(0)}%
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Explanation Text */}
      <div className="bg-white rounded-xl shadow-sm p-6">
        <h2 className="text-lg font-semibold text-gray-800 mb-4">How to Interpret</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <h3 className="font-medium text-gray-700 mb-2">SHAP Values</h3>
            <p className="text-sm text-gray-600">
              SHAP values show how each feature contributes to the prediction. 
              <strong className="text-red-600"> Positive values</strong> push the prediction 
              toward failure, while <strong className="text-green-600"> negative values</strong> push 
              toward healthy status. The magnitude indicates the strength of the contribution.
            </p>
          </div>
          <div>
            <h3 className="font-medium text-gray-700 mb-2">Feature Importance</h3>
            <p className="text-sm text-gray-600">
              Global feature importance shows which sensors are most influential across all predictions. 
              Higher importance means the model relies more on that feature to make decisions. 
              This helps prioritize which sensors need closest monitoring.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
