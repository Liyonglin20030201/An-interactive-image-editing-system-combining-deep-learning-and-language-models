<template>
  <div class="gallery-view">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="card-title">图像库</span>
          <div class="header-actions">
            <el-upload
              :auto-upload="false"
              :show-file-list="false"
              :on-change="handleUpload"
              accept="image/*"
              multiple
            >
              <el-button type="primary" :icon="Upload">上传图片</el-button>
            </el-upload>
          </div>
        </div>
      </template>

      <el-empty v-if="images.length === 0 && !loading" description="暂无图片">
        <el-upload
          :auto-upload="false"
          :show-file-list="false"
          :on-change="handleUpload"
          accept="image/*"
          multiple
        >
          <el-button type="primary" :icon="Upload">上传图片</el-button>
        </el-upload>
      </el-empty>

      <div v-else class="gallery-grid">
        <div
          v-for="image in images"
          :key="image.id"
          class="gallery-item"
          @click="viewImage(image)"
        >
          <div class="image-wrapper">
            <el-skeleton :loading="image.loading" animated>
              <template #default>
                <img :src="image.thumbnailUrl || image.url" :alt="image.name" />
              </template>
            </el-skeleton>
          </div>
          <div class="image-info">
            <span class="image-name">{{ image.name }}</span>
            <div class="image-meta">
              <span v-if="image.width && image.height">{{ image.width }}x{{ image.height }}</span>
              <span v-if="image.size">{{ formatFileSize(image.size) }}</span>
            </div>
          </div>
          <div class="image-actions">
            <el-button type="primary" link size="small" @click.stop="useInEditor(image)">
              在编辑器中打开
            </el-button>
            <el-button type="danger" link size="small" @click.stop="deleteImage(image)">
              删除
            </el-button>
          </div>
        </div>
      </div>
    </el-card>

    <el-dialog
      v-model="showViewer"
      title="图片预览"
      width="80%"
      :close-on-click-modal="false"
    >
      <div class="viewer-content" v-if="currentImage">
        <div class="viewer-image">
          <img :src="currentImage.url" :alt="currentImage.name" />
        </div>
        <el-descriptions :column="3" border size="small" style="margin-top: 16px">
          <el-descriptions-item label="文件名">{{ currentImage.name }}</el-descriptions-item>
          <el-descriptions-item label="尺寸">
            {{ currentImage.width && currentImage.height ? `${currentImage.width}x${currentImage.height}` : '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="大小">
            {{ currentImage.size ? formatFileSize(currentImage.size) : '-' }}
          </el-descriptions-item>
        </el-descriptions>
      </div>
      <template #footer>
        <el-button @click="showViewer = false">关闭</el-button>
        <el-button type="primary" @click="useInEditor(currentImage)">在编辑器中打开</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Upload } from '@element-plus/icons-vue'
import { imageApi } from '@/api'
import { useEditorStore } from '@/stores/editor'

const router = useRouter()
const editor = useEditorStore()

const loading = ref(false)
const images = ref([])
const showViewer = ref(false)
const currentImage = ref(null)

function formatFileSize(bytes) {
  if (!bytes || bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

async function handleUpload(file) {
  loading.value = true
  try {
    const response = await imageApi.upload(file.raw)
    const imageInfo = response.data
    
    const newImage = {
      id: imageInfo.image_id,
      name: imageInfo.filename || file.name,
      url: imageApi.getImageUrl(imageInfo.image_id),
      thumbnailUrl: imageApi.getImageUrl(imageInfo.image_id, true),
      width: imageInfo.width,
      height: imageInfo.height,
      size: imageInfo.size,
      created_at: imageInfo.created_at,
      loading: false,
    }
    
    images.value.unshift(newImage)
    ElMessage.success('图片上传成功')
  } catch (error) {
    ElMessage.error('图片上传失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

function viewImage(image) {
  currentImage.value = image
  showViewer.value = true
}

async function useInEditor(image) {
  try {
    editor.clearAll()
    
    const imageData = {
      image_id: image.id,
      filename: image.name,
      url: image.url,
      thumbnailUrl: image.thumbnailUrl,
      width: image.width,
      height: image.height,
    }
    
    editor.originalImage.value = imageData
    editor.originalImageId.value = image.id
    editor.currentImage.value = { ...imageData }
    editor.currentImageId.value = image.id
    editor.editHistory.value = [{ ...imageData }]
    editor.historyIndex.value = 0
    
    router.push('/')
    ElMessage.success('已加载到编辑器')
  } catch (error) {
    ElMessage.error('加载失败')
  }
}

async function deleteImage(image) {
  try {
    await ElMessageBox.confirm('确定要删除这张图片吗？', '确认删除', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    
    await imageApi.delete(image.id)
    images.value = images.value.filter(img => img.id !== image.id)
    ElMessage.success('图片已删除')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}
</script>

<style lang="scss" scoped>
.gallery-view {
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

.gallery-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 20px;
}

.gallery-item {
  background: #fff;
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid #e4e7ed;
  transition: all 0.3s;
  cursor: pointer;

  &:hover {
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
    transform: translateY(-2px);
  }

  .image-wrapper {
    width: 100%;
    height: 200px;
    overflow: hidden;
    background: repeating-conic-gradient(#f0f0f0 0% 25%, #fff 0% 50%) 50% / 20px 20px;
    display: flex;
    align-items: center;
    justify-content: center;

    img {
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
    }
  }

  .image-info {
    padding: 12px;
    border-bottom: 1px solid #ebeef5;

    .image-name {
      display: block;
      font-size: 14px;
      font-weight: 500;
      color: #303133;
      margin-bottom: 4px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .image-meta {
      display: flex;
      gap: 12px;
      font-size: 12px;
      color: #909399;
    }
  }

  .image-actions {
    display: flex;
    justify-content: space-between;
    padding: 8px 12px;
  }
}

.viewer-content {
  .viewer-image {
    width: 100%;
    min-height: 300px;
    max-height: 500px;
    display: flex;
    justify-content: center;
    align-items: center;
    overflow: auto;
    background: repeating-conic-gradient(#f0f0f0 0% 25%, #fff 0% 50%) 50% / 20px 20px;
    border-radius: 8px;

    img {
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
    }
  }
}
</style>
