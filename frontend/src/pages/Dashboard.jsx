/**
 * Dashboard Page Component
 * Main landing page showing KPIs, machine health, and alerts
 */

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  Activity, AlertTriangle, Target, IndianRupee, 
  RefreshCw, TrendingUp 
} from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { dashboardAPI, alertAPI } from '../services/api';
import StatCard from '../components/StatCard';
import MachineCard from '../components/MachineCard';
import AlertItem from '../components/AlertItem';
import toast from 'react-hot-toast';

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [machines, setMachines] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [trends, setTrends] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const fetchData = async () => {
    try {
      const [statsRes, machinesRes, alertsRes, trendsRes] = await Promise.all([
        dashboardAPI.getStats(),
        dashboardAPI.getMachineHealth(),
        dashboardAPI.getRecentAlerts(5),
        dashboardAPI.getTrends({ hours: 24 }),
      ]);

      setStats(statsRes.data.stats);
      setMachines(machinesRes.data.machines);
      setAlerts(alertsRes.data.alerts);
      setTrends(trendsRes.data.trends);
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
      toast.error('Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000); // Refresh every 30 seconds
    return () => clearInterval(interval);
  }, []);

  const handleAcknowledge = async (alertId) => {
    try {
      await alertAPI.acknowledge(alertId);
      setAlerts(prev => prev.map(a => 
        a.id === alertId ? { ...a, is_acknowledged: true } : a
      ));
      toast.success('Alert acknowledged');
    } catch (error) {
      toast.error('Failed to acknowledge alert');
    }
  };

  const formatCurrency = (value) => {
    if (value >= 10000000) return `₹${(value / 10000000).toFixed(1)} Cr`;
    if (value >= 100000) return `₹${(value / 100000).toFixed(1)} L`;
    return `₹${value.toLocaleString()}`;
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
          <h1 className="text-2xl font-bold text-gray-800">Dashboard</h1>
          <p className="text-gray-500">Predictive Maintenance Overview</p>
        </div>
        <button 
          onClick={fetchData}
          className="flex items-center space-x-2 px-4 py-2 bg-white border rounded-lg hover:bg-gray-50"
        >
          <RefreshCw className="w-4 h-4" />
          <span>Refresh</span>
        </button>
      </div>

      {/* KPI Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          title="Total Machines"
          value={stats?.total_machines || 0}
          subtitle={`${machines.filter(m => m.status === 'healthy').length} healthy`}
          icon={Activity}
          color="primary"
        />
        <StatCard
          title="High-Risk Alerts"
          value={stats?.high_risk_alerts || 0}
          subtitle="Require attention"
          icon={AlertTriangle}
          color={stats?.high_risk_alerts > 0 ? 'danger' : 'success'}
        />
        <StatCard
          title="Model Accuracy"
          value={stats?.model_accuracy ? `${stats.model_accuracy}%` : 'N/A'}
          subtitle="Active model performance"
          icon={Target}
          color="success"
        />
        <StatCard
          title="Est. Cost Saved"
          value={stats?.estimated_cost_saved ? formatCurrency(stats.estimated_cost_saved) : '₹0'}
          subtitle="Through predictions"
          icon={IndianRupee}
          color="primary"
        />
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Machine Health - Takes 2 columns */}
        <div className="lg:col-span-2">
          <div className="bg-white rounded-xl shadow-sm p-6">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-lg font-semibold text-gray-800">Machine Health Status</h2>
              <div className="flex items-center space-x-4 text-sm">
                <span className="flex items-center">
                  <span className="w-3 h-3 bg-success-500 rounded-full mr-2"></span>
                  Healthy
                </span>
                <span className="flex items-center">
                  <span className="w-3 h-3 bg-warning-500 rounded-full mr-2"></span>
                  Warning
                </span>
                <span className="flex items-center">
                  <span className="w-3 h-3 bg-danger-500 rounded-full mr-2"></span>
                  Critical
                </span>
              </div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {machines.map(machine => (
                <MachineCard
                  key={machine.id}
                  machine={machine}
                  onClick={() => navigate(`/predictions?machine=${machine.machine_id}`)}
                />
              ))}
            </div>
          </div>
        </div>

        {/* Alert Feed */}
        <div className="lg:col-span-1">
          <div className="bg-white rounded-xl shadow-sm p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-800">Recent Alerts</h2>
              <button 
                onClick={() => navigate('/alerts')}
                className="text-sm text-primary-600 hover:text-primary-700"
              >
                View All
              </button>
            </div>
            <div className="space-y-3">
              {alerts.length > 0 ? (
                alerts.map(alert => (
                  <AlertItem
                    key={alert.id}
                    alert={alert}
                    onAcknowledge={handleAcknowledge}
                  />
                ))
              ) : (
                <div className="text-center py-8 text-gray-500">
                  <AlertTriangle className="w-12 h-12 mx-auto mb-3 opacity-50" />
                  <p>No recent alerts</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Sensor Trends Chart */}
      <div className="bg-white rounded-xl shadow-sm p-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-800">Sensor Trends (24h)</h2>
          <TrendingUp className="w-5 h-5 text-gray-400" />
        </div>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={trends}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis 
                dataKey="timestamp" 
                tick={{ fontSize: 12 }}
                tickFormatter={(value) => {
                  const date = new Date(value);
                  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
                }}
              />
              <YAxis yAxisId="left" tick={{ fontSize: 12 }} />
              <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 12 }} />
              <Tooltip 
                labelFormatter={(value) => new Date(value).toLocaleString()}
                contentStyle={{ borderRadius: '8px', border: '1px solid #e5e7eb' }}
              />
              <Legend />
              <Line 
                yAxisId="left"
                type="monotone" 
                dataKey="vibration" 
                stroke="#ef4444" 
                strokeWidth={2}
                dot={false}
                name="Vibration"
              />
              <Line 
                yAxisId="right"
                type="monotone" 
                dataKey="temperature" 
                stroke="#f59e0b" 
                strokeWidth={2}
                dot={false}
                name="Temperature (°C)"
              />
              <Line 
                yAxisId="left"
                type="monotone" 
                dataKey="pressure" 
                stroke="#3b82f6" 
                strokeWidth={2}
                dot={false}
                name="Pressure"
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
