<template>
  <div class="auth-layout" :class="{ 'auth-layout--compact': !isLgUp }">
    <!-- 桌面：左品牌区；移动端：顶部窄条 -->
    <aside class="auth-brand" aria-hidden="false">
      <div class="auth-brand__glow auth-brand__glow--a" />
      <div class="auth-brand__glow auth-brand__glow--b" />
      <div class="auth-brand__grid" />

      <div class="auth-brand__inner">
        <div class="auth-brand__mark">
          <span class="auth-brand__mark-icon">
            <el-icon :size="28"><Monitor /></el-icon>
          </span>
        </div>
        <h1 class="auth-brand__title">{{ systemTitle }}</h1>
        <p class="auth-brand__slogan">{{ slogan }}</p>
        <ul class="auth-brand__bullets" v-if="isLgUp">
          <li>设备借用与实验流程一站式管理</li>
          <li>角色权限与审计清晰可追踪</li>
        </ul>
      </div>
    </aside>

    <main class="auth-main">
      <div class="auth-main__inner">
        <div
          class="auth-card auth-animate-in"
          :class="{ 'auth-card--narrow': narrowCard, 'auth-card--wide': wideCard }"
        >
          <slot />
        </div>
        <p v-if="showFooter" class="auth-footer-note">© {{ year }} 实验室设备管理系统</p>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useMediaQuery } from '@vueuse/core'
import { Monitor } from '@element-plus/icons-vue'

withDefaults(
  defineProps<{
    /** 整页主标题（左侧品牌区） */
    systemTitle?: string
    slogan?: string
    /** 表单卡片是否使用较窄宽度（登录页建议 true） */
    narrowCard?: boolean
    /** 注册等多列表单使用较宽卡片 */
    wideCard?: boolean
    showFooter?: boolean
  }>(),
  {
    systemTitle: '实验室设备管理系统',
    slogan: '安全、高效、可追溯的实验设备与会话服务',
    narrowCard: false,
    wideCard: false,
    showFooter: true,
  },
)

/** 与计划一致：≥992px 显示完整分栏 */
const isLgUp = useMediaQuery('(min-width: 992px)')

const year = computed(() => new Date().getFullYear())
</script>

<style scoped>
.auth-layout {
  min-height: 100vh;
  min-height: 100dvh;
  width: 100%;
  display: flex;
  flex-direction: row;
  align-items: stretch;
  background: #f1f5f9;
  overflow: hidden;
}

.auth-layout--compact {
  flex-direction: column;
  overflow-x: hidden;
  overflow-y: auto;
}

/* —— 品牌区 —— */
.auth-brand {
  position: relative;
  flex: 0 0 40%;
  max-width: 520px;
  min-height: 100vh;
  min-height: 100dvh;
  background: var(--auth-brand-bg);
  color: #e2e8f0;
  overflow: hidden;
}

.auth-layout--compact .auth-brand {
  flex: none;
  max-width: none;
  min-height: auto;
  width: 100%;
  padding: 20px 20px 18px;
}

.auth-brand__grid {
  position: absolute;
  inset: 0;
  opacity: 0.12;
  background-image:
    linear-gradient(rgba(255, 255, 255, 0.07) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.07) 1px, transparent 1px);
  background-size: 48px 48px;
  pointer-events: none;
}

.auth-brand__glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.35;
  animation: auth-brand-float 14s ease-in-out infinite;
  pointer-events: none;
}

.auth-brand__glow--a {
  width: 280px;
  height: 280px;
  top: 10%;
  left: 15%;
  background: #3b82f6;
}

.auth-brand__glow--b {
  width: 320px;
  height: 320px;
  bottom: 12%;
  right: 5%;
  background: #8b5cf6;
  animation-delay: -6s;
}

@keyframes auth-brand-float {
  0%,
  100% {
    transform: translate(0, 0) scale(1);
  }
  50% {
    transform: translate(12px, -10px) scale(1.05);
  }
}

.auth-brand__inner {
  position: relative;
  z-index: 1;
  padding: 48px 40px 40px;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  box-sizing: border-box;
}

.auth-layout--compact .auth-brand__inner {
  padding: 0;
  height: auto;
  justify-content: flex-start;
}

.auth-brand__mark {
  margin-bottom: 20px;
}

.auth-layout--compact .auth-brand__mark {
  display: none;
}

.auth-brand__mark-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 52px;
  height: 52px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.18);
  color: #fff;
}

.auth-brand__title {
  margin: 0 0 12px;
  font-size: 28px;
  font-weight: 700;
  letter-spacing: 0.02em;
  line-height: 1.25;
  color: #f8fafc;
}

.auth-layout--compact .auth-brand__title {
  font-size: 20px;
  margin-bottom: 6px;
}

.auth-brand__slogan {
  margin: 0;
  font-size: 15px;
  line-height: 1.6;
  color: rgba(226, 232, 240, 0.88);
  max-width: 360px;
}

.auth-layout--compact .auth-brand__slogan {
  font-size: 13px;
  max-width: none;
}

.auth-brand__bullets {
  margin: 32px 0 0;
  padding-left: 1.1em;
  font-size: 14px;
  line-height: 1.85;
  color: rgba(226, 232, 240, 0.78);
}

.auth-brand__bullets li {
  margin-bottom: 6px;
}

/* —— 表单主区 —— */
.auth-main {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 32px 24px;
  box-sizing: border-box;
}

.auth-layout--compact .auth-main {
  padding: 16px 16px 28px;
  align-items: flex-start;
}

.auth-main__inner {
  width: 100%;
  max-width: 920px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  box-sizing: border-box;
}

.auth-card {
  width: 100%;
  max-width: 440px;
  padding: 40px 36px 36px;
  border-radius: var(--auth-radius-xl);
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid rgba(226, 232, 240, 0.9);
  box-shadow: var(--auth-shadow-card);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  box-sizing: border-box;
}

.auth-card--narrow {
  max-width: 400px;
}

/* 注册等多字段表单：加宽卡片，仍保持单栏内滚动 */
.auth-card--wide {
  max-width: 720px;
}

.auth-layout--compact .auth-card {
  padding: 28px 22px 24px;
  border-radius: var(--auth-radius-lg);
}

.auth-footer-note {
  margin: 0;
  font-size: 12px;
  color: var(--auth-text-muted);
  text-align: center;
}

@media (max-width: 991px) {
  .auth-card {
    max-width: 100%;
  }
}
</style>
