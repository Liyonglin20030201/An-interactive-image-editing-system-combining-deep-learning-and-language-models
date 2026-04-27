<template>
  <div class="editor-view">
    <el-row :gutter="24">
      <el-col :span="14">
        <el-card class="image-panel">
          <template #header>
            <div class="card-header">
              <span class="card-title">图像预览</span>
              <div class="header-actions">
                <el-button
                  :icon="ArrowLeft"
                  :disabled="!canUndo"
                  @click="handleUndo"
                  circle
                  size="small"
                />
                <el-button
                  :icon="ArrowRight"
                  :disabled="!canRedo"
                  @click="handleRedo"
                  circle
                  size="small"
                />
                <el-button
                  :icon="RefreshRight"
                  :disabled="!hasImage"
                  @click="handleReset"
                  circle
                  size="small"
                />
                <el-divider direction="vertical" />
                <el-select
                  v-model="viewMode"
                  size="small"
                  style="width: 120px"
                >
                  <el-option label="原图" value="original" />
                  <el-option label="当前" value="current" />
                  <el-option label="对比" value="compare" />
                </el-select>
              </div>
            </div>
          </template>

          <div class="image-display-area">
            <el-empty
              v-if="!hasImage"
              description="请上传一张图片开始编辑"
            >
              <el-upload
                :auto-upload="false"
                :show-file-list="false"
                :on-change="handleFileSelect"
                accept="image/*"
              >
                <el-button type="primary" :icon="Upload">选择图片</el-button>
              </el-upload>
            </el-empty>

            <template v-else>
              <div class="image-compare" v-if="viewMode === 'compare'">
                <div class="image-wrapper">
                  <span class="image-label">原图</span>
                  <div class="image-container">
                    <img :src="originalImage.url" alt="Original" />
                  </div>
                </div>
                <div class="image-wrapper">
                  <span class="image-label">编辑后</span>
                  <div class="image-container">
                    <img :src="currentImage.url" alt="Edited" />
                  </div>
                </div>
              </div>

              <div class="image-container" v-else>
                <img
                  :src="viewMode === 'original' ? originalImage.url : currentImage.url"
                  :alt="viewMode === 'original' ? 'Original' : 'Current'"
                />
              </div>
            </template>
          </div>

          <div class="image-toolbar" v-if="hasImage">
            <el-upload
              :auto-upload="false"
              :show-file-list="false"
              :on-change="handleFileSelect"
              accept="image/*"
            >
              <el-button :icon="Upload">更换图片</el-button>
            </el-upload>
            <el-button :icon="Download" @click="handleDownload">下载结果</el-button>
          </div>
        </el-card>

        <el-card class="mask-panel" v-if="parsedInstruction && parsedInstruction.requires_mask">
          <template #header>
            <div class="card-header">
              <span class="card-title">遮罩选择</span>
              <span class="hint-text">{{ targetRegionHint }}</span>
            </div>
          </template>

          <div class="mask-display">
            <div v-if="hasMask" class="mask-preview">
              <div class="image-container">
                <img :src="maskImage.url" alt="Mask" />
              </div>
              <div class="mask-actions" style="margin-top: 12px; display: flex; gap: 8px; justify-content: center;">
                <el-button type="primary" size="small" @click="openMaskDrawer">
                  <el-icon><Edit /></el-icon>
                  重绘遮罩
                </el-button>
                <el-button type="danger" size="small" @click="clearMask">
                  <el-icon><Delete /></el-icon>
                  清除遮罩
                </el-button>
              </div>
            </div>
            <div v-else class="mask-empty">
              <el-empty description="请绘制或上传遮罩图片" :image-size="60">
                <div class="mask-empty-actions" style="display: flex; gap: 12px; justify-content: center;">
                  <el-button type="primary" @click="openMaskDrawer">
                    <el-icon><EditPen /></el-icon>
                    绘制遮罩
                  </el-button>
                  <el-upload
                    :auto-upload="false"
                    :show-file-list="false"
                    :on-change="handleMaskUpload"
                    accept="image/*"
                  >
                    <el-button :icon="Upload">上传遮罩</el-button>
                  </el-upload>
                </div>
              </el-empty>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="10">
        <el-card class="instruction-panel">
          <template #header>
            <div class="card-header">
              <span class="card-title">编辑指令</span>
              <el-tag type="info" effect="plain">用大白话描述你的需求</el-tag>
            </div>
          </template>

          <el-form label-position="top" :model="formModel" :rules="formRules" ref="formRef">
            <el-form-item label="描述你想要的修改" prop="instruction">
              <el-input
                v-model="formModel.instruction"
                type="textarea"
                :rows="4"
                placeholder="例如：把背景换成海边，让天空更蓝一些，整体风格改成油画风..."
                class="instruction-input"
                :disabled="isProcessing"
              />
              <div class="input-hint" v-if="formErrors.instruction">
                <el-icon><Warning /></el-icon>
                <span>{{ formErrors.instruction }}</span>
              </div>
            </el-form-item>

            <el-form-item label="快速模板">
              <div class="template-buttons">
                <el-tag
                  v-for="template in quickTemplates"
                  :key="template.id"
                  class="template-tag"
                  @click="applyTemplate(template.value)"
                  effect="light"
                >
                  {{ template.label }}
                </el-tag>
              </div>
            </el-form-item>

            <el-divider />

            <el-form-item label="高级参数">
              <el-collapse v-model="advancedParamsExpanded">
                <el-collapse-item title="展开更多设置" name="advanced">
                  <el-form-item label="随机种子">
                    <el-input-number
                      v-model="settings.seed"
                      :min="-1"
                      :max="999999"
                      :controls="false"
                      placeholder="-1 表示随机"
                      style="width: 100%"
                    />
                    <div class="field-hint">固定种子可获得可复现的编辑结果</div>
                  </el-form-item>

                  <el-form-item label="编辑强度">
                    <el-slider
                      v-model="settings.strength"
                      :min="0"
                      :max="1"
                      :step="0.05"
                      show-input
                      :show-tooltip="true"
                      :format-tooltip="val => `${(val * 100).toFixed(0)}%`"
                    />
                    <div class="slider-hint">
                      <span>弱 (0%)</span>
                      <span>强 (100%)</span>
                    </div>
                  </el-form-item>

                  <el-form-item label="提示词引导强度">
                    <el-slider
                      v-model="settings.guidanceScale"
                      :min="1"
                      :max="20"
                      :step="0.5"
                      show-input
                    />
                    <div class="field-hint">值越高，生成结果越贴近提示词描述</div>
                  </el-form-item>
                </el-collapse-item>
              </el-collapse>
            </el-form-item>
          </el-form>

          <div class="action-buttons">
            <el-button
              type="primary"
              size="large"
              :icon="MagicStick"
              :disabled="!formModel.instruction || isProcessing || !hasImage"
              :loading="isProcessing"
              @click="handleSubmit"
              style="width: 100%"
            >
              {{ isProcessing ? '正在处理中...' : '开始编辑' }}
            </el-button>
          </div>
        </el-card>

        <el-card class="preview-panel" v-if="parsedInstruction">
          <template #header>
            <div class="card-header">
              <span class="card-title">指令解析结果</span>
              <el-tag :type="confidenceTagType" size="small">
                置信度: {{ (parsedInstruction.confidence * 100).toFixed(0) }}%
              </el-tag>
            </div>
          </template>

          <div class="parsed-results">
            <template v-if="parsedInstruction.global_operations && parsedInstruction.global_operations.length > 0">
              <h4 class="section-title">
                <el-icon><TrendCharts /></el-icon>
                全局调整 ({{ parsedInstruction.global_operations.length }})
              </h4>
              <div class="operation-list">
                <div
                  v-for="(op, index) in parsedInstruction.global_operations"
                  :key="`g-${index}`"
                  class="operation-item"
                >
                  <div class="operation-header">
                    <el-tag size="small" type="primary">{{ op.type }}</el-tag>
                    <span class="priority-badge">优先级: {{ op.priority }}</span>
                  </div>
                  <p class="operation-desc">{{ op.description }}</p>
                  <div class="operation-params" v-if="op.parameters && Object.keys(op.parameters).length">
                    <span class="param-label">参数:</span>
                    <code>{{ formatParams(op.parameters) }}</code>
                  </div>
                </div>
              </div>
            </template>

            <template v-if="parsedInstruction.local_operations && parsedInstruction.local_operations.length > 0">
              <h4 class="section-title">
                <el-icon><Pointer /></el-icon>
                局部编辑 ({{ parsedInstruction.local_operations.length }})
              </h4>
              <div class="operation-list">
                <div
                  v-for="(op, index) in parsedInstruction.local_operations"
                  :key="`l-${index}`"
                  class="operation-item operation-item-warning"
                >
                  <div class="operation-header">
                    <el-tag size="small" type="warning">{{ op.type }}</el-tag>
                    <span class="priority-badge">优先级: {{ op.priority }}</span>
                  </div>
                  <p class="operation-desc">{{ op.description }}</p>
                  <div class="operation-params" v-if="op.parameters && Object.keys(op.parameters).length">
                    <span class="param-label">参数:</span>
                    <code>{{ formatParams(op.parameters) }}</code>
                  </div>
                  <div class="region-hint" v-if="op.region">
                    <el-icon><InfoFilled /></el-icon>
                    <span>{{ op.region.description }}</span>
                    <el-button 
                      type="primary" 
                      link 
                      size="small"
                      @click="openMaskDrawer"
                      style="margin-left: auto;"
                    >
                      点击绘制遮罩
                    </el-button>
                  </div>
                </div>
              </div>
            </template>

            <div class="estimated-time">
              <el-icon><Timer /></el-icon>
              <span>预计耗时: {{ parsedInstruction.estimated_time }} 秒</span>
            </div>
          </div>
        </el-card>

        <el-card class="progress-panel" v-if="isProcessing">
          <template #header>
            <div class="card-header">
              <span class="card-title">处理进度</span>
              <el-tag :type="statusTagType">{{ taskStatusLabel }}</el-tag>
            </div>
          </template>

          <div class="progress-info">
            <el-progress
              :percentage="Math.round(taskProgress * 100)"
              :status="progressStatus"
              :stroke-width="10"
              :text-inside="true"
            />
            <p class="progress-text">{{ progressMessage }}</p>
            
            <div class="progress-steps" v-if="totalSteps > 0">
              <div
                v-for="i in totalSteps"
                :key="i"
                class="progress-step"
                :class="{
                  'step-completed': i <= currentStep + 1,
                  'step-active': i === currentStep + 1,
                  'step-pending': i > currentStep + 1
                }"
              >
                <div class="step-circle">
                  <el-icon v-if="i <= currentStep"><Check /></el-icon>
                  <span v-else>{{ i }}</span>
                </div>
                <div class="step-line" v-if="i < totalSteps"></div>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <MaskDrawingModal
      v-model="showMaskModal"
      :image-url="currentImage?.url || originalImage?.url"
      :target-region="targetRegionForMask"
      @confirm="onMaskConfirm"
      @cancel="onMaskCancel"
    />
  </div>
