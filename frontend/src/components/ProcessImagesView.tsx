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
  const [_configUsed, setConfigUsed] = useState<any>(null)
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

  return (
    <div className="bg-[#1e293b] rounded-lg shadow p-6">
      <h2 className="text-2xl font-bold text-white mb-6">Upload Image</h2>

      {/* Filters */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-1">Choose Category</label>
          <select
            value={filterCategory}
            onChange={(e) => { setFilterCategory(e.target.value); setSelectedConfig('') }}
            className="w-full px-3 py-2 bg-[#0f172a] border border-[#334155] rounded-md text-sm text-white"
          >
            <option value="">All categories</option>
            {CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>{cat.charAt(0).toUpperCase() + cat.slice(1)}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-1">Choose Image Type</label>
          <select
            value={filterImageType}
            onChange={(e) => { setFilterImageType(e.target.value); setSelectedConfig('') }}
            className="w-full px-3 py-2 bg-[#0f172a] border border-[#334155] rounded-md text-sm text-white"
          >
            <option value="">All types</option>
            {imageTypes.map((type) => (
              <option key={type.name} value={type.name}>{type.display_name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-1">Select Configuration</label>
          <select
            value={selectedConfig}
            onChange={(e) => setSelectedConfig(e.target.value)}
            className="w-full px-3 py-2 bg-[#0f172a] border border-[#334155] rounded-md text-sm text-white"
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
        <label className="block text-sm font-medium text-gray-300 mb-2">Upload Images</label>
        <div className="border-2 border-dashed border-[#334155] rounded-lg p-8 text-center">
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
            className="cursor-pointer inline-flex items-center px-4 py-2 text-sm font-medium rounded-md text-[#0f172a] bg-[#A8BDFE] hover:bg-[#8ba8fd]"
          >
            Choose Images
          </label>
          <p className="mt-2 text-xs text-gray-500">Select one or more images to process</p>
        </div>

        {selectedFiles.length > 0 && (
          <div className="mt-4">
            <div className="flex justify-between items-center mb-2">
              <p className="text-sm font-medium text-gray-300">{selectedFiles.length} file(s) selected</p>
              <button onClick={clearFiles} className="text-sm text-red-400 hover:text-red-300">Clear</button>
            </div>
            <ul className="space-y-1 max-h-32 overflow-y-auto border border-[#334155] rounded-md p-2">
              {selectedFiles.map((file, idx) => (
                <li key={idx} className="text-sm text-gray-400">
                  {file.name}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="mb-6 p-4 bg-red-900/30 border border-red-700 rounded-md">
          <p className="text-sm text-red-300">{error}</p>
        </div>
      )}

      {/* Process Button */}
      <div className="mb-6">
        <button
          onClick={handleProcess}
          disabled={processing || !selectedConfig || selectedFiles.length === 0}
          className={`w-full py-3 px-4 rounded-md font-medium ${
            processing || !selectedConfig || selectedFiles.length === 0
              ? 'bg-gray-600 cursor-not-allowed text-gray-400'
              : 'bg-[#A8BDFE] hover:bg-[#8ba8fd] text-[#0f172a]'
          }`}
        >
          {processing ? 'Processing...' : `Process ${selectedFiles.length} Image(s)`}
        </button>
      </div>

      {/* Processing loader */}
      {processing && (
        <div className="mb-6 flex flex-col items-center justify-center py-12">
          <div className="relative">
            <div className="w-20 h-20 border-4 border-[#A8BDFE]/20 rounded-full animate-spin border-t-[#A8BDFE]"></div>
          </div>
          <p className="mt-4 text-sm font-medium text-gray-300 animate-pulse">
            Generating image...
          </p>
          <p className="mt-1 text-xs text-gray-500">This usually takes 30-60 seconds</p>
        </div>
      )}

      {/* Results */}
      {results.length > 0 && (
        <div className="pt-8 space-y-6">
          {results.map((result, idx) => (
            <div key={idx}>
              {result.success && result.output_url ? (
                <div className="flex flex-col items-center">
                  <div className="bg-[#0f172a] rounded-xl p-4 inline-block">
                    <a href={result.output_url} target="_blank" rel="noopener noreferrer">
                      <img
                        src={result.output_url}
                        alt="Processed"
                        className="rounded-lg object-contain max-h-[700px] cursor-pointer hover:opacity-90 transition-opacity"
                      />
                    </a>
                  </div>
                  <div className="mt-4 flex gap-4">
                    <a
                      href={result.output_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center px-4 py-2 text-sm font-medium rounded-md text-[#0f172a] bg-[#A8BDFE] hover:bg-[#8ba8fd] transition-colors"
                    >
                      Open full size
                    </a>
                    <a
                      href={result.output_url}
                      download
                      className="inline-flex items-center px-4 py-2 text-sm font-medium rounded-md text-gray-300 bg-[#334155] hover:bg-[#475569] transition-colors"
                    >
                      Download
                    </a>
                  </div>
                </div>
              ) : (
                <div className="p-4 rounded-md bg-red-900/20 border border-red-700/30">
                  <p className="text-sm text-red-400">Error: {result.error}</p>
                </div>
              )}
            </div>
          ))}

          {/* Summary */}
          {results.length > 1 && (
            <div className="p-4 bg-[#A8BDFE]/10 border border-[#A8BDFE]/20 rounded-md">
              <p className="text-sm text-[#A8BDFE]">
                <strong>Summary:</strong> {results.filter(r => r.success).length} succeeded, {results.filter(r => !r.success).length} failed
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
