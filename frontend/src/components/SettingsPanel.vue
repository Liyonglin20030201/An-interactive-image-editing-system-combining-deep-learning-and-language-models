<template>
  <div class="settings-panel">
    <el-form label-position="top">
      <el-divider content-position="left">API 设置</el-divider>

      <el-form-item label="OpenAI API Key">
        <el-input
          v-model="settings.openaiApiKey"
          type="password"
          placeholder="sk-..."
          show-password
        />
        <div class="form-hint">
          用于大语言模型指令解析，可在
          <a href="https://platform.openai.com/api-keys" target="_blank">OpenAI 控制台</a>
          获取
        </div>
      </el-form-item>

      <el-form-item label="OpenAI 模型">
        <el-select v-model="settings.openaiModel" style="width: 100%">
          <el-option label="GPT-4 Turbo" value="gpt-4-turbo-preview" />
          <el-option label="GPT-4" value="gpt-4" />
          <el-option label="GPT-3.5 Turbo" value="gpt-3.5-turbo" />
        </el-select>
      </el-form-item>

      <el-form-item label="Hugging Face Token">
        <el-input
          v-model="settings.hfToken"
          type="password"
          placeholder="hf_..."
          show-password
        />
        <div class="form-hint">
          可选，用于访问 Hugging Face 上的受限模型
        </div>
      </el-form-item>

      <el-divider content-position="left">模型设置</el-divider>

      <el-form-item label="扩散模型">
        <el-select v-model="settings.diffusionModel" style="width: 100%">
          <el-option label="Stable Diffusion XL Base 1.0" value="stabilityai/stable-diffusion-xl-base-1.0" />
          <el-option label="Stable Diffusion XL Turbo" value="stabilityai/sdxl-turbo" />
          <el-option label="Stable Diffusion 2.1" value="stabilityai/stable-diffusion-2-1" />
          <el-option label="Stable Diffusion 1.5" value="runwayml/stable-diffusion-v1-5" />
        </el-select>
      </el-form-item>

      <el-form-item label="GAN 超分模型">
        <el-select v-model="settings.ganModel" style="width: 100%">
          <el-option label="RealESRGAN x4plus (通用)" value="RealESRGAN_x4plus" />
          <el-option label="RealESRGAN x4plus Anime (动漫)" value="RealESRGAN_x4plus_anime_6B" />
        </el-select>
      </el-form-item>

      <el-form-item label="计算设备">
        <el-radio-group v-model="settings.device">
          <el-radio value="cuda">CUDA (GPU)</el-radio>
          <el-radio value="cpu">CPU</el-radio>
        </el-radio-group>
        <div class="form-hint">
          CUDA 需要 NVIDIA 显卡和正确配置的驱动
        </div>
      </el-form-item>

      <el-divider content-position="left">默认编辑参数</el-divider>

      <el-form-item label="默认编辑强度">
        <el-slider
          v-model="settings.defaultStrength"
          :min="0"
          :max="1"
          :step="0.05"
          show-input
        />
      </el-form-item>

      <el-form-item label="默认引导强度">
        <el-slider
          v-model="settings.defaultGuidanceScale"
          :min="1"
          :max="20"
          :step="0.5"
          show-input
        />
      </el-form-item>

      <el-divider />

      <div class="settings-actions">
        <el-button @click="resetSettings">重置默认值</el-button>
        <el-button type="primary" @click="saveSettings">保存设置</el-button>
      </div>
    </el-form>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'

const defaultSettings = {
  openaiApiKey: '',
  openaiModel: 'gpt-4-turbo-preview',
  hfToken: '',
  diffusionModel: 'stabilityai/stable-diffusion-xl-base-1.0',
  ganModel: 'RealESRGAN_x4plus',
  device: 'cuda',
  defaultStrength: 0.75,
  defaultGuidanceScale: 7.5,
}

const settings = ref({ ...defaultSettings })

function loadSettings() {
  const saved = localStorage.getItem('image_editor_settings')
  if (saved) {
    try {
      const parsed = JSON.parse(saved)
      settings.value = { ...defaultSettings, ...parsed }
    } catch (e) {
      console.error('Failed to load settings:', e)
    }
  }
}

function saveSettings() {
  localStorage.setItem('image_editor_settings', JSON.stringify(settings.value))
  ElMessage.success('设置已保存')
}

function resetSettings() {
  settings.value = { ...defaultSettings }
  localStorage.removeItem('image_editor_settings')
  ElMessage.info('已重置为默认设置')
}

onMounted(() => {
  loadSettings()
})
</script>

<style lang="scss" scoped>
.settings-panel {
  width: 100%;

  .form-hint {
    margin-top: 6px;
    font-size: 12px;
    color: #909399;
    line-height: 1.6;

    a {
      color: #409eff;
      text-decoration: none;

      &:hover {
        text-decoration: underline;
      }
    }
  }

  .settings-actions {
    display: flex;
    justify-content: flex-end;
    gap: 12px;
    margin-top: 24px;
  }
}
</style>
