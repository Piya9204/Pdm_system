/**
 * Data Management Page Component
 * Upload datasets and manage preprocessing
 */

import { useState, useEffect, useRef } from 'react';
import { 
  Upload, FileText, Database, Trash2, Eye, 
  Cog, CheckCircle, AlertCircle, Download
} from 'lucide-react';
import { datasetAPI } from '../services/api';
import toast from 'react-hot-toast';

export default function DataManagement() {
  const [datasets, setDatasets] = useState([]);
  const [selectedDataset, setSelectedDataset] = useState(null);
  const [preview, setPreview] = useState(null);
  const [statistics, setStatistics] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [preprocessing, setPreprocessing] = useState(false);
  const [loading, setLoading] = useState(true);
  const fileInputRef = useRef(null);

  useEffect(() => {
    fetchDatasets();
  }, []);

  const fetchDatasets = async () => {
    try {
      const response = await datasetAPI.getAll();
      setDatasets(response.data.datasets);
    } catch (error) {
      toast.error('Failed to load datasets');
    } finally {
      setLoading(false);
    }
  };

  const handleFileSelect = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const validTypes = ['text/csv', 'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'];
    if (!validTypes.includes(file.type) && !file.name.endsWith('.csv')) {
      toast.error('Please upload a CSV or Excel file');
      return;
    }

    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await datasetAPI.upload(formData);
      toast.success('Dataset uploaded successfully');
      fetchDatasets();
      setSelectedDataset(response.data.dataset);
    } catch (error) {
      toast.error(error.response?.data?.error || 'Upload failed');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handlePreview = async (dataset) => {
    setSelectedDataset(dataset);
    try {
      const [previewRes, statsRes] = await Promise.all([
        datasetAPI.preview(dataset.id, 10),
        datasetAPI.getStatistics(dataset.id),
      ]);
      setPreview(previewRes.data.preview);
      setStatistics(statsRes.data.statistics);
    } catch (error) {
      toast.error('Failed to load preview');
    }
  };

  const handlePreprocess = async () => {
    if (!selectedDataset) return;

    setPreprocessing(true);
    try {
      const response = await datasetAPI.preprocess(selectedDataset.id, {
        include_rolling_features: true,
        test_size: 0.2,
        apply_smote: true,
      });
      toast.success('Dataset preprocessed successfully');
      
      // Update dataset in list
      setDatasets(prev => prev.map(d => 
        d.id === selectedDataset.id 
          ? { ...d, is_preprocessed: true, preprocessing_report: response.data.report }
          : d
      ));
      setSelectedDataset(prev => ({ 
        ...prev, 
        is_preprocessed: true,
        preprocessing_report: response.data.report 
      }));
    } catch (error) {
      toast.error(error.response?.data?.error || 'Preprocessing failed');
    } finally {
      setPreprocessing(false);
    }
  };

  const handleDelete = async (datasetId) => {
    if (!confirm('Are you sure you want to delete this dataset?')) return;

    try {
      await datasetAPI.delete(datasetId);
      toast.success('Dataset deleted');
      fetchDatasets();
      if (selectedDataset?.id === datasetId) {
        setSelectedDataset(null);
        setPreview(null);
        setStatistics(null);
      }
    } catch (error) {
      toast.error(error.response?.data?.error || 'Delete failed');
    }
  };

  const formatBytes = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-800">Data Management</h1>
        <p className="text-gray-500">Upload and preprocess training datasets</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload & Dataset List */}
        <div className="lg:col-span-1 space-y-6">
          {/* Upload Card */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-800 mb-4">Upload Dataset</h2>
            <div
              onClick={() => fileInputRef.current?.click()}
              className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
                uploading ? 'border-primary-300 bg-primary-50' : 'border-gray-300 hover:border-primary-400 hover:bg-gray-50'
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".csv,.xlsx,.xls"
                onChange={handleFileSelect}
                className="hidden"
                disabled={uploading}
              />
              {uploading ? (
                <div>
                  <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-primary-600 mx-auto mb-3"></div>
                  <p className="text-primary-600">Uploading...</p>
                </div>
              ) : (
                <div>
                  <Upload className="w-10 h-10 text-gray-400 mx-auto mb-3" />
                  <p className="text-gray-600 font-medium">Drop file here or click to upload</p>
                  <p className="text-sm text-gray-400 mt-1">CSV or Excel files up to 50MB</p>
                </div>
              )}
            </div>
          </div>

          {/* Dataset List */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-800 mb-4">Datasets</h2>
            {loading ? (
              <div className="text-center py-8">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto"></div>
              </div>
            ) : datasets.length > 0 ? (
              <div className="space-y-3">
                {datasets.map(dataset => (
                  <div
                    key={dataset.id}
                    className={`p-4 rounded-lg border cursor-pointer transition-colors ${
                      selectedDataset?.id === dataset.id
                        ? 'border-primary-500 bg-primary-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                    onClick={() => handlePreview(dataset)}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex items-start space-x-3">
                        <FileText className="w-5 h-5 text-gray-400 mt-0.5" />
                        <div>
                          <p className="font-medium text-gray-800 text-sm truncate max-w-[160px]">
                            {dataset.original_filename}
                          </p>
                          <p className="text-xs text-gray-500">
                            {dataset.rows} rows • {formatBytes(dataset.size_bytes)}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center space-x-2">
                        {dataset.is_preprocessed && (
                          <CheckCircle className="w-4 h-4 text-green-500" title="Preprocessed" />
                        )}
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDelete(dataset.id);
                          }}
                          className="p-1 text-gray-400 hover:text-red-500"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                <Database className="w-12 h-12 mx-auto mb-3 opacity-30" />
                <p>No datasets uploaded</p>
              </div>
            )}
          </div>
        </div>

        {/* Dataset Details */}
        <div className="lg:col-span-2 space-y-6">
          {selectedDataset ? (
            <>
              {/* Dataset Info */}
              <div className="bg-white rounded-xl shadow-sm p-6">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-lg font-semibold text-gray-800">
                    {selectedDataset.original_filename}
                  </h2>
                  <div className="flex items-center space-x-2">
                    {selectedDataset.is_preprocessed ? (
                      <span className="flex items-center text-sm text-green-600">
                        <CheckCircle className="w-4 h-4 mr-1" />
                        Preprocessed
                      </span>
                    ) : (
                      <button
                        onClick={handlePreprocess}
                        disabled={preprocessing}
                        className="flex items-center space-x-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50"
                      >
                        {preprocessing ? (
                          <>
                            <Cog className="w-4 h-4 animate-spin" />
                            <span>Processing...</span>
                          </>
                        ) : (
                          <>
                            <Cog className="w-4 h-4" />
                            <span>Preprocess</span>
                          </>
                        )}
                      </button>
                    )}
                  </div>
                </div>

                {/* Stats Grid */}
                <div className="grid grid-cols-4 gap-4 mb-6">
                  <div className="p-3 bg-gray-50 rounded-lg">
                    <p className="text-xs text-gray-500">Rows</p>
                    <p className="text-lg font-semibold">{selectedDataset.rows?.toLocaleString()}</p>
                  </div>
                  <div className="p-3 bg-gray-50 rounded-lg">
                    <p className="text-xs text-gray-500">Columns</p>
                    <p className="text-lg font-semibold">{selectedDataset.columns}</p>
                  </div>
                  <div className="p-3 bg-gray-50 rounded-lg">
                    <p className="text-xs text-gray-500">Size</p>
                    <p className="text-lg font-semibold">{formatBytes(selectedDataset.size_bytes)}</p>
                  </div>
                  <div className="p-3 bg-gray-50 rounded-lg">
                    <p className="text-xs text-gray-500">Status</p>
                    <p className="text-lg font-semibold">
                      {selectedDataset.is_preprocessed ? 'Ready' : 'Pending'}
                    </p>
                  </div>
                </div>

                {/* Class Distribution */}
                {statistics?.class_distribution && (
                  <div className="mb-6">
                    <h3 className="text-sm font-medium text-gray-700 mb-2">Class Distribution</h3>
                    <div className="flex items-center space-x-4">
                      <div className="flex-1">
                        <div className="flex justify-between text-sm mb-1">
                          <span className="text-gray-600">Healthy (0)</span>
                          <span>{statistics.class_distribution['0'] || 0}</span>
                        </div>
                        <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-green-500"
                            style={{ 
                              width: `${((statistics.class_distribution['0'] || 0) / statistics.total_rows) * 100}%` 
                            }}
                          />
                        </div>
                      </div>
                      <div className="flex-1">
                        <div className="flex justify-between text-sm mb-1">
                          <span className="text-gray-600">Failure (1)</span>
                          <span>{statistics.class_distribution['1'] || 0}</span>
                        </div>
                        <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-red-500"
                            style={{ 
                              width: `${((statistics.class_distribution['1'] || 0) / statistics.total_rows) * 100}%` 
                            }}
                          />
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Data Preview */}
              {preview && (
                <div className="bg-white rounded-xl shadow-sm overflow-hidden">
                  <div className="p-4 border-b flex items-center justify-between">
                    <h3 className="font-semibold text-gray-800 flex items-center">
                      <Eye className="w-4 h-4 mr-2" />
                      Data Preview (First 10 rows)
                    </h3>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead className="bg-gray-50">
                        <tr>
                          {preview.columns.map(col => (
                            <th key={col} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                              {col}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-200">
                        {preview.rows.map((row, idx) => (
                          <tr key={idx} className="hover:bg-gray-50">
                            {preview.columns.map(col => (
                              <td key={col} className="px-4 py-2 text-gray-600">
                                {typeof row[col] === 'number' 
                                  ? row[col].toFixed(4) 
                                  : String(row[col] ?? '-')}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="bg-white rounded-xl shadow-sm p-12 text-center">
              <Database className="w-16 h-16 text-gray-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-800">Select a Dataset</h3>
              <p className="text-gray-500 mt-2">
                Choose a dataset from the list to view details and preprocess
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
