<template>
  <div id="app" class="app-container">
    <header class="app-header">
      <div class="header-left">
        <h1 class="app-title">
          <el-icon :size="28" color="#409eff"><MagicStick /></el-icon>
          <span>智能图像编辑系统</span>
        </h1>
        <p class="app-subtitle">Interactive Image Editor with AI</p>
      </div>
      <div class="header-right">
        <el-button type="primary" link @click="showSettings = true">
          <el-icon><Setting /></el-icon>
          设置
        </el-button>
      </div>
    </header>

    <main class="app-main">
      <router-view />
    </main>

    <footer class="app-footer">
      <p>基于深度学习与语言模型的交互式图像编辑系统</p>
    </footer>

    <el-drawer
      v-model="showSettings"
      title="系统设置"
      direction="rtl"
      size="400px"
    >
      <settings-panel />
    </el-drawer>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { MagicStick, Setting } from '@element-plus/icons-vue'
import SettingsPanel from '@/components/SettingsPanel.vue'

const showSettings = ref(false)
</script>

<style lang="scss" scoped>
.app-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8ec 100%);
}

.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 32px;
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid #e4e7ed;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);

  .header-left {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .app-title {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 0;
    font-size: 24px;
    font-weight: 600;
    color: #303133;
  }

  .app-subtitle {
    margin: 0;
    font-size: 13px;
    color: #909399;
  }

  .header-right {
    display: flex;
    align-items: center;
    gap: 12px;
  }
}

.app-main {
  flex: 1;
  padding: 24px;
  max-width: 1600px;
  width: 100%;
  margin: 0 auto;
  box-sizing: border-box;
}

.app-footer {
  padding: 16px;
  text-align: center;
  background: rgba(255, 255, 255, 0.8);
  border-top: 1px solid #e4e7ed;

  p {
    margin: 0;
    font-size: 13px;
    color: #909399;
  }
}
</style>