</template>

<script setup>
import { ref, computed, watch, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Upload,
  Download,
  ArrowLeft,
  ArrowRight,
  RefreshRight,
  MagicStick,
  TrendCharts,
  Pointer,
  InfoFilled,
  Timer,
  Warning,
  Edit,
  Delete,
  EditPen,
  Check
} from '@element-plus/icons-vue'
import { useEditorStore } from '@/stores/editor'
import MaskDrawingModal from '@/components/MaskDrawingModal.vue'

const router = useRouter()
const editor = useEditorStore()

const formRef = ref(null)
const formModel = reactive({
  instruction: ''
})

const formErrors = reactive({
  instruction: ''
})

const formRules = {
  instruction: [
    { required: true, message: '请输入编辑指令', trigger: 'blur' },
    { min: 2, message: '指令至少需要2个字符', trigger: 'blur' }
  ]
}

const viewMode = ref('current')
const advancedParamsExpanded = ref(['advanced'])
const showMaskModal = ref(false)

const hasImage = computed(() => editor.hasImage)
const hasMask = computed(() => editor.hasMask)
const canUndo = computed(() => editor.canUndo)
const canRedo = computed(() => editor.canRedo)
const originalImage = computed(() => editor.originalImage)
const currentImage = computed(() => editor.currentImage)
const maskImage = computed(() => editor.maskImage)
const parsedInstruction = computed(() => editor.parsedInstruction)
const isProcessing = computed(() => editor.isProcessing)
const taskStatus = computed(() => editor.taskStatus)
const taskProgress = computed(() => editor.taskProgress)
const totalSteps = computed(() => {
  const parsed = editor.parsedInstruction
  if (!parsed) return 0
  return (parsed.global_operations?.length || 0) + (parsed.local_operations?.length || 0)
})
const currentStep = computed(() => {
  if (taskStatus.value === 'pending') return 0
  if (taskStatus.value === 'completed') return totalSteps.value
  return Math.floor(taskProgress.value * totalSteps.value)
})

