<template>
  <el-dialog
    v-model="visible"
    title="绘制遮罩区域"
    width="80%"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    class="mask-drawing-dialog"
  >
    <div class="mask-drawing-container">
      <div class="region-hint" v-if="targetRegion">
        <el-alert
          :title="'请选择区域: ' + targetRegion"
          type="warning"
          :closable="false"
          show-icon
        />
      </div>

      <div class="toolbar">
        <div class="tool-group">
          <el-radio-group v-model="drawMode" size="small">
            <el-radio-button label="rectangle">
              <el-icon><Grid /></el-icon>
              矩形
            </el-radio-button>
            <el-radio-button label="brush">
              <el-icon><Edit /></el-icon>
              画笔
            </el-radio-button>
            <el-radio-button label="eraser">
              <el-icon><Delete /></el-icon>
              橡皮擦
            </el-radio-button>
          </el-radio-group>
        </div>

        <el-divider direction="vertical" v-if="drawMode === 'brush' || drawMode === 'eraser'" />

        <div class="tool-group" v-if="drawMode === 'brush' || drawMode === 'eraser'">
          <span class="label">画笔大小:</span>
          <el-slider
            v-model="brushSize"
            :min="5"
            :max="100"
            :step="5"
            style="width: 150px"
          />
          <span class="value">{{ brushSize }}px</span>
        </div>

        <el-divider direction="vertical" />

        <div class="tool-group">
          <el-button size="small" @click="undo" :disabled="historyStack.length === 0">
            <el-icon><Undo /></el-icon>
            撤销
          </el-button>
          <el-button size="small" @click="clearMask">
            <el-icon><Delete /></el-icon>
            清除
          </el-button>
        </div>

        <el-divider direction="vertical" />

        <div class="tool-group">
          <span class="preview-label">遮罩预览:</span>
          <el-switch
            v-model="showOverlay"
            active-text="显示"
            inactive-text="隐藏"
          />
        </div>
      </div>

      <div class="canvas-container" ref="canvasContainerRef">
        <canvas
          ref="imageCanvasRef"
          class="canvas-layer"
          @mousedown="handleMouseDown"
          @mousemove="handleMouseMove"
          @mouseup="handleMouseUp"
          @mouseleave="handleMouseUp"
        />
        <canvas
          ref="maskCanvasRef"
          class="canvas-layer canvas-mask"
          style="pointer-events: none"
        />
        <canvas
          ref="previewCanvasRef"
          class="canvas-layer canvas-preview"
          :class="{ 'canvas-visible': showOverlay }"
          style="pointer-events: none"
        />
      </div>

      <div class="instructions">
        <el-icon><InfoFilled /></el-icon>
        <span v-if="drawMode === 'rectangle'">拖拽鼠标绘制矩形区域 - 白色区域为需要编辑的部分</span>
        <span v-else-if="drawMode === 'brush'">使用画笔涂抹 - 白色区域为需要编辑的部分</span>
        <span v-else-if="drawMode === 'eraser'">使用橡皮擦清除遮罩区域</span>
      </div>
    </div>

    <template #footer>
      <el-button @click="handleCancel">取消</el-button>
      <el-button type="primary" @click="handleConfirm" :loading="saving">
        确认遮罩
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch, computed, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Grid,
  Edit,
  Delete,
  Undo,
  InfoFilled,
} from '@element-plus/icons-vue'
import { imageApi } from '@/api'
import { useEditorStore } from '@/stores/editor'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  imageUrl: {
    type: String,
    default: ''
  },
  targetRegion: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['update:visible', 'confirm', 'cancel'])

const editor = useEditorStore()

const imageCanvasRef = ref(null)
const maskCanvasRef = ref(null)
const previewCanvasRef = ref(null)
const canvasContainerRef = ref(null)

const drawMode = ref('rectangle')
const brushSize = ref(20)
const showOverlay = ref(true)
const saving = ref(false)

