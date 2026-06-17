/**
 * Alert Item Component
 * Displays individual alert in the alert feed
 */

import { AlertTriangle, AlertCircle, Info, CheckCircle } from 'lucide-react';

const severityConfig = {
  critical: {
    icon: AlertTriangle,
    bg: 'bg-red-50',
    border: 'border-red-200',
    text: 'text-red-700',
    iconColor: 'text-red-500',
  },
  high: {
    icon: AlertCircle,
    bg: 'bg-orange-50',
    border: 'border-orange-200',
    text: 'text-orange-700',
    iconColor: 'text-orange-500',
  },
  medium: {
    icon: Info,
    bg: 'bg-yellow-50',
    border: 'border-yellow-200',
    text: 'text-yellow-700',
    iconColor: 'text-yellow-500',
  },
  low: {
    icon: Info,
    bg: 'bg-blue-50',
    border: 'border-blue-200',
    text: 'text-blue-700',
    iconColor: 'text-blue-500',
  },
};

export default function AlertItem({ alert, onAcknowledge }) {
  const config = severityConfig[alert.severity] || severityConfig.medium;
  const Icon = config.icon;

  const formatTime = (dateString) => {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    
    if (diff < 60000) return 'Just now';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    return date.toLocaleDateString();
  };

  return (
    <div className={`p-4 rounded-lg border ${config.bg} ${config.border}`}>
      <div className="flex items-start space-x-3">
        <Icon className={`w-5 h-5 mt-0.5 ${config.iconColor}`} />
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between">
            <h4 className={`font-medium ${config.text}`}>{alert.title}</h4>
            <span className="text-xs text-gray-500">
              {formatTime(alert.created_at)}
            </span>
          </div>
          {alert.message && (
            <p className="mt-1 text-sm text-gray-600">{alert.message}</p>
          )}
          {alert.machine_code && (
            <p className="mt-1 text-xs text-gray-500">
              Machine: {alert.machine_code} - {alert.machine_name}
            </p>
          )}
          {!alert.is_acknowledged && onAcknowledge && (
            <button
              onClick={() => onAcknowledge(alert.id)}
              className="mt-2 flex items-center space-x-1 text-sm text-primary-600 hover:text-primary-700"
            >
              <CheckCircle className="w-4 h-4" />
              <span>Acknowledge</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