const settings = computed({
  get: () => editor.settings,
  set: (val) => { editor.settings = val }
})

const targetRegionHint = computed(() => {
  if (!parsedInstruction.value) return '请选择需要编辑的区域'
  if (!parsedInstruction.value.local_operations || parsedInstruction.value.local_operations.length === 0) {
    return '请选择需要编辑的区域'
  }
  const regions = parsedInstruction.value.local_operations
    .filter(op => op.region?.description)
    .map(op => op.region.description)
  if (regions.length > 0) {
    return regions.join('; ')
  }
  return '请选择需要编辑的区域'
})

const targetRegionForMask = computed(() => {
  if (!parsedInstruction.value) return ''
  if (!parsedInstruction.value.local_operations || parsedInstruction.value.local_operations.length === 0) {
    return ''
  }
  const regions = parsedInstruction.value.local_operations
    .filter(op => op.region?.description)
    .map(op => op.region.description)
  return regions.join('; ')
})

const confidenceTagType = computed(() => {
  if (!parsedInstruction.value) return 'info'
  const confidence = parsedInstruction.value.confidence
  if (confidence >= 0.8) return 'success'
  if (confidence >= 0.5) return 'warning'
  return 'danger'
})

const taskStatusLabel = computed(() => {
  const statusMap = {
    pending: '等待处理',
    processing: '处理中',
    completed: '已完成',
    failed: '失败',
    cancelled: '已取消'
  }
  return statusMap[taskStatus.value] || '未知'
})

