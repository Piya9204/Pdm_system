/**
 * Alerts Page Component
 * View and manage maintenance alerts
 */

import { useState, useEffect } from 'react';
import { 
  AlertTriangle, CheckCircle, Filter, Bell,
  RefreshCw, Check
} from 'lucide-react';
import { alertAPI } from '../services/api';
import AlertItem from '../components/AlertItem';
import toast from 'react-hot-toast';

export default function Alerts() {
  const [alerts, setAlerts] = useState([]);
  const [statistics, setStatistics] = useState(null);
  const [filter, setFilter] = useState('all'); // all, active, acknowledged
  const [severityFilter, setSeverityFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [selectedAlerts, setSelectedAlerts] = useState([]);

  useEffect(() => {
    fetchAlerts();
    fetchStatistics();
  }, []);

  const fetchAlerts = async () => {
    try {
      const response = await alertAPI.getAll({ per_page: 100 });
      setAlerts(response.data.alerts);
    } catch (error) {
      toast.error('Failed to load alerts');
    } finally {
      setLoading(false);
    }
  };

  const fetchStatistics = async () => {
    try {
      const response = await alertAPI.getStatistics();
      setStatistics(response.data.statistics);
    } catch (error) {
      console.error('Failed to fetch statistics:', error);
    }
  };

  const handleAcknowledge = async (alertId) => {
    try {
      await alertAPI.acknowledge(alertId);
      setAlerts(prev => prev.map(a => 
        a.id === alertId ? { ...a, is_acknowledged: true } : a
      ));
      fetchStatistics();
      toast.success('Alert acknowledged');
    } catch (error) {
      toast.error('Failed to acknowledge alert');
    }
  };

  const handleBulkAcknowledge = async () => {
    if (selectedAlerts.length === 0) {
      toast.error('Select alerts to acknowledge');
      return;
    }

    try {
      await alertAPI.acknowledgeMultiple(selectedAlerts);
      setAlerts(prev => prev.map(a => 
        selectedAlerts.includes(a.id) ? { ...a, is_acknowledged: true } : a
      ));
      setSelectedAlerts([]);
      fetchStatistics();
      toast.success(`${selectedAlerts.length} alerts acknowledged`);
    } catch (error) {
      toast.error('Failed to acknowledge alerts');
    }
  };

  const toggleAlertSelection = (alertId) => {
    setSelectedAlerts(prev => 
      prev.includes(alertId)
        ? prev.filter(id => id !== alertId)
        : [...prev, alertId]
    );
  };

  const filteredAlerts = alerts.filter(alert => {
    if (filter === 'active' && alert.is_acknowledged) return false;
    if (filter === 'acknowledged' && !alert.is_acknowledged) return false;
    if (severityFilter !== 'all' && alert.severity !== severityFilter) return false;
    return true;
  });

  const selectableAlerts = filteredAlerts.filter(a => !a.is_acknowledged);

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
          <h1 className="text-2xl font-bold text-gray-800">Alerts</h1>
          <p className="text-gray-500">Maintenance alerts and notifications</p>
        </div>
        <button 
          onClick={() => { fetchAlerts(); fetchStatistics(); }}
          className="flex items-center space-x-2 px-4 py-2 bg-white border rounded-lg hover:bg-gray-50"
        >
          <RefreshCw className="w-4 h-4" />
          <span>Refresh</span>
        </button>
      </div>

      {/* Statistics */}
      {statistics && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white rounded-xl shadow-sm p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Total Alerts</p>
                <p className="text-2xl font-bold text-gray-800">{statistics.total_alerts}</p>
              </div>
              <Bell className="w-8 h-8 text-gray-300" />
            </div>
          </div>
          <div className="bg-white rounded-xl shadow-sm p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Unacknowledged</p>
                <p className="text-2xl font-bold text-red-600">{statistics.unacknowledged}</p>
              </div>
              <AlertTriangle className="w-8 h-8 text-red-300" />
            </div>
          </div>
          <div className="bg-white rounded-xl shadow-sm p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Critical</p>
                <p className="text-2xl font-bold text-red-600">
                  {statistics.by_severity?.critical || 0}
                </p>
              </div>
              <div className="w-8 h-8 rounded-full bg-red-100 flex items-center justify-center">
                <span className="text-red-600 font-bold">!</span>
              </div>
            </div>
          </div>
          <div className="bg-white rounded-xl shadow-sm p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Last 24h</p>
                <p className="text-2xl font-bold text-gray-800">{statistics.alerts_last_24h}</p>
              </div>
              <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center">
                <span className="text-blue-600 text-sm">24h</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Filters and Actions */}
      <div className="bg-white rounded-xl shadow-sm p-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
              <Filter className="w-4 h-4 text-gray-400" />
              <select
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
                className="px-3 py-2 border rounded-lg focus:ring-2 focus:ring-primary-500"
              >
                <option value="all">All Alerts</option>
                <option value="active">Active Only</option>
                <option value="acknowledged">Acknowledged</option>
              </select>
            </div>
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="px-3 py-2 border rounded-lg focus:ring-2 focus:ring-primary-500"
            >
              <option value="all">All Severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </div>

          {selectedAlerts.length > 0 && (
            <button
              onClick={handleBulkAcknowledge}
              className="flex items-center space-x-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700"
            >
              <Check className="w-4 h-4" />
              <span>Acknowledge Selected ({selectedAlerts.length})</span>
            </button>
          )}
        </div>
      </div>

      {/* Alert List */}
      <div className="bg-white rounded-xl shadow-sm overflow-hidden">
        {filteredAlerts.length > 0 ? (
          <div className="divide-y divide-gray-100">
            {filteredAlerts.map(alert => (
              <div key={alert.id} className="flex items-start p-4 hover:bg-gray-50">
                {!alert.is_acknowledged && (
                  <input
                    type="checkbox"
                    checked={selectedAlerts.includes(alert.id)}
                    onChange={() => toggleAlertSelection(alert.id)}
                    className="mt-1 mr-4 h-4 w-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                  />
                )}
                <div className={`flex-1 ${alert.is_acknowledged ? 'ml-8' : ''}`}>
                  <AlertItem 
                    alert={alert} 
                    onAcknowledge={!alert.is_acknowledged ? handleAcknowledge : undefined}
                  />
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="p-12 text-center">
            <CheckCircle className="w-16 h-16 text-green-300 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-800">No alerts found</h3>
            <p className="text-gray-500 mt-1">
              {filter === 'active' 
                ? 'All alerts have been acknowledged' 
                : 'No alerts match your filters'}
            </p>
          </div>
        )}
      </div>

      {/* Summary */}
      <div className="text-sm text-gray-500 text-center">
        Showing {filteredAlerts.length} of {alerts.length} alerts
      </div>
    </div>
  );
}
