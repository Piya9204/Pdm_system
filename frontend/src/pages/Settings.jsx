/**
 * Settings Page Component
 * Admin settings and user management
 */

import { useState, useEffect } from 'react';
import { 
  User, Shield, Bell, Database, 
  Save, RefreshCw
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { authAPI } from '../services/api';
import toast from 'react-hot-toast';

export default function Settings() {
  const { user } = useAuth();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('profile');

  useEffect(() => {
    if (user?.role === 'admin') {
      fetchUsers();
    } else {
      setLoading(false);
    }
  }, [user]);

  const fetchUsers = async () => {
    try {
      const response = await authAPI.getCurrentUser();
      // In a real app, we'd have a users list endpoint
      setUsers([response.data.user]);
    } catch (error) {
      console.error('Failed to fetch users:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-800">Settings</h1>
        <p className="text-gray-500">Manage your account and system settings</p>
      </div>

      {/* Tabs */}
      <div className="flex space-x-1 bg-gray-100 rounded-lg p-1 w-fit">
        <button
          onClick={() => setActiveTab('profile')}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
            activeTab === 'profile' ? 'bg-white shadow text-primary-600' : 'text-gray-600'
          }`}
        >
          <User className="w-4 h-4" />
          <span>Profile</span>
        </button>
        {user?.role === 'admin' && (
          <button
            onClick={() => setActiveTab('users')}
            className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
              activeTab === 'users' ? 'bg-white shadow text-primary-600' : 'text-gray-600'
            }`}
          >
            <Shield className="w-4 h-4" />
            <span>Users</span>
          </button>
        )}
        <button
          onClick={() => setActiveTab('system')}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors ${
            activeTab === 'system' ? 'bg-white shadow text-primary-600' : 'text-gray-600'
          }`}
        >
          <Database className="w-4 h-4" />
          <span>System</span>
        </button>
      </div>

      {/* Profile Tab */}
      {activeTab === 'profile' && (
        <div className="bg-white rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-6">Profile Information</h2>
          
          <div className="max-w-md space-y-6">
            <div className="flex items-center space-x-4">
              <div className="w-20 h-20 bg-primary-100 rounded-full flex items-center justify-center">
                <User className="w-10 h-10 text-primary-600" />
              </div>
              <div>
                <h3 className="font-semibold text-gray-800">{user?.username}</h3>
                <p className="text-gray-500 capitalize">{user?.role}</p>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Username
              </label>
              <input
                type="text"
                value={user?.username || ''}
                disabled
                className="w-full px-4 py-3 rounded-lg border border-gray-200 bg-gray-50 text-gray-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Email
              </label>
              <input
                type="email"
                value={user?.email || ''}
                disabled
                className="w-full px-4 py-3 rounded-lg border border-gray-200 bg-gray-50 text-gray-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Role
              </label>
              <input
                type="text"
                value={user?.role || ''}
                disabled
                className="w-full px-4 py-3 rounded-lg border border-gray-200 bg-gray-50 text-gray-500 capitalize"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Account Created
              </label>
              <input
                type="text"
                value={user?.created_at ? new Date(user.created_at).toLocaleDateString() : '-'}
                disabled
                className="w-full px-4 py-3 rounded-lg border border-gray-200 bg-gray-50 text-gray-500"
              />
            </div>
          </div>
        </div>
      )}

      {/* Users Tab (Admin only) */}
      {activeTab === 'users' && user?.role === 'admin' && (
        <div className="bg-white rounded-xl shadow-sm p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-semibold text-gray-800">User Management</h2>
            <button 
              onClick={fetchUsers}
              className="flex items-center space-x-2 px-4 py-2 bg-gray-100 rounded-lg hover:bg-gray-200"
            >
              <RefreshCw className="w-4 h-4" />
              <span>Refresh</span>
            </button>
          </div>

          <p className="text-gray-600 mb-4">
            User management is available through the API. Use the registration endpoint 
            to create new users with different roles.
          </p>

          <div className="bg-gray-50 rounded-lg p-4">
            <h3 className="font-medium text-gray-800 mb-2">Available Roles</h3>
            <div className="space-y-2 text-sm">
              <div className="flex items-center space-x-3">
                <span className="px-2 py-1 bg-red-100 text-red-700 rounded">admin</span>
                <span className="text-gray-600">Full access to all features, user management</span>
              </div>
              <div className="flex items-center space-x-3">
                <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded">engineer</span>
                <span className="text-gray-600">Access to predictions, data, models, alerts</span>
              </div>
              <div className="flex items-center space-x-3">
                <span className="px-2 py-1 bg-green-100 text-green-700 rounded">operator</span>
                <span className="text-gray-600">View dashboard, predictions, and alerts only</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* System Tab */}
      {activeTab === 'system' && (
        <div className="space-y-6">
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-800 mb-6">System Information</h2>
            
            <div className="grid grid-cols-2 gap-6">
              <div className="p-4 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-500">Application Version</p>
                <p className="text-lg font-semibold">1.0.0</p>
              </div>
              <div className="p-4 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-500">API Status</p>
                <p className="text-lg font-semibold text-green-600">Online</p>
              </div>
              <div className="p-4 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-500">Database</p>
                <p className="text-lg font-semibold">SQLite</p>
              </div>
              <div className="p-4 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-500">ML Framework</p>
                <p className="text-lg font-semibold">Scikit-learn + TensorFlow</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-800 mb-4">API Endpoints</h2>
            <div className="bg-gray-50 rounded-lg p-4">
              <code className="text-sm">
                <p className="text-gray-600 mb-2">Base URL: http://localhost:5000/api</p>
                <p className="text-gray-600">Documentation: /api/docs</p>
              </code>
            </div>
          </div>

          <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-4">
            <h3 className="font-medium text-yellow-800 mb-2">Development Mode</h3>
            <p className="text-sm text-yellow-700">
              This system is running in development mode. For production deployment, 
              ensure you change the JWT secret key and use a production database.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
