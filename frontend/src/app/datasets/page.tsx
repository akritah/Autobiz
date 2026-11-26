'use client';

import { useState, useEffect } from 'react';
import { ChevronDown, ChevronUp, Plus, Trash2, Eye, Upload } from 'lucide-react';
import { useAuth } from '@/lib/auth-context';

interface DatasetItem {
  title: string;
  content: string;
  source?: string;
  category?: string;
  tags?: string[];
}

interface Dataset {
  id: string;
  business_id: number;
  name: string;
  description: string;
  data_type: string;
  tags: string[];
  item_count: number;
  created_at: string;
  updated_at?: string;
}

interface DatasetAnalysis {
  dataset_id: string;
  dataset_name: string;
  total_items: number;
  data_type: string;
  tags: string[];
  summary: string;
  indexed: boolean;
  memory_status: string;
}

export default function DatasetsPage() {
  const { authToken } = useAuth();
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDataset, setSelectedDataset] = useState<Dataset | null>(null);
  const [analysis, setAnalysis] = useState<DatasetAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isCreating, setIsCreating] = useState(false);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [documentFile, setDocumentFile] = useState<File | null>(null);
  const [uploadName, setUploadName] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [isUploadingDocument, setIsUploadingDocument] = useState(false);
  const [newDataset, setNewDataset] = useState({
    name: '',
    description: '',
    data_type: 'custom',
    items: [{ title: '', content: '', category: '', tags: [] }],
  });

  const businessId = 1; // Placeholder - get from context
  const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || '';

  // Fetch datasets
  const fetchDatasets = async () => {
    if (!authToken) return;
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(
        `${apiBaseUrl}/api/datasets?business_id=${businessId}`,
        {
          headers: { Authorization: `Bearer ${authToken}` },
        }
      );
      if (!response.ok) throw new Error('Failed to fetch datasets');
      const data = await response.json();
      setDatasets(data.datasets || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  };

  // Analyze dataset
  const analyzeDataset = async (datasetId: string) => {
    if (!authToken) return;
    try {
      const response = await fetch(
        `${apiBaseUrl}/api/datasets/${datasetId}/analyze?business_id=${businessId}`,
        {
          headers: { Authorization: `Bearer ${authToken}` },
        }
      );
      if (!response.ok) throw new Error('Failed to analyze dataset');
      const data = await response.json();
      setAnalysis(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    }
  };

  const handleUploadFile = async () => {
    if (!authToken) return;
    if (!uploadFile) {
      setError('Choose a CSV, Excel, JSON, or text file to upload');
      return;
    }

    setIsUploading(true);
    setError(null);
    try {
      const form = new FormData();
      form.append('file', uploadFile);
      form.append('name', uploadName || uploadFile.name.replace(/\.[^.]+$/, ''));
      form.append('data_type', newDataset.data_type || 'custom');
      form.append('description', `Uploaded file ${uploadFile.name}`);

      const response = await fetch(
        `${apiBaseUrl}/api/datasets/upload?business_id=${businessId}`,
        {
          method: 'POST',
          headers: { Authorization: `Bearer ${authToken}` },
          body: form,
        }
      );
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || 'Failed to upload dataset file');
      }
      setUploadFile(null);
      setUploadName('');
      await fetchDatasets();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setIsUploading(false);
    }
  };

  const handleUploadDocument = async () => {
    if (!authToken) return;
    if (!documentFile) {
      setError('Choose a PDF, DOCX, TXT, or Markdown document');
      return;
    }
    setIsUploadingDocument(true);
    setError(null);
    try {
      const form = new FormData();
      form.append('file', documentFile);
      const response = await fetch(
        `${apiBaseUrl}/api/datasets/documents/upload?business_id=${businessId}`,
        { method: 'POST', headers: { Authorization: `Bearer ${authToken}` }, body: form }
      );
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || 'Failed to upload document');
      setDocumentFile(null);
      await fetchDatasets();
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setIsUploadingDocument(false);
    }
  };

  // Create dataset
  const handleCreateDataset = async () => {
    if (!authToken) return;
    if (!newDataset.name || newDataset.items.some(i => !i.title || !i.content)) {
      setError('Please fill in all required fields');
      return;
    }

    setLoading(true);
    try {
      const response = await fetch(
        `${apiBaseUrl}/api/datasets?business_id=${businessId}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${authToken}`,
          },
          body: JSON.stringify({
            name: newDataset.name,
            description: newDataset.description,
            data_type: newDataset.data_type,
            items: newDataset.items.map(item => ({
              title: item.title,
              content: item.content,
              category: item.category || null,
              tags: item.tags.length > 0 ? item.tags : null,
            })),
          }),
        }
      );
      if (!response.ok) throw new Error('Failed to create dataset');
      
      // Reset form
      setNewDataset({
        name: '',
        description: '',
        data_type: 'custom',
        items: [{ title: '', content: '', category: '', tags: [] }],
      });
      setIsCreating(false);
      await fetchDatasets();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  };

  // Delete dataset
  const handleDeleteDataset = async (datasetId: string) => {
    if (!authToken) return;
    if (!confirm('Are you sure you want to delete this dataset?')) return;

    try {
      const response = await fetch(
        `${apiBaseUrl}/api/datasets/${datasetId}?business_id=${businessId}`,
        {
          method: 'DELETE',
          headers: { Authorization: `Bearer ${authToken}` },
        }
      );
      if (!response.ok) throw new Error('Failed to delete dataset');
      await fetchDatasets();
      setSelectedDataset(null);
      setAnalysis(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    }
  };

  useEffect(() => {
    if (authToken) {
      fetchDatasets();
    }
  }, [authToken]);

  if (!authToken) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-slate-100">Please log in</h1>
        </div>
      </div>
    );
  }

  const dataTypes = ['products', 'customers', 'performance', 'market', 'custom'];

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-950 to-slate-900 p-8">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-slate-100 mb-2">Business Datasets</h1>
          <p className="text-slate-400">
            Upload and manage datasets that the AI agents can use for decision-making
          </p>
        </div>

        {/* Error Display */}
        {error && (
          <div className="mb-4 p-4 bg-red-900/20 border border-red-500/50 rounded-lg text-red-200">
            {error}
            <button
              onClick={() => setError(null)}
              className="float-right text-sm underline"
            >
              Dismiss
            </button>
          </div>
        )}

        <div className="grid grid-cols-3 gap-8">
          {/* Datasets List */}
          <div className="col-span-2">
            <div className="mb-4 flex justify-between items-center">
              <h2 className="text-xl font-semibold text-slate-100">
                Datasets ({datasets.length})
              </h2>
              {!isCreating && (
                <button
                  onClick={() => setIsCreating(true)}
                  className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-white text-sm font-medium transition"
                >
                  <Plus size={16} /> New Dataset
                </button>
              )}
            </div>

            <div className="mb-6 p-6 bg-slate-800/50 border border-slate-700 rounded-xl">
              <h3 className="text-lg font-semibold text-slate-100 mb-2">Upload a file</h3>
              <p className="text-sm text-slate-400 mb-4">
                CSV, Excel, JSON, or text files are indexed so chat and agents can answer from them.
              </p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mb-3">
                <input
                  type="text"
                  value={uploadName}
                  onChange={(e) => setUploadName(e.target.value)}
                  placeholder="Dataset name (optional)"
                  className="px-3 py-2 bg-slate-700/50 border border-slate-600 rounded-lg text-slate-100 text-sm focus:outline-none focus:border-blue-500"
                />
                <input
                  type="file"
                  accept=".csv,.tsv,.xlsx,.xls,.json,.txt,.md"
                  onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                  className="text-sm text-slate-300 file:mr-3 file:rounded-lg file:border-0 file:bg-blue-600 file:px-3 file:py-2 file:text-white"
                />
              </div>
              {uploadFile ? (
                <p className="text-xs text-slate-400 mb-3">Selected: {uploadFile.name}</p>
              ) : null}
              <button
                onClick={handleUploadFile}
                disabled={isUploading || !uploadFile}
                className="flex items-center gap-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-700 disabled:bg-cyan-600/40 rounded-lg text-white text-sm font-medium"
              >
                <Upload size={16} />
                {isUploading ? 'Uploading...' : 'Upload and index file'}
              </button>
            </div>

            <div className="mb-6 p-6 bg-slate-800/50 border border-slate-700 rounded-xl">
              <h3 className="text-lg font-semibold text-slate-100 mb-2">Upload a RAG document</h3>
              <p className="text-sm text-slate-400 mb-4">
                Add policies, plans, or reference documents. Agents can retrieve them in chat as soon as indexing finishes.
              </p>
              <div className="flex flex-wrap items-center gap-3">
                <input
                  type="file"
                  accept=".pdf,.docx,.txt,.md"
                  onChange={(e) => setDocumentFile(e.target.files?.[0] || null)}
                  className="text-sm text-slate-300 file:mr-3 file:rounded-lg file:border-0 file:bg-blue-600 file:px-3 file:py-2 file:text-white"
                />
                <button
                  onClick={handleUploadDocument}
                  disabled={isUploadingDocument || !documentFile}
                  className="flex items-center gap-2 px-4 py-2 bg-violet-600 hover:bg-violet-700 disabled:bg-violet-600/40 rounded-lg text-white text-sm font-medium"
                >
                  <Upload size={16} />
                  {isUploadingDocument ? 'Indexing...' : 'Upload document for RAG'}
                </button>
              </div>
              {documentFile ? <p className="mt-3 text-xs text-slate-400">Selected: {documentFile.name}</p> : null}
            </div>

            {/* Create Dataset Form */}
            {isCreating && (
              <div className="mb-6 p-6 bg-slate-800/50 border border-slate-700 rounded-xl">
                <h3 className="text-lg font-semibold text-slate-100 mb-4">
                  Create New Dataset
                </h3>

                <div className="space-y-4">
                  {/* Basic Info */}
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-xs text-slate-400 mb-1">
                        Dataset Name *
                      </label>
                      <input
                        type="text"
                        value={newDataset.name}
                        onChange={e =>
                          setNewDataset({ ...newDataset, name: e.target.value })
                        }
                        placeholder="e.g., Q4 Sales Performance"
                        className="w-full px-3 py-2 bg-slate-700/50 border border-slate-600 rounded-lg text-slate-100 text-sm focus:outline-none focus:border-blue-500"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-slate-400 mb-1">
                        Data Type
                      </label>
                      <select
                        value={newDataset.data_type}
                        onChange={e =>
                          setNewDataset({ ...newDataset, data_type: e.target.value })
                        }
                        className="w-full px-3 py-2 bg-slate-700/50 border border-slate-600 rounded-lg text-slate-100 text-sm focus:outline-none focus:border-blue-500"
                      >
                        {dataTypes.map(type => (
                          <option key={type} value={type}>
                            {type.charAt(0).toUpperCase() + type.slice(1)}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs text-slate-400 mb-1">
                      Description
                    </label>
                    <textarea
                      value={newDataset.description}
                      onChange={e =>
                        setNewDataset({ ...newDataset, description: e.target.value })
                      }
                      placeholder="Optional description of this dataset"
                      className="w-full px-3 py-2 bg-slate-700/50 border border-slate-600 rounded-lg text-slate-100 text-sm focus:outline-none focus:border-blue-500 h-16"
                    />
                  </div>

                  {/* Items */}
                  <div>
                    <label className="block text-sm font-medium text-slate-100 mb-3">
                      Dataset Items *
                    </label>
                    {newDataset.items.map((item, idx) => (
                      <div key={idx} className="mb-4 p-4 bg-slate-700/30 rounded-lg">
                        <div className="grid grid-cols-2 gap-3 mb-3">
                          <input
                            type="text"
                            value={item.title}
                            onChange={e => {
                              const updated = [...newDataset.items];
                              updated[idx].title = e.target.value;
                              setNewDataset({ ...newDataset, items: updated });
                            }}
                            placeholder="Item title *"
                            className="px-3 py-2 bg-slate-700/50 border border-slate-600 rounded text-slate-100 text-sm focus:outline-none focus:border-blue-500"
                          />
                          <input
                            type="text"
                            value={item.category}
                            onChange={e => {
                              const updated = [...newDataset.items];
                              updated[idx].category = e.target.value;
                              setNewDataset({ ...newDataset, items: updated });
                            }}
                            placeholder="Category (optional)"
                            className="px-3 py-2 bg-slate-700/50 border border-slate-600 rounded text-slate-100 text-sm focus:outline-none focus:border-blue-500"
                          />
                        </div>
                        <textarea
                          value={item.content}
                          onChange={e => {
                            const updated = [...newDataset.items];
                            updated[idx].content = e.target.value;
                            setNewDataset({ ...newDataset, items: updated });
                          }}
                          placeholder="Item content *"
                          className="w-full px-3 py-2 bg-slate-700/50 border border-slate-600 rounded text-slate-100 text-sm focus:outline-none focus:border-blue-500 h-20"
                        />
                      </div>
                    ))}
                    <button
                      onClick={() => {
                        setNewDataset({
                          ...newDataset,
                          items: [
                            ...newDataset.items,
                            { title: '', content: '', category: '', tags: [] },
                          ],
                        });
                      }}
                      className="text-sm text-blue-400 hover:text-blue-300 mb-3"
                    >
                      + Add another item
                    </button>
                  </div>

                  {/* Action Buttons */}
                  <div className="flex gap-2 justify-end">
                    <button
                      onClick={() => setIsCreating(false)}
                      className="px-4 py-2 bg-slate-700 hover:bg-slate-600 rounded-lg text-slate-100 text-sm font-medium"
                    >
                      Cancel
                    </button>
                    <button
                      onClick={handleCreateDataset}
                      disabled={loading}
                      className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-600/50 rounded-lg text-white text-sm font-medium"
                    >
                      {loading ? 'Creating...' : 'Create Dataset'}
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* Datasets List View */}
            {loading && datasets.length === 0 ? (
              <div className="text-center py-12 text-slate-400">
                <p>Loading datasets...</p>
              </div>
            ) : datasets.length === 0 ? (
              <div className="text-center py-12 text-slate-400">
                <Upload size={32} className="mx-auto mb-3 opacity-50" />
                <p>No datasets yet. Create one to get started!</p>
              </div>
            ) : (
              <div className="space-y-3">
                {datasets.map(dataset => (
                  <div
                    key={dataset.id}
                    onClick={() => setSelectedDataset(dataset)}
                    className={`p-4 rounded-lg border transition cursor-pointer ${
                      selectedDataset?.id === dataset.id
                        ? 'bg-slate-700/50 border-blue-500'
                        : 'bg-slate-800/30 border-slate-700 hover:border-slate-600'
                    }`}
                  >
                    <div className="flex justify-between items-start">
                      <div className="flex-1">
                        <h3 className="font-semibold text-slate-100 mb-1">
                          {dataset.name}
                        </h3>
                        {dataset.description && (
                          <p className="text-sm text-slate-400 mb-2">
                            {dataset.description}
                          </p>
                        )}
                        <div className="flex gap-2 items-center flex-wrap">
                          <span className="inline-block px-2 py-1 bg-blue-900/50 text-blue-200 text-xs rounded">
                            {dataset.data_type}
                          </span>
                          <span className="text-xs text-slate-500">
                            {dataset.item_count} items
                          </span>
                          {dataset.tags.map(tag => (
                            <span
                              key={tag}
                              className="inline-block px-2 py-1 bg-slate-700 text-slate-300 text-xs rounded"
                            >
                              {tag}
                            </span>
                          ))}
                        </div>
                      </div>
                      <div className="flex gap-2 ml-4">
                        <button
                          onClick={e => {
                            e.stopPropagation();
                            analyzeDataset(dataset.id);
                            setSelectedDataset(dataset);
                          }}
                          className="p-2 hover:bg-slate-600 rounded text-slate-300 hover:text-slate-100"
                          title="Analyze"
                        >
                          <Eye size={16} />
                        </button>
                        <button
                          onClick={e => {
                            e.stopPropagation();
                            handleDeleteDataset(dataset.id);
                          }}
                          className="p-2 hover:bg-red-900/30 rounded text-red-400 hover:text-red-300"
                          title="Delete"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Details Panel */}
          <div>
            {selectedDataset ? (
              <div className="p-6 bg-slate-800/50 border border-slate-700 rounded-xl sticky top-8">
                <h3 className="text-lg font-semibold text-slate-100 mb-4">
                  Dataset Details
                </h3>

                <div className="space-y-4 text-sm">
                  <div>
                    <p className="text-slate-400 mb-1">Name</p>
                    <p className="text-slate-100 font-medium">{selectedDataset.name}</p>
                  </div>

                  <div>
                    <p className="text-slate-400 mb-1">Type</p>
                    <p className="text-slate-100 font-medium">
                      {selectedDataset.data_type}
                    </p>
                  </div>

                  <div>
                    <p className="text-slate-400 mb-1">Items</p>
                    <p className="text-slate-100 font-medium">
                      {selectedDataset.item_count}
                    </p>
                  </div>

                  <div>
                    <p className="text-slate-400 mb-1">Created</p>
                    <p className="text-slate-100 font-medium text-xs">
                      {new Date(selectedDataset.created_at).toLocaleDateString()}
                    </p>
                  </div>

                  {/* Analysis Results */}
                  {analysis && (
                    <div className="mt-4 pt-4 border-t border-slate-700">
                      <h4 className="font-medium text-slate-100 mb-3 flex items-center gap-2">
                        <ChevronUp size={16} /> Analysis
                      </h4>
                      <div className="space-y-2 text-xs">
                        <div>
                          <p className="text-slate-400">Status</p>
                          <p className="text-slate-100">
                            {analysis.memory_status === 'active' ? (
                              <span className="text-green-400">✓ Active in Memory</span>
                            ) : (
                              <span className="text-yellow-400">⚠ Pending</span>
                            )}
                          </p>
                        </div>
                        <div>
                          <p className="text-slate-400">Summary</p>
                          <p className="text-slate-100">{analysis.summary}</p>
                        </div>
                      </div>
                    </div>
                  )}

                  <button
                    onClick={() => handleDeleteDataset(selectedDataset.id)}
                    className="w-full mt-4 px-4 py-2 bg-red-900/20 hover:bg-red-900/40 border border-red-500/50 text-red-400 rounded-lg text-sm font-medium transition"
                  >
                    Delete Dataset
                  </button>
                </div>
              </div>
            ) : (
              <div className="p-6 bg-slate-800/50 border border-slate-700 rounded-xl text-center sticky top-8">
                <p className="text-slate-400 text-sm">
                  Select a dataset to view details
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Info Section */}
        <div className="mt-12 p-6 bg-blue-900/20 border border-blue-500/30 rounded-xl">
          <h3 className="font-semibold text-blue-100 mb-2">How Business Datasets Work</h3>
          <ul className="text-sm text-blue-200 space-y-1">
            <li>✓ Datasets are indexed automatically in the RAG memory system</li>
            <li>✓ Agents retrieve relevant data when making decisions</li>
            <li>✓ Data types help categorize and prioritize retrieval</li>
            <li>✓ Business-specific tags ensure agents use relevant context</li>
            <li>✓ Datasets persist until explicitly deleted</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
