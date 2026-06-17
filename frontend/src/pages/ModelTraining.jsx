/**
 * Model Training Page Component
 * Train ML models and compare performance
 */

import { useState, useEffect } from 'react';
import { 
  Brain, Play, CheckCircle, Target, Clock,
  BarChart3, Zap, RefreshCw
} from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar } from 'recharts';
import { modelAPI, datasetAPI } from '../services/api';
import toast from 'react-hot-toast';

const MODEL_TYPES = [
  { id: 'random_forest', name: 'Random Forest', description: 'Ensemble learning with decision trees' },
  { id: 'svm', name: 'Support Vector Machine', description: 'Classification with hyperplane separation' },
  { id: 'lstm', name: 'LSTM Neural Network', description: 'Deep learning for time-series patterns' },
];

export default function ModelTraining() {
  const [models, setModels] = useState([]);
  const [datasets, setDatasets] = useState([]);
  const [comparison, setComparison] = useState(null);
  const [selectedDataset, setSelectedDataset] = useState('');
  const [selectedModelType, setSelectedModelType] = useState('random_forest');
  const [modelName, setModelName] = useState('');
  const [training, setTraining] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [modelsRes, datasetsRes, comparisonRes] = await Promise.all([
        modelAPI.getAll(),
        datasetAPI.getAll(),
        modelAPI.compare(),
      ]);
      
      setModels(modelsRes.data.models);
      setDatasets(datasetsRes.data.datasets.filter(d => d.is_preprocessed));
      setComparison(comparisonRes.data);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleTrain = async (e) => {
    e.preventDefault();
    
    if (!selectedDataset) {
      toast.error('Please select a dataset');
      return;
    }

    setTraining(true);
    try {
      const response = await modelAPI.train({
        model_type: selectedModelType,
        dataset_id: parseInt(selectedDataset),
        name: modelName || undefined,
      });
      
      toast.success(`${selectedModelType} model trained successfully!`);
      fetchData();
      setModelName('');
    } catch (error) {
      toast.error(error.response?.data?.error || 'Training failed');
    } finally {
      setTraining(false);
    }
  };

  const handleActivate = async (modelId) => {
    try {
      await modelAPI.activate(modelId);
      toast.success('Model activated');
      fetchData();
    } catch (error) {
      toast.error('Failed to activate model');
    }
  };

  const formatMetric = (value) => {
    if (value === null || value === undefined) return '-';
    return (value * 100).toFixed(1) + '%';
  };

  const getMetricsChartData = () => {
    if (!comparison?.models) return [];
    
    return comparison.models.map(model => ({
      name: model.type.toUpperCase(),
      Accuracy: (model.accuracy || 0) * 100,
      Precision: (model.precision || 0) * 100,
      Recall: (model.recall || 0) * 100,
      'F1 Score': (model.f1_score || 0) * 100,
    }));
  };

  const getRadarData = () => {
    if (!comparison?.models) return [];
    
    const metrics = ['accuracy', 'precision', 'recall', 'f1_score', 'roc_auc'];
    return metrics.map(metric => {
      const dataPoint = { metric: metric.replace('_', ' ').toUpperCase() };
      comparison.models.forEach(model => {
        dataPoint[model.type] = (model[metric] || 0) * 100;
      });
      return dataPoint;
    });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">Model Training</h1>
          <p className="text-gray-500">Train and compare ML models</p>
        </div>
        <button 
          onClick={fetchData}
          className="flex items-center space-x-2 px-4 py-2 bg-white border rounded-lg hover:bg-gray-50"
        >
          <RefreshCw className="w-4 h-4" />
          <span>Refresh</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Training Form */}
        <div className="bg-white rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-6">Train New Model</h2>
          
          <form onSubmit={handleTrain} className="space-y-5">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Dataset
              </label>
              <select
                value={selectedDataset}
                onChange={(e) => setSelectedDataset(e.target.value)}
                className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                required
              >
                <option value="">Select preprocessed dataset</option>
                {datasets.map(dataset => (
                  <option key={dataset.id} value={dataset.id}>
                    {dataset.original_filename} ({dataset.rows} rows)
                  </option>
                ))}
              </select>
              {datasets.length === 0 && (
                <p className="text-sm text-yellow-600 mt-1">
                  No preprocessed datasets. Upload and preprocess data first.
                </p>
              )}
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-3">
                Model Type
              </label>
              <div className="space-y-2">
                {MODEL_TYPES.map(type => (
                  <label
                    key={type.id}
                    className={`flex items-start p-3 rounded-lg border cursor-pointer transition-colors ${
                      selectedModelType === type.id
                        ? 'border-primary-500 bg-primary-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <input
                      type="radio"
                      name="modelType"
                      value={type.id}
                      checked={selectedModelType === type.id}
                      onChange={(e) => setSelectedModelType(e.target.value)}
                      className="mt-1 mr-3"
                    />
                    <div>
                      <p className="font-medium text-gray-800">{type.name}</p>
                      <p className="text-sm text-gray-500">{type.description}</p>
                    </div>
                  </label>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Model Name (Optional)
              </label>
              <input
                type="text"
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
                placeholder="e.g., RF Model v2"
                className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
              />
            </div>

            <button
              type="submit"
              disabled={training || !selectedDataset}
              className="w-full py-3 px-4 bg-primary-600 hover:bg-primary-700 text-white font-medium rounded-lg transition-colors disabled:opacity-50 flex items-center justify-center"
            >
              {training ? (
                <>
                  <Brain className="w-5 h-5 mr-2 animate-pulse" />
                  Training... (may take a few minutes)
                </>
              ) : (
                <>
                  <Play className="w-5 h-5 mr-2" />
                  Start Training
                </>
              )}
            </button>
          </form>
        </div>

        {/* Trained Models */}
        <div className="lg:col-span-2 bg-white rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-6">Trained Models</h2>
          
          {models.length > 0 ? (
            <div className="space-y-4">
              {models.map(model => (
                <div 
                  key={model.id}
                  className={`p-4 rounded-lg border ${
                    model.is_active ? 'border-green-200 bg-green-50' : 'border-gray-200'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex items-start space-x-3">
                      <div className={`p-2 rounded-lg ${
                        model.is_active ? 'bg-green-100' : 'bg-gray-100'
                      }`}>
                        <Brain className={`w-5 h-5 ${
                          model.is_active ? 'text-green-600' : 'text-gray-600'
                        }`} />
                      </div>
                      <div>
                        <div className="flex items-center space-x-2">
                          <h3 className="font-medium text-gray-800">{model.name}</h3>
                          {model.is_active && (
                            <span className="px-2 py-0.5 bg-green-100 text-green-700 text-xs rounded-full">
                              Active
                            </span>
                          )}
                        </div>
                        <p className="text-sm text-gray-500 capitalize">{model.model_type}</p>
                      </div>
                    </div>
                    {!model.is_active && (
                      <button
                        onClick={() => handleActivate(model.id)}
                        className="px-3 py-1.5 text-sm bg-primary-100 text-primary-700 rounded-lg hover:bg-primary-200"
                      >
                        Activate
                      </button>
                    )}
                  </div>

                  {/* Metrics */}
                  <div className="mt-4 grid grid-cols-5 gap-3">
                    <div className="text-center">
                      <p className="text-xs text-gray-500">Accuracy</p>
                      <p className="text-lg font-semibold text-gray-800">
                        {formatMetric(model.metrics?.accuracy)}
                      </p>
                    </div>
                    <div className="text-center">
                      <p className="text-xs text-gray-500">Precision</p>
                      <p className="text-lg font-semibold text-gray-800">
                        {formatMetric(model.metrics?.precision)}
                      </p>
                    </div>
                    <div className="text-center">
                      <p className="text-xs text-gray-500">Recall</p>
                      <p className="text-lg font-semibold text-gray-800">
                        {formatMetric(model.metrics?.recall)}
                      </p>
                    </div>
                    <div className="text-center">
                      <p className="text-xs text-gray-500">F1 Score</p>
                      <p className="text-lg font-semibold text-gray-800">
                        {formatMetric(model.metrics?.f1_score)}
                      </p>
                    </div>
                    <div className="text-center">
                      <p className="text-xs text-gray-500">ROC AUC</p>
                      <p className="text-lg font-semibold text-gray-800">
                        {formatMetric(model.metrics?.roc_auc)}
                      </p>
                    </div>
                  </div>

                  <div className="mt-3 flex items-center text-xs text-gray-500">
                    <Clock className="w-3 h-3 mr-1" />
                    Training time: {model.training_time_seconds?.toFixed(1)}s
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-12 text-gray-500">
              <Brain className="w-16 h-16 mx-auto mb-4 opacity-30" />
              <p>No models trained yet</p>
              <p className="text-sm mt-1">Train your first model using the form</p>
            </div>
          )}
        </div>
      </div>

      {/* Model Comparison Charts */}
      {comparison?.models?.length > 0 && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Bar Chart */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-800 mb-6 flex items-center">
              <BarChart3 className="w-5 h-5 mr-2" />
              Performance Comparison
            </h2>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={getMetricsChartData()}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" />
                  <YAxis domain={[0, 100]} tickFormatter={(v) => `${v}%`} />
                  <Tooltip formatter={(v) => `${v.toFixed(1)}%`} />
                  <Legend />
                  <Bar dataKey="Accuracy" fill="#3b82f6" />
                  <Bar dataKey="Precision" fill="#22c55e" />
                  <Bar dataKey="Recall" fill="#f59e0b" />
                  <Bar dataKey="F1 Score" fill="#ef4444" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Best Model Highlight */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-800 mb-6 flex items-center">
              <Zap className="w-5 h-5 mr-2" />
              Best Models by Metric
            </h2>
            <div className="space-y-4">
              {comparison.best_by_metric && Object.entries(comparison.best_by_metric).map(([metric, data]) => (
                <div key={metric} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                  <div>
                    <p className="text-sm text-gray-500 capitalize">{metric.replace('_', ' ')}</p>
                    <p className="font-medium text-gray-800">{data.model_name}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-2xl font-bold text-primary-600">
                      {(data.value * 100).toFixed(1)}%
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
