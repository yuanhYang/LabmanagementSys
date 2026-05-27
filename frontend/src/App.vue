<template>
  <div id="app">
    <!-- 仅认证路由使用 auth-page 过渡，避免管理端整页闪动 -->
    <RouterView v-slot="{ Component, route }">
      <template v-if="route.meta.transition === 'auth'">
        <Transition name="auth-page" mode="out-in">
          <component :is="Component" :key="route.path" />
        </Transition>
      </template>
      <component v-else :is="Component" :key="route.fullPath" />
    </RouterView>
  </div>
</template>

<script setup lang="ts">
import { RouterView } from 'vue-router'
</script>

<style>
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

html,
body {
  height: 100%;
  width: 100%;
  margin: 0;
  padding: 0;
  overflow-x: hidden;
  overflow-y: auto;
  font-family:
    'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', '微软雅黑',
    Arial, sans-serif;
  background-color: #f5f5f5;
}

#app {
  min-height: 100vh;
  width: 100%;
  margin: 0;
  padding: 0;
  overflow-x: hidden;
  overflow-y: auto;
}

/* 确保所有容器填满屏幕 */
.el-container {
  min-height: 100vh !important;
  width: 100% !important;
  margin: 0 !important;
  padding: 0 !important;
}

.el-aside {
  height: 100vh !important;
  flex-shrink: 0;
}

.el-main {
  min-height: 0 !important;
  overflow: auto;
  flex: 1;
  padding: 0 !important;
}

.el-header {
  flex-shrink: 0;
  width: 100%;
}

/* 强制填满屏幕的样式 */
.el-container.is-vertical {
  height: 100vh !important;
}

.el-container.is-horizontal {
  height: 100vh !important;
  width: 100% !important;
}

/* 滚动条样式优化 */
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}

/* 响应式设计 - 支持移动端 */
html,
body {
  overflow-x: hidden;
}

#app {
  overflow-x: hidden;
}

/* 平板设备适配 */
@media (max-width: 1024px) {
  html,
  body {
    overflow-x: hidden;
  }

  #app {
    overflow-x: hidden;
  }
}

/* 手机设备适配 */
@media (max-width: 768px) {
  html,
  body {
    overflow-x: hidden;
  }

  #app {
    overflow-x: hidden;
  }

  .el-container {
    flex-direction: column;
  }

  .el-aside {
    width: 100% !important;
    height: auto !important;
  }

  .el-main {
    height: auto !important;
    min-height: calc(100vh - 60px);
    overflow-y: auto;
  }
}

/* 小屏手机适配 */
@media (max-width: 480px) {
  html,
  body {
    font-size: 14px;
  }

  .el-main {
    padding: 8px !important;
  }
}
</style>
