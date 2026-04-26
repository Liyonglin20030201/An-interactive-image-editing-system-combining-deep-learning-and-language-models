import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { imageApi, editApi, taskApi } from '@/api'

export const useEditorStore = defineStore('editor', () => {
  const originalImage = ref(null)
  const originalImageId = ref(null)
  const currentImage = ref(null)
  const currentImageId = ref(null)
  
  const maskImage = ref(null)
  const maskImageId = ref(null)
  
  const currentInstruction = ref('')
  const parsedInstruction = ref(null)
  
  const currentTask = ref(null)
  const taskStatus = ref(null)
  const taskProgress = ref(0)
  const isProcessing = ref(false)
  
  const editHistory = ref([])
  const historyIndex = ref(-1)
  
  const settings = ref({
    seed: null,
    strength: 0.75,
    guidanceScale: 7.5,
    autoEnhance: true
  })

  const canUndo = computed(() => historyIndex.value > 0)
  const canRedo = computed(() => historyIndex.value < editHistory.value.length - 1)
  const hasImage = computed(() => !!originalImage.value)
  const hasMask = computed(() => !!maskImage.value)

  async function uploadImage(file) {
    try {
      const response = await imageApi.upload(file)
      const imageInfo = response.data
      
      originalImage.value = {
        ...imageInfo,
        url: imageApi.getImageUrl(imageInfo.image_id),
        thumbnailUrl: imageApi.getImageUrl(imageInfo.image_id, true)
      }
      originalImageId.value = imageInfo.image_id
      
      currentImage.value = { ...originalImage.value }
      currentImageId.value = imageInfo.image_id
      
      editHistory.value = [{ ...originalImage.value }]
      historyIndex.value = 0
      
      return originalImage.value
    } catch (error) {
      console.error('Failed to upload image:', error)
      throw error
    }
  }

  async function uploadMask(file) {
    try {
      const response = await imageApi.upload(file)
      const imageInfo = response.data
      
      maskImage.value = {
        ...imageInfo,
        url: imageApi.getImageUrl(imageInfo.image_id)
      }
      maskImageId.value = imageInfo.image_id
      
      return maskImage.value
    } catch (error) {
      console.error('Failed to upload mask:', error)
      throw error
    }
  }

  async function parseInstruction(instruction) {
    currentInstruction.value = instruction
    
    try {
      const response = await editApi.parseInstruction(
        instruction,
        originalImageId.value
      )
      parsedInstruction.value = response.data
      return parsedInstruction.value
    } catch (error) {
      console.error('Failed to parse instruction:', error)
      throw error
    }
  }

  async function submitEdit(instruction, useMask = false) {
    isProcessing.value = true
    
    try {
      const params = {
        instruction: instruction || currentInstruction.value,
        imageId: currentImageId.value || originalImageId.value,
        seed: settings.value.seed,
        strength: settings.value.strength,
        guidanceScale: settings.value.guidanceScale
      }
      
      if (useMask && maskImageId.value) {
        params.maskImageId = maskImageId.value
      }
      
      const response = await editApi.submitTask(params)
      currentTask.value = response.data
      taskStatus.value = response.data.status
      
      await pollTaskStatus(currentTask.value.task_id)
      
      return currentTask.value
    } catch (error) {
      console.error('Failed to submit edit task:', error)
      isProcessing.value = false
      throw error
    }
  }

  async function pollTaskStatus(taskId) {
    const maxAttempts = 300
    let attempts = 0
    
    while (attempts < maxAttempts) {
      await new Promise(resolve => setTimeout(resolve, 1000))
      
      try {
        const response = await taskApi.getStatus(taskId)
        taskStatus.value = response.data.status
        taskProgress.value = response.data.progress
        
        if (['completed', 'failed', 'cancelled'].includes(response.data.status)) {
          if (response.data.status === 'completed') {
            await loadTaskResult(taskId)
          }
          isProcessing.value = false
          return response.data
        }
      } catch (error) {
        console.error('Error polling task status:', error)
      }
      
      attempts++
    }
    
    isProcessing.value = false
    throw new Error('Task polling timeout')
  }

  async function loadTaskResult(taskId) {
    try {
      const response = await taskApi.getResult(taskId)
      const result = response.data
      
      if (result.image_url) {
        const imageIdMatch = result.image_url.match(/\/images\/([^/?]+)/)
        const newImageId = imageIdMatch ? imageIdMatch[1] : null
        
        currentImage.value = {
          url: result.image_url,
          thumbnailUrl: result.thumbnail_url,
          image_id: newImageId
        }
        currentImageId.value = newImageId
        
        if (historyIndex.value < editHistory.value.length - 1) {
          editHistory.value = editHistory.value.slice(0, historyIndex.value + 1)
        }
        
        editHistory.value.push({ ...currentImage.value })
        historyIndex.value = editHistory.value.length - 1
      }
      
      return result
    } catch (error) {
      console.error('Failed to load task result:', error)
      throw error
    }
  }

  function undo() {
    if (canUndo.value) {
      historyIndex.value--
      currentImage.value = editHistory.value[historyIndex.value]
      currentImageId.value = currentImage.value.image_id
    }
  }

  function redo() {
    if (canRedo.value) {
      historyIndex.value++
      currentImage.value = editHistory.value[historyIndex.value]
      currentImageId.value = currentImage.value.image_id
    }
  }

  function reset() {
    if (editHistory.value.length > 0) {
      historyIndex.value = 0
      currentImage.value = editHistory.value[0]
      currentImageId.value = originalImageId.value
    }
  }

  function clearAll() {
    originalImage.value = null
    originalImageId.value = null
    currentImage.value = null
    currentImageId.value = null
    maskImage.value = null
    maskImageId.value = null
    currentInstruction.value = ''
    parsedInstruction.value = null
    currentTask.value = null
    taskStatus.value = null
    taskProgress.value = 0
    isProcessing.value = false
    editHistory.value = []
    historyIndex.value = -1
  }

  function clearMask() {
    maskImage.value = null
    maskImageId.value = null
  }

  return {
    originalImage,
    originalImageId,
    currentImage,
    currentImageId,
    maskImage,
    maskImageId,
    currentInstruction,
    parsedInstruction,
    currentTask,
    taskStatus,
    taskProgress,
    isProcessing,
    editHistory,
    historyIndex,
    settings,
    
    canUndo,
    canRedo,
    hasImage,
    hasMask,
    
    uploadImage,
    uploadMask,
    parseInstruction,
    submitEdit,
    pollTaskStatus,
    loadTaskResult,
    undo,
    redo,
    reset,
    clearAll,
    clearMask
  }
})
