/**
 * Machine Card Component
 * Displays individual machine status and health
 */

import { Activity, Thermometer, Gauge, RotateCw } from 'lucide-react';

const statusColors = {
  healthy: 'bg-success-500',
  warning: 'bg-warning-500',
  critical: 'bg-danger-500',
  maintenance: 'bg-gray-400',
};

const statusLabels = {
  healthy: 'Healthy',
  warning: 'Warning',
  critical: 'Critical',
  maintenance: 'Maintenance',
};

export default function MachineCard({ machine, onClick }) {
  const readings = machine.latest_readings || {};

  return (
    <div 
      onClick={onClick}
      className="bg-white rounded-xl shadow-sm p-5 card-hover cursor-pointer"
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="font-semibold text-gray-800">{machine.name}</h3>
          <p className="text-sm text-gray-500">{machine.machine_id}</p>
        </div>
        <div className="flex items-center space-x-2">
          <span className={`relative flex h-3 w-3`}>
            <span className={`animate-ping-slow absolute inline-flex h-full w-full rounded-full opacity-75 ${statusColors[machine.status]}`}></span>
            <span className={`relative inline-flex rounded-full h-3 w-3 ${statusColors[machine.status]}`}></span>
          </span>
          <span className={`text-sm font-medium ${
            machine.status === 'healthy' ? 'text-success-600' :
            machine.status === 'warning' ? 'text-warning-600' :
            machine.status === 'critical' ? 'text-danger-600' :
            'text-gray-600'
          }`}>
            {statusLabels[machine.status]}
          </span>
        </div>
      </div>

      {/* Health Score */}
      {machine.health_score !== null && (
        <div className="mb-4">
          <div className="flex items-center justify-between text-sm mb-1">
            <span className="text-gray-500">Health Score</span>
            <span className="font-medium">{machine.health_score}%</span>
          </div>
          <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
            <div 
              className={`h-full transition-all duration-500 ${
                machine.health_score >= 80 ? 'bg-success-500' :
                machine.health_score >= 50 ? 'bg-warning-500' :
                'bg-danger-500'
              }`}
              style={{ width: `${machine.health_score}%` }}
            />
          </div>
        </div>
      )}

      {/* Sensor Readings */}
      <div className="grid grid-cols-2 gap-3">
        <div className="flex items-center space-x-2 text-sm">
          <Activity className="w-4 h-4 text-gray-400" />
          <span className="text-gray-500">Vibration:</span>
          <span className="font-medium">
            {readings.vibration?.toFixed(2) || '-'}
          </span>
        </div>
        <div className="flex items-center space-x-2 text-sm">
          <Thermometer className="w-4 h-4 text-gray-400" />
          <span className="text-gray-500">Temp:</span>
          <span className="font-medium">
            {readings.temperature?.toFixed(1) || '-'}°C
          </span>
        </div>
        <div className="flex items-center space-x-2 text-sm">
          <Gauge className="w-4 h-4 text-gray-400" />
          <span className="text-gray-500">Pressure:</span>
          <span className="font-medium">
            {readings.pressure?.toFixed(1) || '-'}
          </span>
        </div>
        <div className="flex items-center space-x-2 text-sm">
          <RotateCw className="w-4 h-4 text-gray-400" />
          <span className="text-gray-500">RPM:</span>
          <span className="font-medium">
            {readings.rpm?.toFixed(0) || '-'}
          </span>
        </div>
      </div>
    </div>
  );
}