const isDrawing = ref(false)
const startX = ref(0)
const startY = ref(0)
const currentX = ref(0)
const currentY = ref(0)

const imageCanvasCtx = ref(null)
const maskCanvasCtx = ref(null)
const previewCanvasCtx = ref(null)

const historyStack = ref([])
const imageLoaded = ref(false)
const imageObj = ref(null)

const visibleModel = computed({
  get: () => props.visible,
  set: (val) => emit('update:visible', val)
})

watch(() => props.visible, (newVal) => {
  if (newVal && props.imageUrl) {
    nextTick(() => {
      initCanvas()
      loadImage()
    })
  }
})

function initCanvas() {
  if (!imageCanvasRef.value || !maskCanvasRef.value || !previewCanvasRef.value) return
  
  const container = canvasContainerRef.value
  const width = container.clientWidth
  const height = container.clientHeight
  
  imageCanvasRef.value.width = width
  imageCanvasRef.value.height = height
  maskCanvasRef.value.width = width
  previewCanvasRef.value.width = width
  
  imageCanvasCtx.value = imageCanvasRef.value.getContext('2d')
  maskCanvasCtx.value = maskCanvasRef.value.getContext('2d')
  previewCanvasCtx.value = previewCanvasRef.value.getContext('2d')
  
  maskCanvasCtx.value.fillStyle = 'rgba(0, 0, 0, 255)'
  maskCanvasCtx.value.fillRect(0, 0, width, height)
}

function loadImage() {
  if (!props.imageUrl || !imageCanvasCtx.value) return
  
  imageLoaded.value = false
  const img = new Image()
  img.crossOrigin = 'anonymous'
  
  img.onload = () => {
    imageObj.value = img
    
    const container = canvasContainerRef.value
    const canvasWidth = container.clientWidth
    const canvasHeight = container.clientHeight
    
    const imgRatio = img.width / img.height
    const containerRatio = canvasWidth / canvasHeight
    
    let drawWidth, drawHeight, offsetX, offsetY
    
    if (imgRatio > containerRatio) {
      drawWidth = canvasWidth
      drawHeight = canvasWidth / imgRatio
      offsetX = 0
      offsetY = (canvasHeight - drawHeight) / 2
    } else {
      drawHeight = canvasHeight
      drawWidth = canvasHeight * imgRatio
      offsetX = (canvasWidth - drawWidth) / 2
      offsetY = 0
    }
    
    imageCanvasCtx.value.clearRect(0, 0, canvasWidth, canvasHeight)
    imageCanvasCtx.value.drawImage(img, offsetX, offsetY, drawWidth, drawHeight)
    
    maskCanvasCtx.value.clearRect(0, 0, canvasWidth, canvasHeight)
    maskCanvasCtx.value.fillStyle = 'rgba(0, 0, 0, 255)'
    maskCanvasCtx.value.fillRect(0, 0, canvasWidth, canvasHeight)
    
    historyStack.value = []
    saveHistory()
    
    imageLoaded.value = true
    updatePreview()
  }
  
  img.onerror = () => {
    ElMessage.error('图片加载失败')
  }
  
  img.src = props.imageUrl
}

function getCanvasCoords(e) {
  const canvas = imageCanvasRef.value
  const rect = canvas.getBoundingClientRect()
  return {
    x: e.clientX - rect.left,
    y: e.clientY - rect.top
  }
}

function handleMouseDown(e) {
  if (!imageLoaded.value) return
  
  const coords = getCanvasCoords(e)
  isDrawing.value = true
  startX.value = coords.x
  startY.value = coords.y
  currentX.value = coords.x
  currentY.value = coords.y
  
  if (drawMode.value === 'brush' || drawMode.value === 'eraser') {
    drawOnMask(coords.x, coords.y)
  }
}

