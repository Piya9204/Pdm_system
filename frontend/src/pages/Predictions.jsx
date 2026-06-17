/**
 * Predictions Page Component
 * Make predictions and view prediction history
 */

import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { 
  Activity, AlertTriangle, CheckCircle, Clock, 
  Play, History, Lightbulb 
} from 'lucide-react';
import { predictionAPI, machineAPI, explainAPI } from '../services/api';
import toast from 'react-hot-toast';

export default function Predictions() {
  const [searchParams] = useSearchParams();
  const [machines, setMachines] = useState([]);
  const [sensorData, setSensorData] = useState({
    machine_id: searchParams.get('machine') || '',
    vibration: 0.45,
    temperature: 65,
    pressure: 52,
    rpm: 1480,
  });
  const [prediction, setPrediction] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [loadingExplanation, setLoadingExplanation] = useState(false);
  const [activeTab, setActiveTab] = useState('predict');

  useEffect(() => {
    fetchMachines();
    fetchHistory();
  }, []);

  const fetchMachines = async () => {
    try {
      const response = await machineAPI.getAll();
      setMachines(response.data.machines);
    } catch (error) {
      console.error('Failed to fetch machines:', error);
    }
  };

  const fetchHistory = async () => {
    try {
      const response = await predictionAPI.getHistory({ per_page: 20 });
      setHistory(response.data.predictions);
    } catch (error) {
      console.error('Failed to fetch history:', error);
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setSensorData(prev => ({
      ...prev,
      [name]: name === 'machine_id' ? value : parseFloat(value)
    }));
  };

  const handlePredict = async (e) => {
    e.preventDefault();
    setLoading(true);
    setPrediction(null);
    setExplanation(null);

    try {
      const response = await predictionAPI.predict(sensorData);
      setPrediction(response.data.prediction);
      toast.success('Prediction completed');
      fetchHistory(); // Refresh history
    } catch (error) {
      toast.error(error.response?.data?.error || 'Prediction failed');
    } finally {
      setLoading(false);
    }
  };

  const handleExplain = async () => {
    if (!prediction) return;
    
    setLoadingExplanation(true);
    try {
      const response = await explainAPI.combined({
        vibration: sensorData.vibration,
        temperature: sensorData.temperature,
        pressure: sensorData.pressure,
        rpm: sensorData.rpm,
      });
      setExplanation(response.data.explanation);
    } catch (error) {
      toast.error('Explanation not available. Train a model first.');
    } finally {
      setLoadingExplanation(false);
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleString();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-800">Predictions</h1>
        <p className="text-gray-500">Make failure predictions and view history</p>
      </div>

      {/* Tabs */}
      <div className="flex space-x-1 bg-gray-100 rounded-lg p-1 w-fit">
        <button
          onClick={() => setActiveTab('predict')}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
            activeTab === 'predict' ? 'bg-white shadow text-primary-600' : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          <Play className="w-4 h-4" />
          <span>Make Prediction</span>
        </button>
        <button
          onClick={() => setActiveTab('history')}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
            activeTab === 'history' ? 'bg-white shadow text-primary-600' : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          <History className="w-4 h-4" />
          <span>History</span>
        </button>
      </div>

      {activeTab === 'predict' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Prediction Form */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-800 mb-6">Enter Sensor Readings</h2>
            <form onSubmit={handlePredict} className="space-y-5">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Machine
                </label>
                <select
                  name="machine_id"
                  value={sensorData.machine_id}
                  onChange={handleChange}
                  className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                >
                  <option value="">Select a machine (optional)</option>
                  {machines.map(machine => (
                    <option key={machine.id} value={machine.machine_id}>
                      {machine.machine_id} - {machine.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Vibration (0.0 - 1.0)
                  </label>
                  <input
                    type="number"
                    name="vibration"
                    value={sensorData.vibration}
                    onChange={handleChange}
                    step="0.01"
                    min="0"
                    max="1"
                    className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                    required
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
                    min="0"
                    max="150"
                    className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                    required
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
                    min="0"
                    max="150"
                    className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                    required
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
                    min="0"
                    max="3000"
                    className="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                    required
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 px-4 bg-primary-600 hover:bg-primary-700 text-white font-medium rounded-lg transition-colors disabled:opacity-50"
              >
                {loading ? (
                  <span className="flex items-center justify-center">
                    <Activity className="animate-spin w-5 h-5 mr-2" />
                    Analyzing...
                  </span>
                ) : (
                  <span className="flex items-center justify-center">
                    <Play className="w-5 h-5 mr-2" />
                    Run Prediction
                  </span>
                )}
              </button>
            </form>
          </div>

          {/* Prediction Result */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-800 mb-6">Prediction Result</h2>
            
            {prediction ? (
              <div className="space-y-6">
                {/* Main Result */}
                <div className={`p-6 rounded-xl ${
                  prediction.result === 'FAIL' 
                    ? 'bg-red-50 border-2 border-red-200' 
                    : 'bg-green-50 border-2 border-green-200'
                }`}>
                  <div className="flex items-center space-x-4">
                    {prediction.result === 'FAIL' ? (
                      <AlertTriangle className="w-12 h-12 text-red-500" />
                    ) : (
                      <CheckCircle className="w-12 h-12 text-green-500" />
                    )}
                    <div>
                      <h3 className={`text-2xl font-bold ${
                        prediction.result === 'FAIL' ? 'text-red-700' : 'text-green-700'
                      }`}>
                        {prediction.result}
                      </h3>
                      <p className="text-gray-600">
                        {(prediction.probability * 100).toFixed(1)}% probability
                      </p>
                    </div>
                  </div>
                </div>

                {/* Details */}
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-4 bg-gray-50 rounded-lg">
                    <p className="text-sm text-gray-500">Confidence</p>
                    <p className="text-lg font-semibold">{prediction.confidence}</p>
                  </div>
                  {prediction.time_to_failure_hours && (
                    <div className="p-4 bg-gray-50 rounded-lg">
                      <p className="text-sm text-gray-500">Est. Time to Failure</p>
                      <p className="text-lg font-semibold flex items-center">
                        <Clock className="w-4 h-4 mr-2" />
                        {prediction.time_to_failure_hours}h
                      </p>
                    </div>
                  )}
                </div>

                {/* Recommendation */}
                <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                  <h4 className="font-medium text-blue-800 mb-1">Recommendation</h4>
                  <p className="text-blue-700">{prediction.recommendation}</p>
                </div>

                {/* Contributing Factors */}
                {prediction.contributing_factors && Object.keys(prediction.contributing_factors).length > 0 && (
                  <div>
                    <h4 className="font-medium text-gray-800 mb-3">Contributing Factors</h4>
                    <div className="space-y-2">
                      {Object.entries(prediction.contributing_factors)
                        .sort((a, b) => b[1] - a[1])
                        .map(([factor, value]) => (
                          <div key={factor} className="flex items-center space-x-3">
                            <span className="text-sm text-gray-600 w-24 capitalize">{factor}</span>
                            <div className="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden">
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

                {/* Explain Button */}
                <button
                  onClick={handleExplain}
                  disabled={loadingExplanation}
                  className="w-full py-3 px-4 bg-gray-100 hover:bg-gray-200 text-gray-700 font-medium rounded-lg transition-colors flex items-center justify-center"
                >
                  {loadingExplanation ? (
                    <Activity className="animate-spin w-5 h-5 mr-2" />
                  ) : (
                    <Lightbulb className="w-5 h-5 mr-2" />
                  )}
                  Get Detailed Explanation
                </button>

                {/* Explanation Details */}
                {explanation && (
                  <div className="p-4 bg-yellow-50 rounded-lg border border-yellow-200">
                    <h4 className="font-medium text-yellow-800 mb-2 flex items-center">
                      <Lightbulb className="w-4 h-4 mr-2" />
                      AI Explanation (SHAP)
                    </h4>
                    <p className="text-sm text-yellow-700">
                      The model's prediction is based on the relative contribution of each sensor reading. 
                      Higher values indicate greater influence on the failure prediction.
                    </p>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-12 text-gray-500">
                <Activity className="w-16 h-16 mx-auto mb-4 opacity-30" />
                <p>Enter sensor values and click "Run Prediction" to see results</p>
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'history' && (
        <div className="bg-white rounded-xl shadow-sm overflow-hidden">
          <div className="p-6 border-b">
            <h2 className="text-lg font-semibold text-gray-800">Prediction History</h2>
          </div>
          
          {loadingHistory ? (
            <div className="p-8 text-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto"></div>
            </div>
          ) : history.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Date</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Machine</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Prediction</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Probability</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Confidence</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Sensors</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {history.map(pred => (
                    <tr key={pred.id} className="hover:bg-gray-50">
                      <td className="px-6 py-4 text-sm text-gray-600">
                        {formatDate(pred.created_at)}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-800">
                        {pred.machine_id || '-'}
                      </td>
                      <td className="px-6 py-4">
                        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                          pred.prediction === 'FAIL' 
                            ? 'bg-red-100 text-red-800' 
                            : 'bg-green-100 text-green-800'
                        }`}>
                          {pred.prediction}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-800">
                        {(pred.probability * 100).toFixed(1)}%
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-600">
                        {pred.confidence}
                      </td>
                      <td className="px-6 py-4 text-xs text-gray-500">
                        V: {pred.sensor_values?.vibration?.toFixed(2)} | 
                        T: {pred.sensor_values?.temperature?.toFixed(1)}° | 
                        P: {pred.sensor_values?.pressure?.toFixed(1)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-8 text-center text-gray-500">
              <History className="w-16 h-16 mx-auto mb-4 opacity-30" />
              <p>No prediction history yet</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
