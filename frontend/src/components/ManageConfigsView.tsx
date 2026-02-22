import { useState, useEffect } from 'react'
import { api } from '../services/api'

const CATEGORIES = ['dresses', 'jeans', 'tops', 'hats', 'shoes', 'accessories']

interface ImageType {
  id: number
  name: string
  display_name: string
  description: string
}

interface Config {
  config_id: string
  marketplace_name: string
  category: string
  image_type: string
  image_type_display: string
  image_type_id: number
  reference_image_url: string
  created_at: string
  config: any
}

interface AnalysisResult {
  aspect_ratio: string
  cropping_place: string | null
  product_categories: string[]
  image_width: number
  image_height: number
  resolution_dpi: number | null
  jpg_quality: number | null
  background_color_r: number
  background_color_g: number
  background_color_b: number
  file_format: string
  bottom_pixels: number | null
}

export default function ManageConfigsView() {
  const [view, setView] = useState<'list' | 'create' | 'edit'>('list')
  const [configs, setConfigs] = useState<Config[]>([])
  const [imageTypes, setImageTypes] = useState<ImageType[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // Create form state
  const [marketplaceName, setMarketplaceName] = useState('')
  const [category, setCategory] = useState('')
  const [selectedImageType, setSelectedImageType] = useState<number>(0)
  const [referenceFile, setReferenceFile] = useState<File | null>(null)
  const [analyzing, setAnalyzing] = useState(false)
  const [referenceImagePath, setReferenceImagePath] = useState('')
  const [imageTypeName, setImageTypeName] = useState('')

  // Edit mode state
  const [editingConfigId, setEditingConfigId] = useState<string>('')

  // Editable analysis result
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null)

  useEffect(() => {
    loadData()
  }, [])

  async function loadData() {
    setLoading(true)
    try {
      const [configsRes, imageTypesRes] = await Promise.all([
        api.getConfigs(),
        api.getImageTypes()
      ])
      setConfigs(configsRes.configs || [])
      setImageTypes(imageTypesRes.image_types || [])
    } catch (err) {
      console.error('Failed to load data:', err)
      setError('Failed to load data')
    } finally {
      setLoading(false)
    }
  }

  function handleReferenceFileSelect(event: React.ChangeEvent<HTMLInputElement>) {
    const files = event.target.files
    if (files && files.length > 0) {
      setReferenceFile(files[0])
      setError('')
    }
  }

  async function handleAnalyze() {
    if (!marketplaceName) {
      setError('Please enter a marketplace name')
      return
    }
    if (!category) {
      setError('Please select a category')
      return
    }
    if (!selectedImageType) {
      setError('Please select an image type')
      return
    }
    if (!referenceFile) {
      setError('Please upload a reference image')
      return
    }

    setAnalyzing(true)
    setError('')

    try {
      // Step 1: Upload reference image
      const uploadRes = await api.uploadReferenceImage(
        marketplaceName,
        category,
        selectedImageType,
        referenceFile
      )

      setReferenceImagePath(uploadRes.reference_image_path)
      setImageTypeName(uploadRes.image_type)

      // Step 2: Analyze with Gemini
      const analyzeRes = await api.analyzeReference(
        uploadRes.reference_image_path,
        uploadRes.image_type
      )

      if (analyzeRes.success && analyzeRes.analysis) {
        setAnalysis(analyzeRes.analysis)
      } else {
        setError(analyzeRes.message || 'Analysis failed')
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Analysis failed')
    } finally {
      setAnalyzing(false)
    }
  }

  async function handleSaveConfig() {
    if (!analysis) return

    try {
      const configToSave = {
        marketplace_name: marketplaceName,
        category,
        image_type: imageTypeName,
        reference_image_path: referenceImagePath,
        aspect_ratio: analysis.aspect_ratio,
        cropping_place: analysis.cropping_place,
        image_width: analysis.image_width,
        image_height: analysis.image_height,
        resolution_dpi: analysis.resolution_dpi,
        jpg_quality: analysis.jpg_quality,
        background_color_r: analysis.background_color_r,
        background_color_g: analysis.background_color_g,
        background_color_b: analysis.background_color_b,
        file_format: analysis.file_format,
        bottom_pixels: imageTypeName === 'model_front' ? analysis.bottom_pixels : null,
      }

      await api.createConfiguration(configToSave)
      alert('Configuration saved successfully!')
      await loadData()
      setView('list')
      resetForm()
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to save configuration')
    }
  }

  async function handleDeleteConfig(configId: string) {
    if (!confirm(`Delete configuration "${configId}"?`)) return

    try {
      await api.deleteConfig(configId)
      await loadData()
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to delete configuration')
    }
  }

  function handleEditConfig(config: Config) {
    setEditingConfigId(config.config_id)
    setMarketplaceName(config.marketplace_name)
    setCategory(config.category)
    setImageTypeName(config.image_type)
    setSelectedImageType(config.image_type_id)
    setReferenceImagePath('')
    setAnalysis({
      aspect_ratio: config.config.aspect_ratio,
      cropping_place: config.config.cropping_place || null,
      product_categories: config.config.product_categories || [],
      image_width: config.config.image_width,
      image_height: config.config.image_height,
      resolution_dpi: config.config.resolution_dpi || null,
      jpg_quality: config.config.jpg_quality || null,
      background_color_r: config.config.background_color_r,
      background_color_g: config.config.background_color_g,
      background_color_b: config.config.background_color_b,
      file_format: config.config.file_format,
      bottom_pixels: config.config.bottom_pixels || null,
    })
    setError('')
    setView('edit')
  }

  async function handleUpdateConfig() {
    if (!analysis || !editingConfigId) return

    try {
      const fields = {
        aspect_ratio: analysis.aspect_ratio,
        cropping_place: analysis.cropping_place,
        image_width: analysis.image_width,
        image_height: analysis.image_height,
        resolution_dpi: analysis.resolution_dpi,
        jpg_quality: analysis.jpg_quality,
        background_color_r: analysis.background_color_r,
        background_color_g: analysis.background_color_g,
        background_color_b: analysis.background_color_b,
        file_format: analysis.file_format,
        bottom_pixels: imageTypeName === 'model_front' ? analysis.bottom_pixels : null,
      }

      await api.updateConfig(editingConfigId, fields)
      alert('Configuration updated successfully!')
      await loadData()
      setView('list')
      resetForm()
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to update configuration')
    }
  }

  function updateAnalysis(field: keyof AnalysisResult, value: any) {
    if (!analysis) return
    setAnalysis({ ...analysis, [field]: value })
  }

  function resetForm() {
    setMarketplaceName('')
    setCategory('')
    setSelectedImageType(0)
    setReferenceFile(null)
    setReferenceImagePath('')
    setImageTypeName('')
    setEditingConfigId('')
    setAnalysis(null)
    setError('')
  }

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex justify-center items-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-lg shadow p-6">
      {/* Header */}
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold text-gray-900">
          {view === 'list' ? 'Manage Configurations' : view === 'edit' ? 'Edit Configuration' : 'Create New Configuration'}
        </h2>
        {view === 'list' ? (
          <button
            onClick={() => setView('create')}
            className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
          >
            + New Configuration
          </button>
        ) : (
          <button
            onClick={() => { setView('list'); resetForm() }}
            className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
          >
            &larr; Back to List
          </button>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-md">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* ───── LIST VIEW ───── */}
      {view === 'list' && (
        <div>
          {configs.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-sm text-gray-600">No configurations yet</p>
              <p className="mt-2 text-xs text-gray-500">Create your first marketplace configuration to get started</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {configs.map((config) => (
                <div key={config.config_id} className="border border-gray-200 rounded-lg overflow-hidden hover:shadow-md transition-shadow">
                  {/* Reference image thumbnail */}
                  {config.reference_image_url && (
                    <div className="h-40 bg-gray-50 flex items-center justify-center overflow-hidden">
                      <img
                        src={config.reference_image_url}
                        alt="Reference"
                        className="h-full w-full object-contain"
                      />
                    </div>
                  )}
                  <div className="p-4">
                    <div className="flex justify-center gap-2 mb-3">
                      <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-purple-100 text-purple-800">
                        {config.category.charAt(0).toUpperCase() + config.category.slice(1)}
                      </span>
                      <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-green-100 text-green-800">
                        {config.image_type_display}
                      </span>
                    </div>
                    <div className="flex justify-center gap-3">
                      <button
                        onClick={() => handleEditConfig(config)}
                        className="text-blue-500 hover:text-blue-700 text-sm font-medium"
                        title="Edit configuration"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => handleDeleteConfig(config.config_id)}
                        className="text-red-500 hover:text-red-700 text-sm font-medium"
                        title="Delete configuration"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ───── CREATE VIEW — Step 1: Input form ───── */}
      {view === 'create' && !analysis && (
        <div className="space-y-6">
          {/* Marketplace Name */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Marketplace Name</label>
            <input
              type="text"
              value={marketplaceName}
              onChange={(e) => setMarketplaceName(e.target.value)}
              placeholder="e.g., Breuninger.com"
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          {/* Category */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Product Category</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">Select category...</option>
              {CATEGORIES.map((cat) => (
                <option key={cat} value={cat}>{cat.charAt(0).toUpperCase() + cat.slice(1)}</option>
              ))}
            </select>
          </div>

          {/* Image Type */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Image Type</label>
            <select
              value={selectedImageType}
              onChange={(e) => setSelectedImageType(Number(e.target.value))}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value={0}>Select image type...</option>
              {imageTypes.map((type) => (
                <option key={type.id} value={type.id}>{type.display_name}</option>
              ))}
            </select>
          </div>

          {/* Reference Image Upload */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Reference Image (1 image)</label>
            <div className="border-2 border-dashed border-gray-300 rounded-lg p-6">
              <input
                type="file"
                accept="image/*"
                onChange={handleReferenceFileSelect}
                className="hidden"
                id="reference-upload"
              />
              <label
                htmlFor="reference-upload"
                className="cursor-pointer inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700"
              >
                Choose Reference Image
              </label>
              {referenceFile && (
                <p className="mt-2 text-sm text-gray-600">{referenceFile.name}</p>
              )}
              <p className="mt-1 text-xs text-gray-500">Upload 1 example image from the marketplace</p>
            </div>
          </div>

          {/* Analyze Button */}
          <button
            onClick={handleAnalyze}
            disabled={analyzing}
            className={`w-full py-3 px-4 rounded-md font-medium text-white ${
              analyzing ? 'bg-gray-400 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'
            }`}
          >
            {analyzing ? 'Analyzing with Gemini...' : 'Analyze Reference Image'}
          </button>
        </div>
      )}

      {/* ───── EDIT VIEW ───── */}
      {view === 'edit' && analysis && (
        <div className="space-y-6">
          <div className="bg-blue-50 border border-blue-200 rounded-md p-4">
            <p className="text-sm text-blue-800">
              Editing: <strong>{marketplaceName}</strong> &mdash; {category} &mdash; {imageTypes.find(t => t.name === imageTypeName)?.display_name || imageTypeName}
            </p>
            <p className="text-xs text-blue-600 mt-1">Config ID: {editingConfigId}</p>
          </div>

          {/* Editable fields */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Aspect Ratio</label>
              <input type="text" value={analysis.aspect_ratio} onChange={(e) => updateAnalysis('aspect_ratio', e.target.value)} className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Cropping Place</label>
              <input type="text" value={analysis.cropping_place || ''} onChange={(e) => updateAnalysis('cropping_place', e.target.value || null)} placeholder="e.g., between eyes and nose" className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Width (px)</label>
              <input type="number" value={analysis.image_width} onChange={(e) => updateAnalysis('image_width', parseInt(e.target.value) || 0)} className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Height (px)</label>
              <input type="number" value={analysis.image_height} onChange={(e) => updateAnalysis('image_height', parseInt(e.target.value) || 0)} className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Resolution (DPI)</label>
              <input type="number" value={analysis.resolution_dpi || ''} onChange={(e) => updateAnalysis('resolution_dpi', e.target.value ? parseInt(e.target.value) : null)} placeholder="e.g., 72" className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">JPEG Quality</label>
              <input type="number" min={1} max={100} value={analysis.jpg_quality || ''} onChange={(e) => updateAnalysis('jpg_quality', e.target.value ? parseInt(e.target.value) : null)} placeholder="1-100" className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">File Format</label>
              <select value={analysis.file_format} onChange={(e) => updateAnalysis('file_format', e.target.value)} className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm">
                <option value="JPEG">JPEG</option>
                <option value="PNG">PNG</option>
                <option value="WEBP">WEBP</option>
              </select>
            </div>
            {imageTypeName === 'model_front' && (
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Bottom Pixels (model to bottom)</label>
                <input type="number" value={analysis.bottom_pixels || ''} onChange={(e) => updateAnalysis('bottom_pixels', e.target.value ? parseInt(e.target.value) : null)} placeholder="pixels from feet to bottom edge" className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
              </div>
            )}
          </div>

          {/* Background Color */}
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Background Color (RGB)</label>
            <div className="flex items-center gap-3">
              <div className="flex gap-2">
                <div>
                  <label className="block text-xs text-gray-400">R</label>
                  <input type="number" min={0} max={255} value={analysis.background_color_r} onChange={(e) => updateAnalysis('background_color_r', parseInt(e.target.value) || 0)} className="w-20 px-2 py-2 border border-gray-300 rounded-md text-sm" />
                </div>
                <div>
                  <label className="block text-xs text-gray-400">G</label>
                  <input type="number" min={0} max={255} value={analysis.background_color_g} onChange={(e) => updateAnalysis('background_color_g', parseInt(e.target.value) || 0)} className="w-20 px-2 py-2 border border-gray-300 rounded-md text-sm" />
                </div>
                <div>
                  <label className="block text-xs text-gray-400">B</label>
                  <input type="number" min={0} max={255} value={analysis.background_color_b} onChange={(e) => updateAnalysis('background_color_b', parseInt(e.target.value) || 0)} className="w-20 px-2 py-2 border border-gray-300 rounded-md text-sm" />
                </div>
              </div>
              <div className="w-10 h-10 rounded-md border border-gray-300" style={{ backgroundColor: `rgb(${analysis.background_color_r},${analysis.background_color_g},${analysis.background_color_b})` }} />
            </div>
          </div>

          {/* Update / Cancel */}
          <div className="flex gap-3">
            <button
              onClick={handleUpdateConfig}
              className="flex-1 py-3 px-4 bg-green-600 text-white rounded-md hover:bg-green-700 font-medium"
            >
              Update Configuration
            </button>
            <button
              onClick={() => { setView('list'); resetForm() }}
              className="flex-1 py-3 px-4 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 font-medium"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* ───── CREATE VIEW — Step 2: Editable analysis results ───── */}
      {view === 'create' && analysis && (
        <div className="space-y-6">
          <div className="bg-green-50 border border-green-200 rounded-md p-4">
            <h3 className="font-medium text-green-900">Analysis Complete!</h3>
            <p className="text-sm text-green-700 mt-1">
              Review and edit the detected settings below, then save.
            </p>
          </div>

          {/* Gemini suggested categories */}
          {analysis.product_categories.length > 0 && (
            <div className="bg-blue-50 border border-blue-200 rounded-md p-4">
              <p className="text-sm text-blue-800">
                <strong>Gemini detected categories:</strong> {analysis.product_categories.join(', ')}
              </p>
              <p className="text-xs text-blue-600 mt-1">Your selected category: <strong>{category}</strong></p>
            </div>
          )}

          {/* Editable fields */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Aspect Ratio</label>
              <input
                type="text"
                value={analysis.aspect_ratio}
                onChange={(e) => updateAnalysis('aspect_ratio', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Cropping Place</label>
              <input
                type="text"
                value={analysis.cropping_place || ''}
                onChange={(e) => updateAnalysis('cropping_place', e.target.value || null)}
                placeholder="e.g., between eyes and nose"
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Width (px)</label>
              <input
                type="number"
                value={analysis.image_width}
                onChange={(e) => updateAnalysis('image_width', parseInt(e.target.value) || 0)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Height (px)</label>
              <input
                type="number"
                value={analysis.image_height}
                onChange={(e) => updateAnalysis('image_height', parseInt(e.target.value) || 0)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Resolution (DPI)</label>
              <input
                type="number"
                value={analysis.resolution_dpi || ''}
                onChange={(e) => updateAnalysis('resolution_dpi', e.target.value ? parseInt(e.target.value) : null)}
                placeholder="e.g., 72"
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">JPEG Quality</label>
              <input
                type="number"
                min={1}
                max={100}
                value={analysis.jpg_quality || ''}
                onChange={(e) => updateAnalysis('jpg_quality', e.target.value ? parseInt(e.target.value) : null)}
                placeholder="1-100"
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">File Format</label>
              <select
                value={analysis.file_format}
                onChange={(e) => updateAnalysis('file_format', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              >
                <option value="JPEG">JPEG</option>
                <option value="PNG">PNG</option>
                <option value="WEBP">WEBP</option>
              </select>
            </div>
            {imageTypeName === 'model_front' && (
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Bottom Pixels (model to bottom)</label>
                <input
                  type="number"
                  value={analysis.bottom_pixels || ''}
                  onChange={(e) => updateAnalysis('bottom_pixels', e.target.value ? parseInt(e.target.value) : null)}
                  placeholder="pixels from feet to bottom edge"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
                />
              </div>
            )}
          </div>

          {/* Background Color */}
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Background Color (RGB)</label>
            <div className="flex items-center gap-3">
              <div className="flex gap-2">
                <div>
                  <label className="block text-xs text-gray-400">R</label>
                  <input
                    type="number"
                    min={0}
                    max={255}
                    value={analysis.background_color_r}
                    onChange={(e) => updateAnalysis('background_color_r', parseInt(e.target.value) || 0)}
                    className="w-20 px-2 py-2 border border-gray-300 rounded-md text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-400">G</label>
                  <input
                    type="number"
                    min={0}
                    max={255}
                    value={analysis.background_color_g}
                    onChange={(e) => updateAnalysis('background_color_g', parseInt(e.target.value) || 0)}
                    className="w-20 px-2 py-2 border border-gray-300 rounded-md text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-400">B</label>
                  <input
                    type="number"
                    min={0}
                    max={255}
                    value={analysis.background_color_b}
                    onChange={(e) => updateAnalysis('background_color_b', parseInt(e.target.value) || 0)}
                    className="w-20 px-2 py-2 border border-gray-300 rounded-md text-sm"
                  />
                </div>
              </div>
              <div
                className="w-10 h-10 rounded-md border border-gray-300"
                style={{
                  backgroundColor: `rgb(${analysis.background_color_r},${analysis.background_color_g},${analysis.background_color_b})`
                }}
              />
            </div>
          </div>

          {/* Save / Discard */}
          <div className="flex gap-3">
            <button
              onClick={handleSaveConfig}
              className="flex-1 py-3 px-4 bg-green-600 text-white rounded-md hover:bg-green-700 font-medium"
            >
              Save Configuration
            </button>
            <button
              onClick={() => setAnalysis(null)}
              className="flex-1 py-3 px-4 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 font-medium"
            >
              Discard & Retry
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