function handleMouseMove(e) {
  if (!isDrawing.value || !imageLoaded.value) return
  
  const coords = getCanvasCoords(e)
  currentX.value = coords.x
  currentY.value = coords.y
  
  if (drawMode.value === 'brush' || drawMode.value === 'eraser') {
    drawOnMask(coords.x, coords.y)
  } else if (drawMode.value === 'rectangle') {
    drawTempRect()
  }
}

function handleMouseUp() {
  if (!isDrawing.value) return
  
  isDrawing.value = false
  
  if (drawMode.value === 'rectangle' && imageLoaded.value) {
    drawRectangle()
  }
  
  saveHistory()
  updatePreview()
}

function drawOnMask(x, y) {
  const ctx = maskCanvasCtx.value
  const canvas = maskCanvasRef.value
  
  ctx.save()
  
  if (drawMode.value === 'brush') {
    ctx.fillStyle = 'rgba(255, 255, 255, 255)'
  } else if (drawMode.value === 'eraser') {
    ctx.fillStyle = 'rgba(0, 0, 0, 255)'
  }
  
  ctx.beginPath()
  ctx.arc(x, y, brushSize.value / 2, 0, Math.PI * 2)
  ctx.fill()
  
  ctx.restore()
}

function drawTempRect() {
  if (!imageLoaded.value) return
  
  const ctx = maskCanvasCtx.value
  const canvas = maskCanvasRef.value
  
  if (historyStack.value.length > 0) {
    restoreFromHistory(historyStack.value.length - 1)
  }
  
  ctx.save()
  ctx.fillStyle = 'rgba(255, 255, 255, 255)'
  ctx.fillRect(
    Math.min(startX.value, currentX.value),
    Math.min(startY.value, currentY.value),
    Math.abs(currentX.value - startX.value),
    Math.abs(currentY.value - startY.value)
  )
  ctx.restore()
  
  updatePreview()
}

function drawRectangle() {
  const ctx = maskCanvasCtx.value
  
  ctx.save()
  ctx.fillStyle = 'rgba(255, 255, 255, 255)'
  ctx.fillRect(
    Math.min(startX.value, currentX.value),
    Math.min(startY.value, currentY.value),
    Math.abs(currentX.value - startX.value),
    Math.abs(currentY.value - startY.value)
  )
  ctx.restore()
}

function saveHistory() {
  const canvas = maskCanvasRef.value
  if (!canvas) return
  
  const imageData = canvas.toDataURL('image/png')
  historyStack.value.push(imageData)
  
  if (historyStack.value.length > 50) {
    historyStack.value.shift()
  }
}

function undo() {
  if (historyStack.value.length <= 1) return
  
  historyStack.value.pop()
  restoreFromHistory(historyStack.value.length - 1)
  updatePreview()
}

function restoreFromHistory(index) {
  if (index < 0 || index >= historyStack.value.length) return
  
  const ctx = maskCanvasCtx.value
  const canvas = maskCanvasRef.value
  const img = new Image()
  
  img.onload = () => {
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    ctx.drawImage(img, 0, 0)
    updatePreview()
  }
  
  img.src = historyStack.value[index]
}

function clearMask() {
  const ctx = maskCanvasCtx.value
  const canvas = maskCanvasRef.value
  
  ctx.fillStyle = 'rgba(0, 0, 0, 255)'
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  
  saveHistory()
  updatePreview()
  
  ElMessage.info('遮罩已清除')
}

