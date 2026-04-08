/**
 * Cost Analysis Page Component
 * Compare reactive vs predictive maintenance costs
 */

import { useState, useEffect } from 'react';
import { 
  IndianRupee, TrendingDown, Clock, Download,
  AlertTriangle, CheckCircle, Calculator
} from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, PieChart, Pie, Legend } from 'recharts';
import { dashboardAPI } from '../services/api';
import { jsPDF } from 'jspdf';
import toast from 'react-hot-toast';

export default function CostAnalysis() {
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAnalysis();
  }, []);

  const fetchAnalysis = async () => {
    try {
      const response = await dashboardAPI.getCostAnalysis();
      setAnalysis(response.data.cost_analysis);
    } catch (error) {
      toast.error('Failed to load cost analysis');
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (value) => {
    if (value >= 10000000) return `₹${(value / 10000000).toFixed(2)} Cr`;
    if (value >= 100000) return `₹${(value / 100000).toFixed(2)} L`;
    if (value >= 1000) return `₹${(value / 1000).toFixed(2)} K`;
    return `₹${value.toLocaleString()}`;
  };

  const exportPDF = () => {
    if (!analysis) return;

    const doc = new jsPDF();
    
    // Title
    doc.setFontSize(20);
    doc.text('Cost-Benefit Analysis Report', 20, 20);
    doc.setFontSize(12);
    doc.text('Predictive Maintenance System', 20, 30);
    doc.text(`Generated: ${new Date().toLocaleDateString()}`, 20, 38);

    // Reactive Maintenance Section
    doc.setFontSize(14);
    doc.text('Reactive Maintenance (Without Prediction)', 20, 55);
    doc.setFontSize(11);
    doc.text(`Estimated Failures: ${analysis.reactive_maintenance.estimated_failures}`, 25, 65);
    doc.text(`Cost per Failure: ${formatCurrency(analysis.reactive_maintenance.cost_per_failure)}`, 25, 73);
    doc.text(`Total Cost: ${formatCurrency(analysis.reactive_maintenance.total_cost)}`, 25, 81);
    doc.text(`Total Downtime: ${analysis.reactive_maintenance.total_downtime_hours} hours`, 25, 89);

    // Predictive Maintenance Section
    doc.setFontSize(14);
    doc.text('Predictive Maintenance (With System)', 20, 106);
    doc.setFontSize(11);
    doc.text(`Planned Maintenances: ${analysis.predictive_maintenance.planned_maintenances}`, 25, 116);
    doc.text(`Cost per Maintenance: ${formatCurrency(analysis.predictive_maintenance.cost_per_maintenance)}`, 25, 124);
    doc.text(`Total Cost: ${formatCurrency(analysis.predictive_maintenance.total_cost)}`, 25, 132);
    doc.text(`Total Maintenance Hours: ${analysis.predictive_maintenance.total_maintenance_hours} hours`, 25, 140);

    // Savings Section
    doc.setFontSize(14);
    doc.text('Savings Summary', 20, 157);
    doc.setFontSize(11);
    doc.setTextColor(0, 128, 0);
    doc.text(`Total Cost Saved: ${formatCurrency(analysis.savings.cost_saved)}`, 25, 167);
    doc.text(`Hours Saved: ${analysis.savings.hours_saved} hours`, 25, 175);
    doc.text(`ROI: ${analysis.savings.roi_percentage}%`, 25, 183);
    doc.setTextColor(0, 0, 0);

    // Assumptions
    doc.setFontSize(14);
    doc.text('Cost Assumptions', 20, 200);
    doc.setFontSize(10);
    doc.text(`Unplanned Downtime Cost: ${formatCurrency(analysis.assumptions.unplanned_downtime_cost_per_hour)}/hour`, 25, 210);
    doc.text(`Planned Maintenance Cost: ${formatCurrency(analysis.assumptions.planned_maintenance_cost)}`, 25, 218);
    doc.text(`Avg Unplanned Downtime: ${analysis.assumptions.avg_unplanned_downtime_hours} hours`, 25, 226);
    doc.text(`Avg Planned Maintenance: ${analysis.assumptions.avg_planned_maintenance_hours} hours`, 25, 234);

    doc.save('cost-benefit-analysis.pdf');
    toast.success('Report exported successfully');
  };

  const getComparisonData = () => {
    if (!analysis) return [];
    return [
      {
        name: 'Reactive',
        cost: analysis.reactive_maintenance.total_cost / 100000,
        hours: analysis.reactive_maintenance.total_downtime_hours,
      },
      {
        name: 'Predictive',
        cost: analysis.predictive_maintenance.total_cost / 100000,
        hours: analysis.predictive_maintenance.total_maintenance_hours,
      },
    ];
  };

  const getPieData = () => {
    if (!analysis) return [];
    return [
      { name: 'Savings', value: analysis.savings.cost_saved, fill: '#22c55e' },
      { name: 'Predictive Cost', value: analysis.predictive_maintenance.total_cost, fill: '#3b82f6' },
    ];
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
          <h1 className="text-2xl font-bold text-gray-800">Cost-Benefit Analysis</h1>
          <p className="text-gray-500">Compare reactive vs predictive maintenance costs</p>
        </div>
        <button 
          onClick={exportPDF}
          className="flex items-center space-x-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700"
        >
          <Download className="w-4 h-4" />
          <span>Export PDF</span>
        </button>
      </div>

      {/* Savings Highlight */}
      {analysis && (
        <div className="bg-gradient-to-r from-green-500 to-emerald-600 rounded-2xl p-8 text-white">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-green-100 text-lg mb-2">Estimated Cost Savings</p>
              <p className="text-4xl font-bold mb-2">{formatCurrency(analysis.savings.cost_saved)}</p>
              <p className="text-green-100">
                {analysis.savings.hours_saved} hours of downtime avoided
              </p>
            </div>
            <div className="text-right">
              <p className="text-green-100 text-lg mb-2">Return on Investment</p>
              <p className="text-5xl font-bold">{analysis.savings.roi_percentage}%</p>
            </div>
          </div>
        </div>
      )}

      {/* Comparison Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Reactive Maintenance */}
        <div className="bg-white rounded-xl shadow-sm p-6 border-l-4 border-red-500">
          <div className="flex items-center space-x-3 mb-4">
            <div className="p-2 bg-red-100 rounded-lg">
              <AlertTriangle className="w-6 h-6 text-red-600" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-800">Reactive Maintenance</h2>
              <p className="text-sm text-gray-500">Without Predictive System</p>
            </div>
          </div>

          {analysis && (
            <div className="space-y-4">
              <div className="flex justify-between items-center py-2 border-b border-gray-100">
                <span className="text-gray-600">Estimated Failures</span>
                <span className="font-semibold">{analysis.reactive_maintenance.estimated_failures}</span>
              </div>
              <div className="flex justify-between items-center py-2 border-b border-gray-100">
                <span className="text-gray-600">Cost per Failure</span>
                <span className="font-semibold">{formatCurrency(analysis.reactive_maintenance.cost_per_failure)}</span>
              </div>
              <div className="flex justify-between items-center py-2 border-b border-gray-100">
                <span className="text-gray-600">Total Downtime</span>
                <span className="font-semibold">{analysis.reactive_maintenance.total_downtime_hours} hours</span>
              </div>
              <div className="flex justify-between items-center py-2 bg-red-50 rounded-lg px-3">
                <span className="text-red-700 font-medium">Total Cost</span>
                <span className="text-xl font-bold text-red-700">
                  {formatCurrency(analysis.reactive_maintenance.total_cost)}
                </span>
              </div>
            </div>
          )}
        </div>

        {/* Predictive Maintenance */}
        <div className="bg-white rounded-xl shadow-sm p-6 border-l-4 border-green-500">
          <div className="flex items-center space-x-3 mb-4">
            <div className="p-2 bg-green-100 rounded-lg">
              <CheckCircle className="w-6 h-6 text-green-600" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-800">Predictive Maintenance</h2>
              <p className="text-sm text-gray-500">With AI-Powered System</p>
            </div>
          </div>

          {analysis && (
            <div className="space-y-4">
              <div className="flex justify-between items-center py-2 border-b border-gray-100">
                <span className="text-gray-600">Planned Maintenances</span>
                <span className="font-semibold">{analysis.predictive_maintenance.planned_maintenances}</span>
              </div>
              <div className="flex justify-between items-center py-2 border-b border-gray-100">
                <span className="text-gray-600">Cost per Maintenance</span>
                <span className="font-semibold">{formatCurrency(analysis.predictive_maintenance.cost_per_maintenance)}</span>
              </div>
              <div className="flex justify-between items-center py-2 border-b border-gray-100">
                <span className="text-gray-600">Total Maintenance Hours</span>
                <span className="font-semibold">{analysis.predictive_maintenance.total_maintenance_hours} hours</span>
              </div>
              <div className="flex justify-between items-center py-2 bg-green-50 rounded-lg px-3">
                <span className="text-green-700 font-medium">Total Cost</span>
                <span className="text-xl font-bold text-green-700">
                  {formatCurrency(analysis.predictive_maintenance.total_cost)}
                </span>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Cost Comparison Bar Chart */}
        <div className="bg-white rounded-xl shadow-sm p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-6 flex items-center">
            <Calculator className="w-5 h-5 mr-2" />
            Cost Comparison (₹ Lakhs)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={getComparisonData()}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis tickFormatter={(v) => `₹${v}L`} />
                <Tooltip formatter={(v) => [`₹${v.toFixed(2)} Lakhs`, 'Cost']} />
                <Bar dataKey="cost" radius={[4, 4, 0, 0]}>
                  <Cell fill="#ef4444" />
                  <Cell fill="#22c55e" />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Savings Pie Chart */}
        <div className="bg-white rounded-xl shadow-sm p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-6 flex items-center">
            <TrendingDown className="w-5 h-5 mr-2" />
            Cost Distribution
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={getPieData()}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                />
                <Tooltip formatter={(v) => formatCurrency(v)} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Assumptions Note */}
      {analysis && (
        <div className="bg-gray-50 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">Calculation Assumptions</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <p className="text-sm text-gray-500">Unplanned Downtime Cost</p>
              <p className="font-semibold">{formatCurrency(analysis.assumptions.unplanned_downtime_cost_per_hour)}/hour</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Planned Maintenance Cost</p>
              <p className="font-semibold">{formatCurrency(analysis.assumptions.planned_maintenance_cost)}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Avg Unplanned Downtime</p>
              <p className="font-semibold">{analysis.assumptions.avg_unplanned_downtime_hours} hours</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Avg Planned Maintenance</p>
              <p className="font-semibold">{analysis.assumptions.avg_planned_maintenance_hours} hours</p>
            </div>
          </div>
          <p className="text-sm text-gray-500 mt-4">
            * These calculations are based on industry averages and predicted failures from the system.
            Actual savings may vary based on real-world conditions.
          </p>
        </div>
      )}
    </div>
  );
}