const statusTagType = computed(() => {
  switch (taskStatus.value) {
    case 'completed': return 'success'
    case 'processing': return 'primary'
    case 'pending': return 'info'
    case 'failed': return 'danger'
    case 'cancelled': return 'warning'
    default: return 'info'
  }
})

const progressStatus = computed(() => {
  switch (taskStatus.value) {
    case 'completed': return 'success'
    case 'failed': return 'exception'
    default: return null
  }
})

const progressMessage = computed(() => {
  if (taskStatus.value === 'pending') return '任务正在排队等待处理...'
  if (taskStatus.value === 'processing') {
    return `正在执行第 ${currentStep.value + 1}/${totalSteps.value} 步操作 (${Math.round(taskProgress.value * 100)}%)`
  }
  if (taskStatus.value === 'completed') return '所有操作已完成！'
  if (taskStatus.value === 'failed') return '处理失败，请查看日志获取详细信息'
  if (taskStatus.value === 'cancelled') return '任务已被取消'
  return ''
})

const quickTemplates = [
  { id: 1, label: '油画风格', value: '把这张图片转换成油画风格，笔触要明显，色彩要丰富' },
  { id: 2, label: '卡通风格', value: '把这张图片变成卡通风格，像动画电影一样' },
  { id: 3, label: '增加亮度', value: '让图片更亮一些，提高整体亮度' },
  { id: 4, label: '增加对比度', value: '增强图片的对比度，让色彩更鲜明' },
  { id: 5, label: '高清放大', value: '把这张图片放大2倍，保持清晰度，去除噪点' },
  { id: 6, label: '赛博朋克', value: '给图片添加赛博朋克风格，霓虹灯光，未来感' },
]

