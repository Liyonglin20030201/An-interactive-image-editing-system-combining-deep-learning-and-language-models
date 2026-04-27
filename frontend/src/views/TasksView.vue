<template>
  <div class="tasks-view">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="card-title">任务历史</span>
          <div class="header-actions">
            <el-select v-model="filterStatus" placeholder="状态筛选" clearable size="small" style="width: 120px">
              <el-option label="待处理" value="pending" />
              <el-option label="处理中" value="processing" />
              <el-option label="已完成" value="completed" />
              <el-option label="失败" value="failed" />
              <el-option label="已取消" value="cancelled" />
            </el-select>
            <el-button :icon="Refresh" @click="loadTasks" circle size="small" />
          </div>
        </div>
      </template>

      <el-table :data="tasks" style="width: 100%" v-loading="loading">
        <el-table-column prop="task_id" label="任务ID" width="280">
          <template #default="{ row }">
            <span class="task-id">{{ row.task_id }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="instruction" label="指令" min-width="200">
          <template #default="{ row }">
            <el-tooltip :content="row.instruction" placement="top" :disabled="!row.instruction">
              <span class="instruction-text">{{ row.instruction || '-' }}</span>
            </el-tooltip>
          </template>
        </el-table-column>

        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)" size="small">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="progress" label="进度" width="150">
          <template #default="{ row }">
            <el-progress
              :percentage="Math.round(row.progress * 100)"
              :status="row.status === 'failed' ? 'exception' : null"
              :stroke-width="8"
            />
          </template>
        </el-table-column>

        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            <span>{{ formatDateTime(row.created_at) }}</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              size="small"
              v-if="row.status === 'completed'"
              @click="viewResult(row.task_id)"
            >
              查看结果
            </el-button>
            <el-button
              type="danger"
              link
              size="small"
              v-if="row.status === 'pending' || row.status === 'processing'"
              @click="cancelTask(row.task_id)"
            >
              取消
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!loading && tasks.length === 0" description="暂无任务记录" />
    </el-card>

    <el-dialog
      v-model="showResultDialog"
      title="任务结果"
      width="700px"
      :close-on-click-modal="false"
    >
      <div v-if="currentTaskResult" class="result-content">
        <div class="result-info">
          <el-descriptions :column="2" border size="small">
            <el-descriptions-item label="任务ID">{{ currentTaskResult.task_id }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="getStatusTagType(currentTaskResult.status)">
                {{ getStatusLabel(currentTaskResult.status) }}
              </el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </div>

        <div class="result-image" v-if="currentTaskResult.image_url">
          <h4>编辑结果</h4>
          <div class="image-container">
            <img :src="currentTaskResult.image_url" alt="Result" />
          </div>
          <div class="image-actions">
            <el-button :icon="Download" @click="downloadResult">下载图片</el-button>
          </div>
        </div>

        <div class="result-history" v-if="currentTaskResult.edit_history && currentTaskResult.edit_history.length">
          <h4>编辑历史 ({{ currentTaskResult.edit_history.length }} 步)</h4>
          <el-timeline>
            <el-timeline-item
              v-for="(item, index) in currentTaskResult.edit_history"
              :key="index"
              :timestamp="formatDateTime(item.timestamp)"
              placement="top"
            >
              <el-card shadow="never">
                <div class="history-item">
                  <el-tag size="small">{{ item.operation?.type || 'unknown' }}</el-tag>
                  <span class="history-desc">{{ item.operation?.description || '-' }}</span>
                </div>
              </el-card>
            </el-timeline-item>
          </el-timeline>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, Download } from '@element-plus/icons-vue'
import { taskApi, imageApi } from '@/api'

const loading = ref(false)
const tasks = ref([])
const filterStatus = ref(null)
const showResultDialog = ref(false)
const currentTaskResult = ref(null)

const statusMap = {
  pending: { label: '待处理', tag: 'info' },
  processing: { label: '处理中', tag: 'primary' },
  completed: { label: '已完成', tag: 'success' },
  failed: { label: '失败', tag: 'danger' },
  cancelled: { label: '已取消', tag: 'warning' },
}

function getStatusLabel(status) {
  return statusMap[status]?.label || status
}

function getStatusTagType(status) {
  return statusMap[status]?.tag || 'info'
}

function formatDateTime(dateStr) {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

async function loadTasks() {
  loading.value = true
  try {
    const response = await taskApi.list(filterStatus.value, 50)
    tasks.value = response.data.tasks || []
  } catch (error) {
    ElMessage.error('加载任务列表失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

async function cancelTask(taskId) {
  try {
    await taskApi.cancel(taskId)
    ElMessage.success('任务已取消')
    await loadTasks()
  } catch (error) {
    ElMessage.error('取消任务失败')
  }
}

async function viewResult(taskId) {
  try {
    const response = await taskApi.getResult(taskId)
    currentTaskResult.value = response.data
    showResultDialog.value = true
  } catch (error) {
    ElMessage.error('加载任务结果失败')
  }
}

function downloadResult() {
  if (!currentTaskResult.value?.image_url) return
  
  const link = document.createElement('a')
  link.href = currentTaskResult.value.image_url
  link.download = `result_${currentTaskResult.value.task_id}.png`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
}

onMounted(() => {
  loadTasks()
})
</script>

<style lang="scss" scoped>
.tasks-view {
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
  gap: 8px;
}

.task-id {
  font-family: 'Consolas', monospace;
  font-size: 12px;
  color: #409eff;
}

.instruction-text {
  display: block;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.result-content {
  .result-info {
    margin-bottom: 20px;
  }

  .result-image,
  .result-history {
    h4 {
      margin: 0 0 12px;
      font-size: 14px;
      font-weight: 600;
      color: #303133;
    }

    .image-container {
      min-height: 200px;
      max-height: 400px;
      overflow: auto;
    }

    .image-actions {
      margin-top: 12px;
    }
  }

  .history-item {
    display: flex;
    align-items: center;
    gap: 12px;

    .history-desc {
      font-size: 13px;
      color: #606266;
    }
  }
}
</style>
