import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 300000,
  headers: {
    'Content-Type': 'application/json'
  }
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

export const imageApi = {
  upload(file) {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/images/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  getImageUrl(imageId, thumbnail = false) {
    return `/api/v1/images/${imageId}${thumbnail ? '?thumbnail=true' : ''}`
  },

  delete(imageId) {
    return api.delete(`/images/${imageId}`)
  }
}

export const editApi = {
  parseInstruction(instruction, imageId = null) {
    const formData = new FormData()
    formData.append('instruction', instruction)
    if (imageId) {
      formData.append('image_id', imageId)
    }
    return api.post('/edit/parse', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  submitTask(params) {
    const formData = new FormData()
    
    if (params.instruction) formData.append('instruction', params.instruction)
    if (params.imageId) formData.append('image_id', params.imageId)
    if (params.maskImageId) formData.append('mask_image_id', params.maskImageId)
    if (params.seed !== undefined && params.seed !== null) formData.append('seed', params.seed)
    if (params.strength !== undefined) formData.append('strength', params.strength)
    if (params.guidanceScale !== undefined) formData.append('guidance_scale', params.guidanceScale)
    
    return api.post('/edit/submit', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  }
}

export const taskApi = {
  getStatus(taskId) {
    return api.get(`/tasks/${taskId}`)
  },

  getResult(taskId) {
    return api.get(`/tasks/${taskId}/result`)
  },

  cancel(taskId) {
    return api.post(`/tasks/${taskId}/cancel`)
  },

  list(status = null, limit = 20) {
    const params = {}
    if (status) params.status = status
    params.limit = limit
    return api.get('/tasks', { params })
  }
}

export const systemApi = {
  health() {
    return api.get('/health')
  },

  getModelsStatus() {
    return api.get('/models/status')
  }
}

export default api