watch(() => formModel.instruction, async (newVal, oldVal) => {
  if (newVal && newVal.length > 3 && hasImage.value && newVal !== oldVal) {
    await validateForm()
    if (formErrors.instruction) return
    
    try {
      await editor.parseInstruction(newVal)
    } catch (e) {
      console.error('Failed to parse instruction:', e)
      ElMessage.error('指令解析失败: ' + (e.message || '未知错误'))
    }
  }
})

watch(parsedInstruction, (newVal) => {
  if (newVal && newVal.requires_mask && !hasMask.value && !showMaskModal.value) {
    setTimeout(() => {
      ElMessage.warning('此操作需要选择编辑区域，请绘制遮罩')
      if (hasImage.value) {
        showMaskModal.value = true
      }
    }, 300)
  }
}, { deep: false })

async function validateForm() {
  formErrors.instruction = ''
  
  if (!formModel.instruction || formModel.instruction.trim() === '') {
    formErrors.instruction = '请输入编辑指令'
    return false
  }
  
  if (formModel.instruction.trim().length < 2) {
    formErrors.instruction = '指令至少需要2个字符'
    return false
  }
  
  return true
}

function applyTemplate(template) {
  formModel.instruction = template
}

async function handleFileSelect(file) {
  try {
    await editor.uploadImage(file.raw)
    ElMessage.success('图片上传成功')
    formErrors.instruction = ''
  } catch (error) {
    const errorMsg = error.response?.data?.error?.message || error.message || '未知错误'
    const suggestion = error.response?.data?.error?.suggestion || ''
    ElMessage.error(`图片上传失败: ${errorMsg}${suggestion ? ` - ${suggestion}` : ''}`)
  }
}

async function handleMaskUpload(file) {
  try {
    await editor.uploadMask(file.raw)
    ElMessage.success('遮罩上传成功')
  } catch (error) {
    ElMessage.error('遮罩上传失败: ' + (error.message || '未知错误'))
  }
}

function clearMask() {
  editor.clearMask()
  ElMessage.info('遮罩已清除')
}

function openMaskDrawer() {
  if (!hasImage.value) {
    ElMessage.warning('请先上传图片')
    return
  }
  showMaskModal.value = true
}

function onMaskConfirm(maskData) {
  showMaskModal.value = false
  ElMessage.success('遮罩已保存')
}

function onMaskCancel() {
  showMaskModal.value = false
}

async function handleSubmit() {
  if (!(await validateForm())) {
    ElMessage.warning(formErrors.instruction)
    return
  }

  if (!hasImage.value) {
    ElMessage.warning('请先上传图片')
    return
  }

  if (parsedInstruction.value && parsedInstruction.value.requires_mask && !hasMask.value) {
    ElMessage.warning('此操作需要选择编辑区域，请先绘制遮罩')
    showMaskModal.value = true
    return
  }

  try {
    await editor.submitEdit(
      formModel.instruction,
      parsedInstruction.value?.requires_mask
    )
    ElMessage.success('编辑完成！')
  } catch (error) {
    const errorMsg = error.response?.data?.error?.message || error.message || '未知错误'
    const suggestion = error.response?.data?.error?.suggestion || ''
    ElMessage.error(`编辑失败: ${errorMsg}${suggestion ? `\n建议: ${suggestion}` : ''}`)
  }
}

function formatParams(params) {
  if (!params) return '{}'
  try {
    return JSON.stringify(params)
  } catch {
    return '{}'
  }
}

function handleUndo() {
  editor.undo()
}

function handleRedo() {
  editor.redo()
}

function handleReset() {
  editor.reset()
  ElMessage.info('已重置到原图')
}

function handleDownload() {
  if (!currentImage.value?.url) return
  
  const link = document.createElement('a')
  link.href = currentImage.value.url
  link.download = `edited_${Date.now()}.png`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
}
</script>

