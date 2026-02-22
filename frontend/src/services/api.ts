import axios from 'axios'

// API base URL - empty string uses relative URLs (works with Vite proxy in dev, same-origin in prod)
const API_BASE_URL = ''

// Create axios instance with default config
const apiClient = axios.create({
  baseURL: API_BASE_URL,
})

// API service functions
export const api = {
  // Health check
  healthCheck: async () => {
    const response = await apiClient.get('/api/health')
    return response.data
  },

  // Categories (predefined list)
  getCategories: async () => {
    const response = await apiClient.get('/api/categories')
    return response.data
  },

  // Image types
  getImageTypes: async () => {
    const response = await apiClient.get('/api/image-types')
    return response.data
  },

  // Configurations
  getConfigs: async (filters?: {
    marketplace_name?: string
    category?: string
    image_type_id?: number
  }) => {
    const response = await apiClient.get('/api/configs', { params: filters })
    return response.data
  },

  getConfig: async (configId: string) => {
    const response = await apiClient.get(`/api/configs/${configId}`)
    return response.data
  },

  deleteConfig: async (configId: string) => {
    const response = await apiClient.delete(`/api/configs/${configId}`)
    return response.data
  },

  // Config creation workflow
  uploadReferenceImage: async (
    marketplaceName: string,
    category: string,
    imageTypeId: number,
    file: File
  ) => {
    const formData = new FormData()
    formData.append('marketplace_name', marketplaceName)
    formData.append('category', category)
    formData.append('image_type_id', imageTypeId.toString())
    formData.append('file', file)

    const response = await apiClient.post('/api/configs/upload-reference', formData)
    return response.data
  },

  analyzeReference: async (
    referenceImagePath: string,
    imageType: string
  ) => {
    const response = await apiClient.post('/api/configs/analyze-reference', {
      reference_image_path: referenceImagePath,
      image_type: imageType,
    }, {
      headers: { 'Content-Type': 'application/json' },
    })
    return response.data
  },

  createConfiguration: async (config: any) => {
    const response = await apiClient.post('/api/configs/create', config, {
      headers: { 'Content-Type': 'application/json' },
    })
    return response.data
  },

  updateConfig: async (configId: string, fields: any) => {
    const response = await apiClient.put(`/api/configs/${configId}`, fields, {
      headers: { 'Content-Type': 'application/json' },
    })
    return response.data
  },

  // Image processing
  processSingleImage: async (file: File, configId: string) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('config_id', configId)

    const response = await apiClient.post('/api/process/single', formData)
    return response.data
  },

  processBatchImages: async (files: File[], configId: string) => {
    const formData = new FormData()
    files.forEach(file => formData.append('files', file))
    formData.append('config_id', configId)

    const response = await apiClient.post('/api/process/batch', formData)
    return response.data
  },

  // Job status
  getJobStatus: async (jobId: string) => {
    const response = await apiClient.get(`/api/jobs/${jobId}`)
    return response.data
  },
}

export default apiClient