function updatePreview() {
  if (!showOverlay.value) return
  
  const previewCtx = previewCanvasCtx.value
  const maskCtx = maskCanvasCtx.value
  const previewCanvas = previewCanvasRef.value
  const maskCanvas = maskCanvasRef.value
  
  previewCtx.clearRect(0, 0, previewCanvas.width, previewCanvas.height)
  
  const maskImageData = maskCtx.getImageData(0, 0, maskCanvas.width, maskCanvas.height)
  const previewImageData = previewCtx.createImageData(previewCanvas.width, previewCanvas.height)
  
  for (let i = 0; i < maskImageData.data.length; i += 4) {
    const isWhite = maskImageData.data[i] > 128
    
    if (isWhite) {
      previewImageData.data[i] = 255
      previewImageData.data[i + 1] = 100
      previewImageData.data[i + 2] = 100
      previewImageData.data[i + 3] = 150
    } else {
      previewImageData.data[i] = 0
      previewImageData.data[i + 1] = 0
      previewImageData.data[i + 2] = 0
      previewImageData.data[i + 3] = 0
    }
  }
  
  previewCtx.putImageData(previewImageData, 0, 0)
}

watch(showOverlay, () => {
  if (showOverlay.value) {
    updatePreview()
  }
})

async function handleConfirm() {
  if (!imageLoaded.value) {
    ElMessage.warning('请先加载图片')
    return
  }
  
  const maskCanvas = maskCanvasRef.value
  if (!maskCanvas) return
  
  const maskData = maskCtxToImageData(maskCanvas)
  
  const hasWhite = maskData.some(pixel => pixel > 128)
  if (!hasWhite) {
    ElMessage.warning('请绘制至少一个遮罩区域')
    return
  }
  
  saving.value = true
  
  try {
    const maskBlob = await new Promise(resolve => {
      maskCanvas.toBlob(blob => resolve(blob), 'image/png')
    })
    
    const maskFile = new File([maskBlob], `mask_${Date.now()}.png`, { type: 'image/png' })
    
    const response = await imageApi.upload(maskFile)
    const maskInfo = response.data
    
    const maskDataObj = {
      id: maskInfo.image_id,
      name: maskInfo.filename,
      url: imageApi.getImageUrl(maskInfo.image_id),
      width: maskInfo.width,
      height: maskInfo.height,
      blob: maskBlob,
      canvasData: maskCanvas.toDataURL('image/png')
    }
    
    editor.maskImage.value = maskDataObj
    editor.maskImageId.value = maskInfo.image_id
    
    emit('confirm', maskDataObj)
    visibleModel.value = false
    
    ElMessage.success('遮罩已保存')
    
  } catch (error) {
    console.error('保存遮罩失败:', error)
    ElMessage.error('保存遮罩失败: ' + (error.message || '未知错误'))
  } finally {
    saving.value = false
  }
}

function maskCtxToImageData(canvas) {
  const ctx = canvas.getContext('2d')
  const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height)
  const maskData = []
  
  for (let i = 0; i < imageData.data.length; i += 4) {
    maskData.push(imageData.data[i])
  }
  
  return maskData
}

function handleCancel() {
  emit('cancel')
  visibleModel.value = false
}
</script>

<style lang="scss" scoped>
.mask-drawing-dialog {
  :deep(.el-dialog__body) {
    padding: 16px 20px;
  }
}

.mask-drawing-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.region-hint {
  margin-bottom: 8px;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 16px;
  background: #f5f7fa;
  border-radius: 8px;
  flex-wrap: wrap;

  .tool-group {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .label,
  .preview-label,
  .value {
    font-size: 13px;
    color: #606266;
    white-space: nowrap;
  }
}

.canvas-container {
  position: relative;
  width: 100%;
  height: 500px;
  background: repeating-conic-gradient(#f0f0f0 0% 25%, #fff 0% 50%) 50% / 20px 20px;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  overflow: hidden;

  .canvas-layer {
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    cursor: crosshair;
  }

  .canvas-mask {
    opacity: 0;
  }

  .canvas-preview {
    mix-blend-mode: overlay;
    transition: opacity 0.3s;
    opacity: 0;

    &.canvas-visible {
      opacity: 1;
    }
  }
}

.instructions {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  background: #ecf5ff;
  border-radius: 8px;
  font-size: 13px;
  color: #409eff;
}
</style>