<style lang="scss" scoped>
.editor-view {
  width: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-weight: 600;
  font-size: 15px;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.hint-text {
  font-size: 12px;
  color: #e6a23c;
  padding: 4px 8px;
  background: #fdf6ec;
  border-radius: 4px;
}

.image-panel,
.instruction-panel,
.mask-panel,
.preview-panel,
.progress-panel {
  margin-bottom: 24px;
}

.image-display-area {
  min-height: 400px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.image-compare {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  width: 100%;
}

.image-wrapper {
  position: relative;
  
  .image-label {
    position: absolute;
    top: 8px;
    left: 8px;
    background: rgba(0, 0, 0, 0.6);
    color: #fff;
    padding: 4px 12px;
    border-radius: 4px;
    font-size: 12px;
    z-index: 10;
  }

  .image-container {
    min-height: 200px;
  }
}

.image-toolbar {
  display: flex;
  gap: 12px;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.mask-display {
  min-height: 150px;
}

.mask-empty {
  text-align: center;
  padding: 20px 0;
}

.mask-empty-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
}

.mask-preview {
  width: 100%;
  text-align: center;

  .image-container {
    min-height: 100px;
    max-height: 200px;
  }
}

.mask-actions {
  display: flex;
  gap: 8px;
  justify-content: center;
}

.instruction-input {
  :deep(.el-textarea__inner) {
    min-height: 100px;
    resize: vertical;
    font-size: 14px;
  }
}

.input-hint {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 8px;
  padding: 8px 12px;
  background: #fef0f0;
  border-radius: 4px;
  font-size: 13px;
  color: #f56c6c;
}

.field-hint {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.template-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.template-tag {
  cursor: pointer;
  transition: all 0.3s;
  padding: 6px 12px;

  &:hover {
    background: #409eff;
    color: #fff;
    border-color: #409eff;
  }
}

.action-buttons {
  margin-top: 20px;
}

.parsed-results {
  .section-title {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 14px;
    font-weight: 600;
    color: #303133;
    margin: 16px 0 8px;
  }

  .operation-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .operation-item {
    background: #f5f7fa;
    border-radius: 8px;
    padding: 12px;
    border-left: 3px solid #409eff;
  }

  .operation-item-warning {
    border-left: 3px solid #e6a23c;
  }

  .operation-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
  }

  .priority-badge {
    font-size: 12px;
    color: #909399;
  }

  .operation-desc {
    font-size: 13px;
    color: #606266;
    margin: 0 0 8px;
  }

  .operation-params {
    font-size: 12px;
    display: flex;
    align-items: center;
    gap: 6px;

    .param-label {
      color: #909399;
    }

    code {
      background: #e4e7ed;
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 11px;
    }
  }

  .region-hint {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 8px;
    padding: 8px;
    background: #fdf6ec;
    border-radius: 4px;
    font-size: 12px;
    color: #e6a23c;
  }
}

.estimated-time {
  margin-top: 16px;
  padding: 12px;
  background: #ecf5ff;
  border-radius: 8px;
  font-size: 13px;
  color: #409eff;
  display: flex;
  align-items: center;
  gap: 6px;
}

.progress-info {
  padding: 12px 0;

  .progress-text {
    text-align: center;
    margin-top: 12px;
    font-size: 14px;
    color: #606266;
  }

  .progress-steps {
    display: flex;
    align-items: center;
    justify-content: center;
    margin-top: 20px;

    .progress-step {
      display: flex;
      align-items: center;

      .step-circle {
        width: 28px;
        height: 28px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 12px;
        font-weight: 500;
        transition: all 0.3s;
      }

      .step-line {
        width: 40px;
        height: 2px;
        margin: 0 8px;
        transition: all 0.3s;
      }

      &.step-pending {
        .step-circle {
          background: #f5f7fa;
          color: #909399;
          border: 2px solid #e4e7ed;
        }
        .step-line {
          background: #e4e7ed;
        }
      }

      &.step-active {
        .step-circle {
          background: #409eff;
          color: #fff;
          animation: pulse 1.5s ease-in-out infinite;
        }
        .step-line {
          background: linear-gradient(90deg, #409eff, #e4e7ed);
        }
      }

      &.step-completed {
        .step-circle {
          background: #67c23a;
          color: #fff;
        }
        .step-line {
          background: #67c23a;
        }
      }
    }
  }
}

@keyframes pulse {
  0%, 100% {
    transform: scale(1);
    box-shadow: 0 0 0 0 rgba(64, 158, 255, 0.4);
  }
  50% {
    transform: scale(1.05);
    box-shadow: 0 0 0 10px rgba(64, 158, 255, 0);
  }
}

.slider-hint {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
</style>
