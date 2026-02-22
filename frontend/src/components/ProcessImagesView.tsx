import { useState, useEffect } from 'react'
import { api } from '../services/api'

const CATEGORIES = ['dresses', 'jeans', 'tops', 'hats', 'shoes', 'accessories']

interface ImageType {
  id: number
  name: string
  display_name: string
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

interface ProcessingResult {
  success: boolean
  filename: string
  job_id?: string
  output_url?: string
  processing_time_ms?: number
  error?: string
  output_analysis?: AnalysisResult | null
  model_used?: string
}

export default function ProcessImagesView() {
  const [configs, setConfigs] = useState<Config[]>([])
  const [imageTypes, setImageTypes] = useState<ImageType[]>([])
  const [selectedConfig, setSelectedConfig] = useState<string>('')
  const [selectedFiles, setSelectedFiles] = useState<File[]>([])
  const [processing, setProcessing] = useState(false)
  const [results, setResults] = useState<ProcessingResult[]>([])
  const [configUsed, setConfigUsed] = useState<any>(null)
  const [error, setError] = useState<string>('')

  // Filter state
  const [filterCategory, setFilterCategory] = useState<string>('')
  const [filterImageType, setFilterImageType] = useState<string>('')

  useEffect(() => {
    loadData()
  }, [])

  async function loadData() {
    try {
      const [configsRes, imageTypesRes] = await Promise.all([
        api.getConfigs(),
        api.getImageTypes()
      ])
      setConfigs(configsRes.configs || [])
      setImageTypes(imageTypesRes.image_types || [])
    } catch (err) {
      console.error('Failed to load data:', err)
      setError('Failed to load configurations')
    }
  }

  // Filter configs by category and image type
  const filteredConfigs = configs.filter((c) => {
    if (filterCategory && c.category !== filterCategory) return false
    if (filterImageType && c.image_type !== filterImageType) return false
    return true
  })

  function handleFileSelect(event: React.ChangeEvent<HTMLInputElement>) {
    const files = event.target.files
    if (files) {
      setSelectedFiles(Array.from(files))
      setResults([])
      setConfigUsed(null)
      setError('')
    }
  }

  async function handleProcess() {
    if (!selectedConfig) {
      setError('Please select a configuration')
      return
    }
    if (selectedFiles.length === 0) {
      setError('Please select at least one image')
      return
    }

    setProcessing(true)
    setError('')
    setResults([])
    setConfigUsed(null)

    try {
      if (selectedFiles.length === 1) {
        const result = await api.processSingleImage(selectedFiles[0], selectedConfig)
        setConfigUsed(result.config_used)
        setResults([{
          success: result.success,
          filename: selectedFiles[0].name,
          job_id: result.job_id,
          output_url: result.output_url,
          processing_time_ms: result.processing_time_ms,
          output_analysis: result.output_analysis,
          model_used: result.model_used,
        }])
      } else {
        const result = await api.processBatchImages(selectedFiles, selectedConfig)
        setConfigUsed(result.config_used)
        setResults(result.results || [])
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Processing failed')
    } finally {
      setProcessing(false)
    }
  }

  function clearFiles() {
    setSelectedFiles([])
    setResults([])
    setConfigUsed(null)
    setError('')
  }

  function renderAnalysisRow(label: string, configVal: any, outputVal: any) {
    const match = String(configVal) === String(outputVal)
    return (
      <tr key={label} className="border-b border-gray-100">
        <td className="py-1.5 pr-3 text-xs font-medium text-gray-600">{label}</td>
        <td className="py-1.5 pr-3 text-xs text-gray-800">{configVal ?? 'N/A'}</td>
        <td className={`py-1.5 text-xs ${match ? 'text-green-700' : 'text-orange-600 font-medium'}`}>
          {outputVal ?? 'N/A'}
        </td>
      </tr>
    )
  }

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-2xl font-bold text-gray-900 mb-6">Upload Image</h2>

      {/* Filters */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Choose Category</label>
          <select
            value={filterCategory}
            onChange={(e) => { setFilterCategory(e.target.value); setSelectedConfig('') }}
            className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
          >
            <option value="">All categories</option>
            {CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>{cat.charAt(0).toUpperCase() + cat.slice(1)}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Choose Image Type</label>
          <select
            value={filterImageType}
            onChange={(e) => { setFilterImageType(e.target.value); setSelectedConfig('') }}
            className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
          >
            <option value="">All types</option>
            {imageTypes.map((type) => (
              <option key={type.name} value={type.name}>{type.display_name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Select Configuration</label>
          <select
            value={selectedConfig}
            onChange={(e) => setSelectedConfig(e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
          >
            <option value="">Choose a configuration...</option>
            {filteredConfigs.map((config) => (
              <option key={config.config_id} value={config.config_id}>
                {config.marketplace_name} - {config.category} - {config.image_type_display}
              </option>
            ))}
          </select>
        </div>
      </div>

      {filteredConfigs.length === 0 && (filterCategory || filterImageType) && (
        <p className="mb-4 text-sm text-gray-500">No configurations match the selected filters.</p>
      )}

      {/* File Upload */}
      <div className="mb-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">Upload Images</label>
        <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center">
          <input
            type="file"
            multiple
            accept="image/*"
            onChange={handleFileSelect}
            className="hidden"
            id="file-upload"
          />
          <label
            htmlFor="file-upload"
            className="cursor-pointer inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700"
          >
            Choose Images
          </label>
          <p className="mt-2 text-xs text-gray-500">Select one or more images to process</p>
        </div>

        {selectedFiles.length > 0 && (
          <div className="mt-4">
            <div className="flex justify-between items-center mb-2">
              <p className="text-sm font-medium text-gray-700">{selectedFiles.length} file(s) selected</p>
              <button onClick={clearFiles} className="text-sm text-red-600 hover:text-red-800">Clear</button>
            </div>
            <ul className="space-y-1 max-h-32 overflow-y-auto border border-gray-200 rounded-md p-2">
              {selectedFiles.map((file, idx) => (
                <li key={idx} className="text-sm text-gray-600">
                  {file.name} ({(file.size / 1024 / 1024).toFixed(2)} MB)
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-md">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* Process Button */}
      <div className="mb-6">
        <button
          onClick={handleProcess}
          disabled={processing || !selectedConfig || selectedFiles.length === 0}
          className={`w-full py-3 px-4 rounded-md font-medium text-white ${
            processing || !selectedConfig || selectedFiles.length === 0
              ? 'bg-gray-400 cursor-not-allowed'
              : 'bg-blue-600 hover:bg-blue-700'
          }`}
        >
          {processing ? 'Processing...' : `Process ${selectedFiles.length} Image(s)`}
        </button>
      </div>

      {/* Fun processing loader */}
      {processing && (
        <div className="mb-6 flex flex-col items-center justify-center py-12">
          <div className="relative">
            <div className="w-20 h-20 border-4 border-blue-200 rounded-full animate-spin border-t-blue-600"></div>
            <div className="absolute inset-0 flex items-center justify-center text-2xl animate-bounce">
              {['🎨', '✨', '📸', '🖼️'][Math.floor(Date.now() / 1000) % 4]}
            </div>
          </div>
          <p className="mt-4 text-sm font-medium text-gray-700 animate-pulse">
            {[
              'Teaching pixels to behave...',
              'Convincing the AI to be creative...',
              'Applying marketplace magic...',
              'Almost there, just polishing...',
            ][Math.floor(Date.now() / 3000) % 4]}
          </p>
          <p className="mt-1 text-xs text-gray-400">This usually takes 30-60 seconds</p>
        </div>
      )}

      {/* Results with side-by-side comparison */}
      {results.length > 0 && (
        <div className="border-t border-gray-200 pt-6 space-y-6">
          <h3 className="text-lg font-medium text-gray-900">Processing Results</h3>

          {results.map((result, idx) => (
            <div
              key={idx}
              className={`p-4 rounded-md border ${
                result.success ? 'bg-green-50 border-green-200' : 'bg-red-50 border-red-200'
              }`}
            >
              <div className="flex justify-between items-center mb-3">
                <p className="font-medium text-sm">{result.filename}</p>
                {result.success && (
                  <div className="flex items-center gap-3">
                    {result.model_used && (
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-100 text-blue-800">
                        {result.model_used}
                      </span>
                    )}
                    <p className="text-xs text-gray-500">
                      {result.processing_time_ms}ms | Job: {result.job_id}
                    </p>
                  </div>
                )}
              </div>

              {result.success && result.output_url ? (
                <div className="grid grid-cols-2 gap-6">
                  {/* Left: Processed image */}
                  <div>
                    <h4 className="text-sm font-medium text-gray-700 mb-2">Processed Image</h4>
                    <a href={result.output_url} target="_blank" rel="noopener noreferrer">
                      <img
                        src={result.output_url}
                        alt="Processed"
                        className="w-full rounded-md border border-gray-200 object-contain max-h-96 cursor-pointer hover:opacity-90 transition-opacity"
                      />
                    </a>
                    <a
                      href={result.output_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-block mt-2 text-sm text-blue-600 hover:text-blue-800 underline"
                    >
                      Open full image in new tab
                    </a>
                  </div>

                  {/* Right: Comparison table */}
                  <div>
                    <h4 className="text-sm font-medium text-gray-700 mb-2">Config vs Output Analysis</h4>
                    {result.output_analysis && configUsed ? (
                      <table className="w-full">
                        <thead>
                          <tr className="border-b border-gray-200">
                            <th className="text-left text-xs font-medium text-gray-500 pb-2">Attribute</th>
                            <th className="text-left text-xs font-medium text-gray-500 pb-2">Config (Target)</th>
                            <th className="text-left text-xs font-medium text-gray-500 pb-2">Output (Actual)</th>
                          </tr>
                        </thead>
                        <tbody>
                          {renderAnalysisRow('Aspect Ratio', configUsed.aspect_ratio, result.output_analysis.aspect_ratio)}
                          {renderAnalysisRow('Width', configUsed.image_width, result.output_analysis.image_width)}
                          {renderAnalysisRow('Height', configUsed.image_height, result.output_analysis.image_height)}
                          {renderAnalysisRow('Format', configUsed.file_format, result.output_analysis.file_format)}
                          {renderAnalysisRow('Quality', configUsed.jpg_quality, result.output_analysis.jpg_quality)}
                          {renderAnalysisRow(
                            'Background',
                            `${configUsed.background_color_r},${configUsed.background_color_g},${configUsed.background_color_b}`,
                            `${result.output_analysis.background_color_r},${result.output_analysis.background_color_g},${result.output_analysis.background_color_b}`
                          )}
                          {renderAnalysisRow('Cropping', configUsed.cropping_place, result.output_analysis.cropping_place)}
                          {configUsed.image_type === 'model_front' && renderAnalysisRow('Bottom Pixels', configUsed.bottom_pixels, result.output_analysis.bottom_pixels)}
                        </tbody>
                      </table>
                    ) : (
                      <p className="text-xs text-gray-500">Output analysis not available</p>
                    )}
                  </div>
                </div>
              ) : (
                <p className="text-xs text-red-600">Error: {result.error}</p>
              )}
            </div>
          ))}

          {/* Summary */}
          <div className="p-4 bg-blue-50 rounded-md">
            <p className="text-sm text-blue-800">
              <strong>Summary:</strong> {results.filter(r => r.success).length} succeeded, {results.filter(r => !r.success).length} failed
            </p>
          </div>
        </div>
      )}
    </div>
  )
}
