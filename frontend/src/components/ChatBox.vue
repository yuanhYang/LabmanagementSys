<template>
  <div class="chatbox-root">
    <div v-if="!open" class="chatbox-fab" @click="open = true" aria-label="打开 AI 助手">
      <el-icon><ChatDotRound /></el-icon>
      <span class="chatbox-fab-text">AI</span>
    </div>

    <div v-else class="chatbox-overlay" :class="{ float: uiMode === 'float' }" @click.self="uiMode === 'dock' && (open = false)">
      <div
        ref="panelRef"
        class="chatbox-panel"
        :class="{ mobile: isMobile, float: uiMode === 'float' }"
        :style="panelStyle"
        @pointerdown="onPanelPointerDown"
        role="dialog"
        aria-label="AI 助手"
      >
        <!-- 四边/四角缩放热区（不可见）：像桌面窗口一样缩放，同时不显示右下角标识 -->
        <template v-if="!isMobile && uiMode === 'float'">
          <div class="chatbox-resize-zone z-n" data-no-drag="true" @pointerdown.stop.prevent="onResizeStart($event, 'n')" />
          <div class="chatbox-resize-zone z-s" data-no-drag="true" @pointerdown.stop.prevent="onResizeStart($event, 's')" />
          <div class="chatbox-resize-zone z-e" data-no-drag="true" @pointerdown.stop.prevent="onResizeStart($event, 'e')" />
          <div class="chatbox-resize-zone z-w" data-no-drag="true" @pointerdown.stop.prevent="onResizeStart($event, 'w')" />
          <div class="chatbox-resize-zone z-ne" data-no-drag="true" @pointerdown.stop.prevent="onResizeStart($event, 'ne')" />
          <div class="chatbox-resize-zone z-nw" data-no-drag="true" @pointerdown.stop.prevent="onResizeStart($event, 'nw')" />
          <div class="chatbox-resize-zone z-se" data-no-drag="true" @pointerdown.stop.prevent="onResizeStart($event, 'se')" />
          <div class="chatbox-resize-zone z-sw" data-no-drag="true" @pointerdown.stop.prevent="onResizeStart($event, 'sw')" />
        </template>
        <div class="chatbox-header">
          <!-- 第一行：标题 + 操作，避免与「运行中」挤在同一行导致布局错乱 -->
          <div class="chatbox-header-row" :class="{ 'chatbox-header-row--mobile': isMobile }">
            <el-button
              v-if="isMobile"
              class="chatbox-back-btn"
              circle
              text
              type="primary"
              aria-label="关闭助手"
              @click="open = false"
            >
              <el-icon><ArrowLeft /></el-icon>
            </el-button>
            <div
              class="chatbox-title chatbox-drag-handle"
              :class="{ disabled: isMobile || uiMode !== 'float' }"
            >
              <span v-if="!isMobile" class="chatbox-title-dot"></span>
              <span>{{ isMobile ? '助手' : 'AI 助手' }}</span>
            </div>
            <div class="chatbox-actions" data-no-drag="true">
              <!-- 桌面：平铺按钮；移动端：收到「更多」里，与设备管理页顶栏风格一致、避免挤爆一行 -->
              <template v-if="!isMobile">
                <el-button size="small" text @click="toggleUiMode">{{ uiMode === 'dock' ? '浮动' : '停靠' }}</el-button>
                <el-button size="small" text :disabled="sending" @click="retryLast">重试</el-button>
                <el-button size="small" text :disabled="sending" @click="clearMessages">清空</el-button>
                <el-button size="small" text @click="open = false">关闭</el-button>
              </template>
              <template v-else>
                <el-dropdown trigger="click" @command="onMobileHeaderCommand">
                  <el-button size="small" type="primary" text class="chatbox-more-btn" aria-label="更多操作">
                    <el-icon><MoreFilled /></el-icon>
                  </el-button>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item command="retry" :disabled="sending">重试</el-dropdown-item>
                      <el-dropdown-item command="clear" :disabled="sending">清空对话</el-dropdown-item>
                      <el-dropdown-item command="close" divided>关闭</el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </template>
            </div>
          </div>
          <div v-if="runtimeHint" class="chatbox-runtime">{{ runtimeHint }}</div>
        </div>

        <div ref="scrollRef" class="chatbox-messages">
          <div v-for="m in messages" :key="m.id" class="chatbox-msg" :class="m.role">
            <div class="chatbox-bubble">
              <template v-if="m.kind === 'text'">
                <!-- 助手：先展示「计划/工具」结构化区（plan SSE 一到即可见），再展示正文流式区 -->
                <template v-if="m.role === 'assistant'">
                  <!-- 移动端：执行过程收入折叠面板，接近主流 App「思考/工具」不占主阅读区 -->
                  <details
                    v-if="isMobile && assistantHasAgentProcess(m)"
                    class="chatbox-mobile-process"
                  >
                    <summary class="chatbox-mobile-process-summary">执行过程</summary>
                    <div class="chatbox-mobile-process-body">
                      <div v-if="m.meta?.agentPlanOverview" class="chatbox-agent-plan-overview">
                        <div class="chatbox-agent-plan-overview-title">执行计划</div>
                        <pre class="chatbox-agent-plan-overview-body">{{ m.meta.agentPlanOverview }}</pre>
                      </div>
                      <div v-if="m.meta?.agentTimeline?.length" class="chatbox-agent-timeline">
                        <div
                          v-for="step in m.meta.agentTimeline"
                          :key="step.id"
                          class="chatbox-agent-step"
                          :data-kind="step.kind"
                        >
                          <div class="chatbox-agent-step-head">
                            <span class="chatbox-agent-step-dot" />
                            <span class="chatbox-agent-step-title">{{ step.title }}</span>
                          </div>
                          <div class="chatbox-agent-step-body">{{ step.body }}</div>
                        </div>
                      </div>
                    </div>
                  </details>
                  <template v-else>
                    <div v-if="m.meta?.agentPlanOverview" class="chatbox-agent-plan-overview">
                      <div class="chatbox-agent-plan-overview-title">执行计划</div>
                      <pre class="chatbox-agent-plan-overview-body">{{ m.meta.agentPlanOverview }}</pre>
                    </div>
                    <div v-if="m.meta?.agentTimeline?.length" class="chatbox-agent-timeline">
                      <div
                        v-for="step in m.meta.agentTimeline"
                        :key="step.id"
                        class="chatbox-agent-step"
                        :data-kind="step.kind"
                      >
                        <div class="chatbox-agent-step-head">
                          <span class="chatbox-agent-step-dot" />
                          <span class="chatbox-agent-step-title">{{ step.title }}</span>
                        </div>
                        <div class="chatbox-agent-step-body">{{ step.body }}</div>
                      </div>
                    </div>
                  </template>
                </template>
                <!--
                  与后端顺序一致：先发 plan/tool 事件（时间线逐步追加），最后阶段才发 token。
                  在收到首段 token 前：仅时间线 +「正在生成回答」占位，避免计划与正文同时出现。
                  首段 token 到达后：正文区改为纯文本流式；流结束后再 assistantMdReady=true 切 Markdown+KaTeX。
                -->
                <div v-if="m.role === 'assistant'" class="chatbox-text-wrap">
                  <template v-if="m.assistantBodyHiddenUntilDone">
                    <div class="chatbox-text chatbox-stream-plain chatbox-body-pending">
                      <span>正在生成回答…</span
                      ><span v-if="assistantShowCaret(m)" class="chatbox-typewriter-caret" aria-hidden="true" />
                    </div>
                  </template>
                  <template v-else>
                    <div v-if="assistantUsePlainLayer(m)" class="chatbox-text chatbox-stream-plain">
                      <span v-text="m.content"></span
                      ><span v-if="assistantShowCaret(m)" class="chatbox-typewriter-caret" aria-hidden="true" />
                    </div>
                    <div v-else class="chatbox-text chatbox-md" v-html="renderAssistantHtml(m.content)"></div>
                  </template>
                </div>
                <div v-else class="chatbox-text" v-text="m.content"></div>
              </template>
              <template v-else>
                <div class="chatbox-card">
                  <div class="chatbox-card-header">
                    <div class="chatbox-card-title">结构化信息</div>
                  </div>
                  <div class="chatbox-card-body">
                    <pre class="chatbox-pre">{{ m.content }}</pre>
                  </div>
                </div>
              </template>
            </div>
          </div>

          <div v-if="connecting" class="chatbox-status">连接中...</div>
          <div v-if="sendError" class="chatbox-error">{{ sendError }}</div>
        </div>

        <div class="chatbox-input" :class="{ 'chatbox-input--mobile': isMobile }" data-no-drag="true">
          <div class="chatbox-input-inner">
            <el-input
              v-model="input"
              type="textarea"
              :autosize="{ minRows: isMobile ? 1 : 2, maxRows: isMobile ? 5 : 4 }"
              :placeholder="isMobile ? '发消息…' : '输入消息后回车发送，Shift+Enter 换行'"
              :disabled="sending"
              @keydown="onKeydown"
            />
            <div class="chatbox-input-actions" data-no-drag="true">
              <el-button v-if="sending && !isMobile" :disabled="!sending" @click="stopCurrent">停止</el-button>
              <el-button
                v-if="sending && isMobile"
                size="small"
                text
                class="chatbox-stop-mob"
                @click="stopCurrent"
              >
                停止
              </el-button>
              <el-button
                type="primary"
                :loading="sending"
                :disabled="!canSend"
                :circle="isMobile"
                class="chatbox-send-btn"
                @click="send"
              >
                <span v-if="!isMobile">发送</span>
                <el-icon v-else><Promotion /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
        <div
          v-if="uiMode === 'float' && !isMobile"
          class="chatbox-resize-handle"
          data-no-drag="true"
          @pointerdown.stop.prevent="onResizeStart($event, 'se')"
          @pointermove="onResizeHandleMove"
          @pointerup="onResizeEnd"
          aria-label="调整窗口大小"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onUnmounted, onMounted, ref, watch } from 'vue'
import type { CSSProperties } from 'vue'
import { ElMessage } from 'element-plus'
import { ArrowLeft, ChatDotRound, MoreFilled, Promotion } from '@element-plus/icons-vue'
import { TokenManager } from '../utils/auth'
import MarkdownIt from 'markdown-it'
import markdownItKatex from 'markdown-it-katex'
import DOMPurify from 'dompurify'
import 'katex/dist/katex.min.css'

type MsgRole = 'user' | 'assistant'

type MsgKind = 'text' | 'json' | 'plan' | 'tool_call' | 'tool_result'

interface PlanStep {
  type: 'tool' | 'respond'
  name?: string
  reason: string
}

interface PlanData {
  goal: string
  steps: PlanStep[]
}

/** 与 Cursor 类似：Agent 执行过程按时间线逐步追加，不覆盖整块 */
interface AgentTimelineStep {
  id: string
  kind: 'plan' | 'tool' | 'result'
  title: string
  body: string
}

interface ChatMsg {
  id: string
  role: MsgRole
  kind: MsgKind
  content: string
  collapsed?: boolean
  plan?: PlanData
  tool?: {
    tool: string
    ok?: boolean
    argumentsText?: string
    payloadText?: string
  }
  meta?: {
    /** SSE 过程：计划/工具/工具返回逐步追加 */
    agentTimeline?: AgentTimelineStep[]
    /**
     * 后端每次 plan 事件给出的完整结构化计划（目标 + 各步工具/收尾），
     * 与「按新增工具名单条追加」分离，避免只见碎片不见全貌。
     */
    agentPlanOverview?: string
  }
  /**
   * 助手回复：false=流式阶段按 SSE token 原样追加纯文本；true=结束后 Markdown+KaTeX。
   * undefined 表示欢迎语等非 SSE 气泡，直接 Markdown。
   */
  assistantMdReady?: boolean
  /**
   * true：本轮 SSE 正文中先不渲染到界面（避免与「时间线逐步出现」抢视觉），仅在流结束后再展示 Markdown。
   * undefined/false：欢迎语等立即按 Markdown 展示。
   */
  assistantBodyHiddenUntilDone?: boolean
}

const open = ref(false)
const input = ref('')
const sending = ref(false)
const connecting = ref(false)
const sendError = ref<string | null>(null)
const messages = ref<ChatMsg[]>([])
const scrollRef = ref<HTMLElement | null>(null)
const greeted = ref(false)
const lastUserMessage = ref<string | null>(null)
const isMobile = ref(false)
const runtimeHint = ref<string>('')
/** 当前这一轮 SSE 正在流式输出的助手文本气泡 id（不依赖「最后一条消息」判断，避免与 json 气泡等错位） */
const streamingAssistantId = ref<string | null>(null)
const panelRef = ref<HTMLElement | null>(null)
/** 浮动模式下同步 CSS resize 手柄改变后的宽高到 floatW/floatH，避免与内联 style 打架 */
let panelResizeObserver: ResizeObserver | null = null

type UiMode = 'dock' | 'float'
const uiMode = ref<UiMode>('dock')
const floatX = ref<number>(0)
const floatY = ref<number>(0)
// 浮动面板默认更大，避免标题/操作挤压换行
const floatW = ref<number>(560)
const floatH = ref<number>(640)

const LS_MODE = 'chatbox_ui_mode'
const LS_RECT = 'chatbox_ui_rect'

const md = new MarkdownIt({
  html: false,
  linkify: true,
  breaks: true,
})
md.use(markdownItKatex)

/**
 * 模型常把列表写成「-设备」无空格，markdown-it 无法识别为 ul。
 * 须把「-」后整段正文一并保留，禁止只插入一个字符（旧实现曾把「-联想ThinkPad」错切成「- 联」）。
 */
const normalizeAssistantMarkdown = (src: string): string => {
  const lines = (src || '').split('\n')
  const out: string[] = []
  let inFence = false
  for (const line of lines) {
    const fence = line.trimStart().startsWith('```')
    if (fence) inFence = !inFence
    if (!inFence) {
      // 勿动 Markdown 水平线 ---，否则会被误当成「-」列表修正
      if (/^\s*-{3,}\s*$/.test(line)) {
        out.push(line)
        continue
      }
      // 「-联想…」→「- 联想…」；已是「- 」的行不匹配（- 后是空格，\S 要求非空白）
      let s = line.replace(/^(\s*)-(\S.*)$/, (_m, sp: string, rest: string) => `${sp}- ${rest}`)
      // 「1.文字」→「1. 文字」（避免误伤 1.0.4 这类：点后须跟非数字非点）
      s = s.replace(/^(\s*)(\d+)\.([^\s\d.])/g, '$1$2. $3')
      out.push(s)
    } else {
      out.push(line)
    }
  }
  return out.join('\n')
}

/**
 * 模型常见漏写：首行「- xxx」后，后续并列行裸写（如 Dell台式机）。在列表上下文中为续行补「- 」。
 * 采用启发式，避免把「此外，…」等总结段误标为列表（见 isClosingContinuationBreaker）。
 */
const repairMarkdownListContinuations = (src: string): string => {
  const lines = (src || '').split('\n')
  const out: string[] = []
  let inFence = false
  let afterBullet = false
  let blankRun = 0

  /** 已是列表行：含「- 」「-联想」或「1. 」等 */
  const isExplicitListLine = (t: string) =>
    /^\s*[-*]\s/.test(t) || /^\s*-\S/.test(t) || /^\s*\d+\.\s/.test(t) || /^\s*\d+\.\S/.test(t)

  /** 总结/引导句：后续不再自动补列表符号 */
  const isClosingContinuationBreaker = (t: string) => {
    const s = t.trim()
    return (
      /^(此外|如需|若需|以上|总结|温馨提示|注意[:：]|提示[:：])/.test(s) ||
      /^说明[:：]/.test(s) ||
      /^以下是/.test(s) ||
      /^列表如下[:：]?/.test(s)
    )
  }

  for (let i = 0; i < lines.length; i++) {
    // noUncheckedIndexedAccess：数组下标访问可能为 undefined，显式跳过以消除 TS 报错
    const line = lines[i]
    if (line === undefined) continue
    const fence = line.trimStart().startsWith('```')
    if (fence) {
      inFence = !inFence
      afterBullet = false
      blankRun = 0
      out.push(line)
      continue
    }
    if (inFence) {
      out.push(line)
      continue
    }

    const trimmed = line.trim()
    if (trimmed === '') {
      blankRun++
      out.push(line)
      if (blankRun >= 2) afterBullet = false
      continue
    }
    blankRun = 0

    if (/^\s*-{3,}\s*$/.test(line)) {
      afterBullet = false
      out.push(line)
      continue
    }

    if (isClosingContinuationBreaker(line)) {
      afterBullet = false
      out.push(line)
      continue
    }

    if (isExplicitListLine(line)) {
      afterBullet = true
      out.push(line)
      continue
    }

    /**
     * 模型常见：仅首行「-xxx」，后续并列行裸写（如 Dell台式机）。在单空行不断列表块的前提下，
     * 将续行统一补成「- 」，再交给 normalizeAssistantMarkdown 修正横杠后空格。
     */
    if (afterBullet && trimmed.length > 0 && !/^#{1,6}\s/.test(trimmed)) {
      const m = line.match(/^(\s*)(.*)$/)
      const indent = m?.[1] ?? ''
      const rest = m?.[2] ?? line
      out.push(`${indent}- ${rest}`)
      continue
    }

    out.push(line)
  }
  return out.join('\n')
}

/**
 * 助手气泡 Markdown 渲染：兼顾流式「打字机」（逐 token 追加）与最终排版。
 * - 对原文 trimEnd，减少 breaks:true 产生的末尾 <br/>
 * - 净化后再去掉尾部空 <p></p>，避免气泡底部多一行空白
 */
const renderAssistantHtml = (text: string) => {
  const cleaned = (text || '').trimEnd()
  const raw = md.render(normalizeAssistantMarkdown(repairMarkdownListContinuations(cleaned)))
  let html = DOMPurify.sanitize(raw)
  html = html.replace(/(?:\s*<p>\s*<\/p>\s*)+$/gi, '')
  html = html.replace(/(?:\s*<br\s*\/?>\s*)+$/gi, '')
  return html.trim()
}

/** 浮动模式下面板定位；显式 CSSProperties，避免 position 被推断成泛 string 导致模板类型报错 */
const panelStyle = computed((): CSSProperties | Record<string, never> => {
  if (isMobile.value) return {}
  if (uiMode.value !== 'float') return {}
  return {
    position: 'fixed',
    left: `${floatX.value}px`,
    top: `${floatY.value}px`,
    width: `${floatW.value}px`,
    height: `${floatH.value}px`,
  }
})

const persistUi = () => {
  try {
    localStorage.setItem(LS_MODE, uiMode.value)
    localStorage.setItem(
      LS_RECT,
      JSON.stringify({ x: floatX.value, y: floatY.value, w: floatW.value, h: floatH.value })
    )
  } catch {
    // ignore
  }
}

/** 兜底：从 DOM 同步面板实际宽高（用于 pointerup 与 ResizeObserver），避免重渲染把尺寸覆盖回旧值 */
const syncFloatSizeFromDom = () => {
  const el = panelRef.value
  if (!el || isMobile.value || uiMode.value !== 'float' || !open.value) return
  const rect = el.getBoundingClientRect()
  const w = Math.round(rect.width)
  const h = Math.round(rect.height)
  if (w < 80 || h < 80) return
  if (Math.abs(w - floatW.value) < 2 && Math.abs(h - floatH.value) < 2) return
  floatW.value = w
  floatH.value = h
  clampFloatRect()
  persistUi()
}

/** 监听浮动面板被用户拖拽缩放后的实际尺寸，写回响应式尺寸并持久化 */
const bindPanelResizeObserver = () => {
  panelResizeObserver?.disconnect()
  panelResizeObserver = null
  void nextTick(() => {
    const el = panelRef.value
    if (!el || isMobile.value || uiMode.value !== 'float' || !open.value) return
    panelResizeObserver = new ResizeObserver(entries => {
      syncFloatSizeFromDom()
    })
    panelResizeObserver.observe(el)
  })
}

const restoreUi = () => {
  try {
    const mode = localStorage.getItem(LS_MODE) as UiMode | null
    if (mode === 'dock' || mode === 'float') uiMode.value = mode
    const raw = localStorage.getItem(LS_RECT)
    if (raw) {
      const obj = JSON.parse(raw) as { x?: number; y?: number; w?: number; h?: number }
      if (typeof obj.x === 'number') floatX.value = obj.x
      if (typeof obj.y === 'number') floatY.value = obj.y
      if (typeof obj.w === 'number') floatW.value = obj.w
      if (typeof obj.h === 'number') floatH.value = obj.h
    }
  } catch {
    // ignore
  }
}

const clampFloatRect = () => {
  const vw = Math.max(window.innerWidth || 0, 320)
  const vh = Math.max(window.innerHeight || 0, 480)
  const minW = 320
  const minH = 420
  floatW.value = Math.min(Math.max(floatW.value, minW), vw)
  floatH.value = Math.min(Math.max(floatH.value, minH), vh)
  floatX.value = Math.min(Math.max(floatX.value, 0), vw - floatW.value)
  floatY.value = Math.min(Math.max(floatY.value, 0), vh - floatH.value)
}

const toggleUiMode = () => {
  if (isMobile.value) return
  uiMode.value = uiMode.value === 'dock' ? 'float' : 'dock'
  if (uiMode.value === 'float') {
    // 默认放在右下角附近
    if (floatW.value < 320) floatW.value = 420
    if (floatH.value < 420) floatH.value = 560
    floatX.value = Math.max(12, (window.innerWidth || 0) - floatW.value - 12)
    floatY.value = Math.max(12, (window.innerHeight || 0) - floatH.value - 12)
    clampFloatRect()
  }
  persistUi()
}

let dragActive = false
let dragOffsetX = 0
let dragOffsetY = 0
let resizeActive = false
let resizeStartX = 0
let resizeStartY = 0
let resizeStartW = 0
let resizeStartH = 0
let resizeStartLeft = 0
let resizeStartTop = 0
let resizeDir: 'n' | 's' | 'e' | 'w' | 'ne' | 'nw' | 'se' | 'sw' = 'se'

const MIN_FLOAT_W = 320
const MIN_FLOAT_H = 420

const onDragStart = (ev: PointerEvent, captureEl?: HTMLElement | null) => {
  if (isMobile.value || uiMode.value !== 'float') return
  const el = panelRef.value
  if (!el) return
  dragActive = true
  try {
    ;(captureEl || el)?.setPointerCapture(ev.pointerId)
  } catch {
    // ignore
  }
  const rect = el.getBoundingClientRect()
  dragOffsetX = ev.clientX - rect.left
  dragOffsetY = ev.clientY - rect.top
  ev.preventDefault()
}

const onPanelPointerDown = (ev: PointerEvent) => {
  if (isMobile.value || uiMode.value !== 'float') return
  if (ev.button !== 0) return
  const target = ev.target as HTMLElement | null
  if (!target) return
  if (target.closest('[data-no-drag="true"]')) return
  onDragStart(ev, panelRef.value)
}

const onDragMove = (ev: PointerEvent) => {
  if (!dragActive || uiMode.value !== 'float' || isMobile.value) return
  floatX.value = ev.clientX - dragOffsetX
  floatY.value = ev.clientY - dragOffsetY
  clampFloatRect()
}

const onDragEnd = () => {
  if (!dragActive) return
  dragActive = false
  persistUi()
}

const onResizeStart = (
  ev: PointerEvent,
  dir: 'n' | 's' | 'e' | 'w' | 'ne' | 'nw' | 'se' | 'sw'
) => {
  if (isMobile.value || uiMode.value !== 'float') return
  if (ev.button !== 0) return
  
  const el = ev.currentTarget as HTMLElement
  if (el && el.setPointerCapture) {
    try {
      el.setPointerCapture(ev.pointerId)
    } catch (e) {
      console.warn('Failed to set pointer capture', e)
    }
  }

  resizeActive = true
  resizeDir = dir
  resizeStartX = ev.clientX
  resizeStartY = ev.clientY
  resizeStartW = floatW.value
  resizeStartH = floatH.value
  resizeStartLeft = floatX.value
  resizeStartTop = floatY.value
  ev.preventDefault()
  ev.stopPropagation()
}

const onResizeHandleMove = (ev: PointerEvent) => {
  if (!resizeActive) return
  onResizeMove(ev)
}

const onResizeMove = (ev: PointerEvent) => {
  if (!resizeActive) return
  const dx = ev.clientX - resizeStartX
  const dy = ev.clientY - resizeStartY

  let nextW = resizeStartW
  let nextH = resizeStartH
  let nextX = resizeStartLeft
  let nextY = resizeStartTop

  // 水平方向
  if (resizeDir.includes('e')) {
    nextW = resizeStartW + dx
  }
  if (resizeDir.includes('w')) {
    nextW = resizeStartW - dx
    nextX = resizeStartLeft + dx
  }

  // 垂直方向
  if (resizeDir.includes('s')) {
    nextH = resizeStartH + dy
  }
  if (resizeDir.includes('n')) {
    nextH = resizeStartH - dy
    nextY = resizeStartTop + dy
  }

  // 最小尺寸：若从左/上缩放，需保持右/下边不动
  const minW = MIN_FLOAT_W
  const minH = MIN_FLOAT_H
  if (nextW < minW) {
    if (resizeDir.includes('w')) nextX -= minW - nextW
    nextW = minW
  }
  if (nextH < minH) {
    if (resizeDir.includes('n')) nextY -= minH - nextH
    nextH = minH
  }

  floatX.value = nextX
  floatY.value = nextY
  floatW.value = nextW
  floatH.value = nextH
  clampFloatRect()
}

const onResizeEnd = () => {
  if (!resizeActive) return
  resizeActive = false
  syncFloatSizeFromDom()
  persistUi()
}

let abortController: AbortController | null = null

const canSend = computed(() => {
  return input.value.trim().length > 0 && !sending.value
})

const scrollToBottom = async () => {
  await nextTick()
  const el = scrollRef.value
  if (!el) return
  el.scrollTop = el.scrollHeight
}

/** 助手气泡是否含可折叠的「执行过程」（计划 + 时间线） */
const assistantHasAgentProcess = (m: ChatMsg): boolean => {
  if (m.role !== 'assistant' || m.kind !== 'text') return false
  const n = m.meta?.agentTimeline?.length ?? 0
  return !!(m.meta?.agentPlanOverview || n > 0)
}

/** 每步之间短暂停顿（毫秒），便于肉眼区分「计划 → 工具 → 返回」与下一轮 */
const AGENT_STEP_GAP_MS = 90

/** 向当前助手气泡追加一条时间线步骤，并滚动 + 留出绘制间隔 */
const appendAgentTimelineStep = async (msg: ChatMsg, step: Omit<AgentTimelineStep, 'id'>) => {
  if (!msg.meta) msg.meta = {}
  if (!msg.meta.agentTimeline) msg.meta.agentTimeline = []
  msg.meta.agentTimeline.push({
    id: `ag_${Date.now()}_${Math.random().toString(16).slice(2)}`,
    ...step,
  })
  await scrollToBottom()
  await nextTick()
  await new Promise<void>(resolve => requestAnimationFrame(() => resolve()))
  await new Promise<void>(resolve => setTimeout(resolve, AGENT_STEP_GAP_MS))
}

/**
 * 将后端 plan 事件格式化为可读「执行计划」文案（目标 + 每步工具及意图 + 收尾）。
 */
const formatAgentPlanOverview = (parsed: { goal?: string; steps?: unknown[] }): string => {
  const lines: string[] = []
  const g = parsed.goal != null ? String(parsed.goal).trim() : ''
  lines.push(`【目标】${g || '—'}`)
  lines.push('')
  const steps = Array.isArray(parsed.steps) ? parsed.steps : []
  if (steps.length === 0) {
    lines.push('（无步骤列表）')
    return lines.join('\n')
  }
  lines.push('【步骤说明】')
  let n = 1
  for (const raw of steps) {
    if (!raw || typeof raw !== 'object') continue
    const st = raw as { type?: string; name?: string; reason?: string }
    if (st.type === 'tool' && st.name != null && String(st.name).trim() !== '') {
      lines.push(`${n}. 调用工具「${String(st.name).trim()}」`)
      if (st.reason) lines.push(`   意图：${st.reason}`)
      n++
    } else if (st.type === 'respond') {
      lines.push(`收尾：${st.reason || '生成最终回答'}`)
    }
  }
  return lines.join('\n')
}

/**
 * 工具返回：时间线用多行「说明」，便于用户理解返回值含义（非仅原始 JSON 摘要）。
 */
const explainToolResultForTimeline = (parsed: unknown): string => {
  const p = parsed as { ok?: unknown; error?: unknown; data?: unknown; tool?: unknown }
  const tool = p?.tool != null ? String(p.tool) : '未知工具'
  const ok = !!p?.ok
  const lines: string[] = []
  lines.push(`【${tool}】`)
  if (!ok) {
    lines.push(`执行失败：${p?.error != null ? String(p.error) : '未知错误'}`)
    return lines.join('\n')
  }
  lines.push('状态：成功')
  const raw = p?.data
  if (raw === null || raw === undefined) {
    lines.push('说明：无返回数据（data 为空）')
    return lines.join('\n')
  }
  if (typeof raw !== 'object' || Array.isArray(raw)) {
    const s = typeof raw === 'object' ? JSON.stringify(raw) : String(raw)
    lines.push(`说明：${s.length > 280 ? `${s.slice(0, 277)}…` : s}`)
    return lines.join('\n')
  }
  const data = raw as Record<string, unknown>
  const toolName = String(p?.tool || '')

  /** 权限目录：按 resource 分组展示，时间线里即可读，减轻模型再排版 Markdown 的压力 */
  if (toolName === 'list_permissions_catalog' && Array.isArray(data.items)) {
    lines.push('说明：系统权限点（按资源汇总）')
    const byRes: Record<string, string[]> = {}
    for (const it of data.items as Record<string, unknown>[]) {
      if (!it || typeof it !== 'object') continue
      const res = String(it.resource ?? '—')
      const act = String(it.action ?? '')
      if (!byRes[res]) byRes[res] = []
      if (act) byRes[res].push(act)
    }
    for (const res of Object.keys(byRes).sort()) {
      const acts = byRes[res] ?? []
      lines.push(`  · ${res}：${acts.length ? acts.join('、') : '—'}`)
    }
    lines.push(`（共 ${typeof data.count === 'number' ? data.count : data.items.length} 条）`)
    return lines.join('\n')
  }

  /** 当前用户权限：与「我的权限」问法对齐，教师/学生走此工具而非 list_permissions_catalog */
  if (toolName === 'get_user_status' && Array.isArray(data.permissions)) {
    const perms = data.permissions as Record<string, unknown>[]
    lines.push(`说明：当前账号业务权限共 ${perms.length} 项（摘要）`)
    const byRes: Record<string, string[]> = {}
    for (const it of perms) {
      if (!it || typeof it !== 'object') continue
      const res = String(it.resource ?? '—')
      const act = String(it.action ?? '')
      if (!byRes[res]) byRes[res] = []
      if (act) byRes[res].push(act)
    }
    const keys = Object.keys(byRes).sort()
    const maxLines = 12
    let n = 0
    for (const res of keys) {
      if (n >= maxLines) {
        lines.push(`  · …（另有 ${keys.length - maxLines} 类资源，详见最终回答）`)
        break
      }
      lines.push(`  · ${res}：${(byRes[res] ?? []).join('、')}`)
      n++
    }
    return lines.join('\n')
  }

  /** 可借用设备列表：时间线内逐条列出，便于模型在正文中对齐 Markdown 列表 */
  if (toolName === 'list_accessible_devices' && Array.isArray(data.items)) {
    const items = data.items as Record<string, unknown>[]
    lines.push(`说明：共 ${typeof data.count === 'number' ? data.count : items.length} 台设备（摘要）`)
    for (const it of items.slice(0, 12)) {
      if (!it || typeof it !== 'object') continue
      const nm = String(it.name ?? '—')
      const md = String(it.model ?? '')
      const st = String(it.status ?? '')
      const lab = String(it.lab_name ?? '')
      const bits = [md && `型号 ${md}`, st && `状态 ${st}`, lab && `实验室 ${lab}`].filter(Boolean)
      lines.push(`  · ${nm}${bits.length ? `（${bits.join('，')}）` : ''}`)
    }
    if (items.length > 12) lines.push(`  · …共 ${items.length} 台，其余见正文`)
    return lines.join('\n')
  }

  /** 系统健康类：逐项解释服务状态 */
  if (data.services && typeof data.services === 'object' && !Array.isArray(data.services)) {
    lines.push('说明：各服务状态如下')
    const svcs = data.services as Record<string, unknown>
    for (const [k, v] of Object.entries(svcs)) {
      lines.push(`  · ${k}：${String(v)}`)
    }
    if (data.status != null) lines.push(`整体：${String(data.status)}`)
    return lines.join('\n')
  }
  if (typeof data.count === 'number') {
    lines.push(`说明：共 ${data.count} 条记录`)
    return lines.join('\n')
  }
  if (Array.isArray(data.items)) {
    lines.push(`说明：返回 ${data.items.length} 条条目`)
    return lines.join('\n')
  }
  if ('db' in data && data.db && typeof data.db === 'object') {
    const db = data.db as { ok?: boolean; error?: string }
    lines.push(db.ok ? '说明：数据库连接正常' : `说明：数据库异常 — ${db.error || ''}`)
    return lines.join('\n')
  }
  try {
    const s = JSON.stringify(data)
    lines.push(`数据摘要：${s.length > 240 ? `${s.slice(0, 237)}…` : s}`)
  } catch {
    lines.push('说明：无法序列化返回数据')
  }
  return lines.join('\n')
}

/** 是否使用纯文本层（不进行 Markdown）：仅当未采用「正文延迟」且尚未 Markdown 排版时 */
const assistantUsePlainLayer = (m: ChatMsg) => {
  return (
    m.role === 'assistant' &&
    m.kind === 'text' &&
    m.assistantMdReady === false &&
    !m.assistantBodyHiddenUntilDone
  )
}

/** 流式输出中：当前气泡且本轮请求仍在进行则显示尾部光标 */
const assistantShowCaret = (m: ChatMsg) => {
  return streamingAssistantId.value === m.id && sending.value
}

const pushUser = async (text: string) => {
  messages.value.push({
    id: `u_${Date.now()}_${Math.random().toString(16).slice(2)}`,
    role: 'user',
    kind: 'text',
    content: text,
  })
  await scrollToBottom()
}

/** 新开请求时清理占位（原打字机队列已移除） */
const resetTypewriter = () => {}

/**
 * 将模型返回的 SSE token **原样追加**到助手气泡（与上游 chunk 一致，不经逐字队列加工）。
 * 后端在 plan / tool_call / tool_result 之后才发 token；首段 token 写入时关闭「正文占位」，
 * 使界面顺序为：时间线（计划与工具阶段）→ 再显示正文流式，避免与计划同一时刻整块出现。
 * 每段后 nextTick + rAF，让浏览器有机会绘制。
 */
const pushAssistantTextChunk = async (_chunk: string) => {
  const chunk = _chunk ?? ''
  const last = messages.value[messages.value.length - 1]
  const sid = streamingAssistantId.value
  const existingStreamBubble = sid && last?.id === sid && last.role === 'assistant' && last.kind === 'text'

  if (!existingStreamBubble) {
    if (!last || last.role !== 'assistant' || last.kind !== 'text') {
      const id = `a_${Date.now()}_${Math.random().toString(16).slice(2)}`
      streamingAssistantId.value = id
      messages.value.push({
        id,
        role: 'assistant',
        kind: 'text',
        content: '',
        meta: { agentTimeline: [] },
        assistantMdReady: false,
        /** 在首段 token 到达前仅显示占位，不与 plan 时间线同时展示正文 */
        assistantBodyHiddenUntilDone: true,
      })
    }
  }

  const cur = streamingAssistantId.value
  if (cur && chunk.length) {
    const msg = messages.value.find(x => x.id === cur)
    if (msg) {
      /** 首段正文：结束「仅占位」状态，开始与后端一致的「计划之后」输出 */
      if (msg.assistantBodyHiddenUntilDone) {
        msg.assistantBodyHiddenUntilDone = false
      }
      msg.content += chunk
      /** 正文流式阶段跟随滚动；计划阶段由 appendAgentTimelineStep 负责滚动 */
      void scrollToBottom()
    }
  }
  await nextTick()
  await new Promise<void>(resolve => requestAnimationFrame(() => resolve()))
}

const pushAssistantJson = async (obj: unknown) => {
  const content = typeof obj === 'string' ? obj : JSON.stringify(obj, null, 2)
  messages.value.push({
    id: `j_${Date.now()}_${Math.random().toString(16).slice(2)}`,
    role: 'assistant',
    kind: 'json',
    content,
  })
  await scrollToBottom()
}

/** 当前轮次正在填充的助手文本气泡（与 streamingAssistantId 对应） */
const getStreamingAssistantMsg = (): ChatMsg | null => {
  const sid = streamingAssistantId.value
  if (!sid) return null
  const m = messages.value.find(x => x.id === sid)
  if (m && m.role === 'assistant' && m.kind === 'text') return m
  return null
}

/**
 * 在首段 token / plan 到达前创建助手气泡，并初始化 Agent 时间线数组。
 */
const ensureStreamingAssistantBubble = async () => {
  if (getStreamingAssistantMsg()) return
  const id = `a_${Date.now()}_${Math.random().toString(16).slice(2)}`
  streamingAssistantId.value = id
  messages.value.push({
    id,
    role: 'assistant',
    kind: 'text',
    content: '',
    meta: { agentTimeline: [] },
    assistantMdReady: false,
    assistantBodyHiddenUntilDone: true,
  })
  await scrollToBottom()
}

const clearMessages = () => {
  resetTypewriter()
  messages.value = []
  sendError.value = null
  greeted.value = false
  lastUserMessage.value = null
}

const stopCurrent = () => {
  if (abortController) {
    abortController.abort()
    abortController = null
  }
}

/**
 * 从缓冲中拆出一帧 SSE（以「空行」结束一帧）。
 * 掘金等教程里 Node 常用 `res.write('data:..\\n\\n')`，浏览器里也可能是 `\\r\\n\\r\\n` 结尾。
 * 若只写 `buffer.indexOf('\\n\\n')`，遇到 `\\r\\n\\r\\n` 时**永远匹配不到**，整段会卡在缓冲里直到连接关闭，
 * 表现就是「所有事件最后一起处理」，与文章里「收到一条就更新一次」完全相反。
 */
const splitNextSseFrame = (buffer: string): { frame: string; rest: string } | null => {
  const crlf = buffer.indexOf('\r\n\r\n')
  if (crlf !== -1) {
    return { frame: buffer.slice(0, crlf), rest: buffer.slice(crlf + 4) }
  }
  const lf = buffer.indexOf('\n\n')
  if (lf !== -1) {
    return { frame: buffer.slice(0, lf), rest: buffer.slice(lf + 2) }
  }
  return null
}

/**
 * 解析单帧 SSE 文本（event / data 行）。
 * 忽略以 `:` 开头的注释行（规范中的 comment），与 EventSource 行为一致。
 * 若仅有 data、无 event 行，则 event 视为 `message`（HTML5 SSE 默认事件名）。
 */
const parseEventBlock = (block: string): { event?: string; data?: string } => {
  const lines = block.split(/\r?\n/)
  let event: string | undefined
  const dataLines: string[] = []
  for (const line of lines) {
    if (line.startsWith(':')) {
      continue
    }
    if (line.startsWith('event:')) {
      event = line.slice('event:'.length).trim()
    } else if (line.startsWith('data:')) {
      dataLines.push(line.slice('data:'.length).trim())
    }
  }
  const data = dataLines.join('\n')
  if (!event && data) {
    event = 'message'
  }
  return { event, data }
}

const safeJsonParse = (s: string) => {
  try {
    return JSON.parse(s)
  } catch {
    return null
  }
}

/**
 * 每解析并处理完一帧 SSE 后让出主线程：同一 TCP 包里往往有多帧，
 * 若不在帧与帧之间 await，Vue 会把多次响应式更新批成一次绘制，看起来就像「长时间没动静然后整体出来」。
 */
const yieldAfterSseFrame = async () => {
  await nextTick()
  await new Promise<void>(resolve => requestAnimationFrame(() => resolve()))
}

const send = async () => {
  const token = TokenManager.getToken()
  if (!token) {
    ElMessage.warning('请先登录获取 Token')
    return
  }

  const text = input.value.trim()
  if (!text) return
  lastUserMessage.value = text

  sendError.value = null
  sending.value = true
  connecting.value = true
  streamingAssistantId.value = null
  resetTypewriter()

  stopCurrent()
  abortController = new AbortController()

  try {
    await pushUser(text)
    input.value = ''

    /**
     * 与掘金「流式输出」示例一致：用长连接持续读字节；此处为 POST + Token，不能用原生 EventSource（其仅 GET 且不便带自定义鉴权头）。
     * cache: 'no-store' 避免中间层把整段响应当「可缓存文档」攒完再交给 JS（部分环境会加剧「一次性到达」观感）。
     */
    const resp = await fetch('/api/agent/chat/stream/', {
      method: 'POST',
      cache: 'no-store',
      headers: {
        Authorization: `Token ${token}`,
        'Content-Type': 'application/json',
        // 必须同时允许 application/json：校验失败/401/403 时 DRF 返回 JSON，若仅 Accept: text/event-stream 会 406「Could not satisfy the request Accept header.」
        Accept: 'text/event-stream, application/json;q=0.9, */*;q=0.5',
      },
      body: JSON.stringify({ message: text, conversation_id: 'web_chatbox' }),
      signal: abortController.signal,
    })

    if (!resp.ok) {
      const raw = await resp.text().catch(() => '')
      throw new Error(raw || `请求失败: ${resp.status}`)
    }

    if (!resp.body) {
      throw new Error('浏览器不支持 ReadableStream')
    }

    connecting.value = false
    // 顶栏状态完全由服务端 runtime 事件驱动（analyzing → selecting_tool → … → generating），避免与真实阶段错位
    runtimeHint.value = ''

    const reader = resp.body.getReader()
    const decoder = new TextDecoder('utf-8')

    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })

      let split: { frame: string; rest: string } | null
      while ((split = splitNextSseFrame(buffer)) !== null) {
        const block = split.frame
        buffer = split.rest

        const { event, data } = parseEventBlock(block)
        /** 注释帧等无 event：仍 yield，避免紧挨着的多帧在同一次渲染提交 */
        if (!event) {
          await yieldAfterSseFrame()
          continue
        }

        if (event === 'token' || event === 'message') {
          await pushAssistantTextChunk(data ?? '')
        } else if (event === 'runtime') {
          const parsed = data ? safeJsonParse(data) : null
          const p = parsed as { text?: unknown } | null
          const text = p?.text ? String(p.text) : (data ?? '')
          if (text) {
            runtimeHint.value = text
          }
        } else if (event === 'plan') {
          const parsed = data ? safeJsonParse(data) : null
          if (parsed && typeof parsed === 'object' && parsed.goal && Array.isArray(parsed.steps)) {
            await ensureStreamingAssistantBubble()
            const streamMsg = getStreamingAssistantMsg()
            if (streamMsg) {
              if (!streamMsg.meta) streamMsg.meta = {}
              /** 完整计划单独成块展示，再进入下方时间线的「调用→返回」 */
              streamMsg.meta.agentPlanOverview = formatAgentPlanOverview(
                parsed as { goal?: string; steps?: unknown[] },
              )
              await nextTick()
              await new Promise<void>(resolve => requestAnimationFrame(() => resolve()))
              await scrollToBottom()
              await new Promise<void>(resolve => setTimeout(resolve, AGENT_STEP_GAP_MS))
            }
          } else {
            await pushAssistantJson(parsed ?? data ?? '')
          }
        } else if (event === 'tool_call') {
          const parsed = data ? safeJsonParse(data) : null
          if (parsed && typeof parsed === 'object' && parsed.tool) {
            const tname = String(parsed.tool)
            const streamMsg = getStreamingAssistantMsg()
            if (streamMsg) {
              await appendAgentTimelineStep(streamMsg, {
                kind: 'tool',
                title: '执行',
                body: `按计划调用「${tname}」`,
              })
            }
          } else {
            await pushAssistantJson(parsed ?? data ?? '')
          }
        } else if (event === 'tool_result') {
          const parsed = data ? safeJsonParse(data) : null
          if (parsed && typeof parsed === 'object' && parsed.tool) {
            const streamMsg = getStreamingAssistantMsg()
            if (streamMsg) {
              await appendAgentTimelineStep(streamMsg, {
                kind: 'result',
                title: '返回说明',
                body: explainToolResultForTimeline(parsed),
              })
            }
          } else {
            await pushAssistantJson(parsed ?? data ?? '')
          }
        } else if (event === 'error') {
          const parsed = data ? safeJsonParse(data) : null
          await pushAssistantJson(parsed ?? data ?? '')
        } else if (event === 'done') {
          runtimeHint.value = ''
          await yieldAfterSseFrame()
          return
        }

        await yieldAfterSseFrame()
      }
    }
  } catch (e: unknown) {
    connecting.value = false
    const msg = (e as { message?: string })?.message || '请求异常'
    sendError.value = msg
    ElMessage.error(msg)
    const sid = streamingAssistantId.value
    if (sid) {
      const finished = messages.value.find(x => x.id === sid)
      if (finished && finished.role === 'assistant' && finished.kind === 'text') {
        /** 异常时仍解锁正文并切 Markdown，避免卡在占位 */
        finished.assistantBodyHiddenUntilDone = false
        finished.assistantMdReady = true
      }
    }
  } finally {
    await nextTick()
    const sid = streamingAssistantId.value
    if (sid) {
      const finished = messages.value.find(x => x.id === sid)
      if (finished && finished.role === 'assistant' && finished.kind === 'text') {
        /** 流结束：无 token 时可能仍为占位，此处兜底解锁；有流式则切换为 Markdown 排版 */
        finished.assistantBodyHiddenUntilDone = false
        finished.assistantMdReady = true
      }
    }
    await nextTick()
    void scrollToBottom()
    sending.value = false
    streamingAssistantId.value = null
    connecting.value = false
    abortController = null
    runtimeHint.value = ''
  }
}

const retryLast = async () => {
  if (!lastUserMessage.value) {
    ElMessage.info('暂无可重试的消息')
    return
  }
  if (sending.value) return
  input.value = lastUserMessage.value
  await send()
}

/** 移动端顶栏「更多」菜单：与桌面按钮行为一致 */
const onMobileHeaderCommand = (cmd: string) => {
  if (cmd === 'retry') void retryLast()
  else if (cmd === 'clear') clearMessages()
  else if (cmd === 'close') open.value = false
}

const onKeydown = (ev: KeyboardEvent) => {
  if (ev.key === 'Enter' && !ev.shiftKey) {
    ev.preventDefault()
    if (canSend.value) void send()
  }
}

const getTimeGreeting = (): string => {
  const hour = new Date().getHours()
  if (hour >= 0 && hour < 6) return '凌晨好'
  if (hour < 9) return '早上好'
  if (hour < 12) return '上午好'
  if (hour < 18) return '下午好'
  return '晚上好'
}

const greetWhenOpen = async () => {
  if (greeted.value || messages.value.length > 0) return
  const user = TokenManager.getUser()
  const nickname = (user?.name || user?.username || '同学').toString()
  messages.value.push({
    id: `g_${Date.now()}_${Math.random().toString(16).slice(2)}`,
    role: 'assistant',
    kind: 'text',
    content: `${nickname}，${getTimeGreeting()}！我是你的 AI 助手，有什么我可以帮你？`,
    assistantMdReady: true,
  })
  greeted.value = true
  await scrollToBottom()
}

watch(
  () => open.value,
  async value => {
    if (value) {
      await greetWhenOpen()
    }
  }
)

watch([open, uiMode, isMobile], () => bindPanelResizeObserver(), { flush: 'post' })

const updateIsMobile = () => {
  // 与设备管理页侧栏断点一致（768），避免「平板竖屏」仍用窄浮窗布局
  isMobile.value = window.matchMedia('(max-width: 768px)').matches
  if (isMobile.value) {
    uiMode.value = 'dock'
  }
  clampFloatRect()
  persistUi()
}

onMounted(() => {
  restoreUi()
  updateIsMobile()
  bindPanelResizeObserver()
  window.addEventListener('resize', updateIsMobile, { passive: true })
  window.addEventListener('pointermove', onDragMove, { passive: true })
  window.addEventListener('pointermove', onResizeMove, { passive: true })
  window.addEventListener('pointerup', onDragEnd, { passive: true })
  window.addEventListener('pointerup', onResizeEnd, { passive: true })
  window.addEventListener('pointerup', syncFloatSizeFromDom, { passive: true })
})

onUnmounted(() => {
  resetTypewriter()
  stopCurrent()
  panelResizeObserver?.disconnect()
  panelResizeObserver = null
  window.removeEventListener('resize', updateIsMobile)
  window.removeEventListener('pointermove', onDragMove)
  window.removeEventListener('pointermove', onResizeMove)
  window.removeEventListener('pointerup', onDragEnd)
  window.removeEventListener('pointerup', onResizeEnd)
  window.removeEventListener('pointerup', syncFloatSizeFromDom)
})
</script>

<style scoped>
.chatbox-root {
  position: fixed;
  right: 18px;
  bottom: 18px;
  z-index: 5000;
}

.chatbox-overlay {
  position: fixed;
  inset: 0;
  z-index: 5000;
  display: flex;
  align-items: flex-end;
  justify-content: flex-end;
  padding: 0 18px 18px 0;
  background: rgba(0, 0, 0, 0.28);
  backdrop-filter: blur(2px);
}

.chatbox-overlay.float {
  background: transparent;
  backdrop-filter: none;
  padding: 0;
  align-items: stretch;
  justify-content: stretch;
  pointer-events: none;
}

.chatbox-fab {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 14px;
  border-radius: 999px;
  background: var(--auth-primary, #409eff);
  color: #fff;
  cursor: pointer;
  /* 与认证页卡片阴影令牌一致，便于全站视觉统一 */
  box-shadow: var(--auth-shadow-card, 0 10px 25px rgba(0, 0, 0, 0.18));
  user-select: none;
  transition: box-shadow var(--auth-transition, 0.28s ease), transform var(--auth-transition, 0.28s ease);
}

.chatbox-fab-text {
  font-weight: 600;
}

.chatbox-panel {
  width: min(380px, calc(100vw - 36px));
  height: min(520px, calc(100vh - 80px));
  max-height: calc(100vh - 80px);
  background: #fff;
  border-radius: var(--auth-radius-lg, 16px);
  box-shadow: var(--auth-shadow-card, 0 18px 50px rgba(0, 0, 0, 0.22));
  display: flex;
  flex-direction: column;
  /* 仅消息区滚动，避免整块面板出现外层滚动条裁切正文 */
  overflow: hidden;
  border: 1px solid #eef0f3;
  box-sizing: border-box;
  resize: none;
}

.chatbox-panel.float {
  pointer-events: auto;
  min-width: 320px;
  min-height: 420px;
  overflow: hidden;
}

/* 不可见缩放热区：四边 + 四角 */
.chatbox-resize-zone {
  position: absolute;
  z-index: 4;
  background: transparent;
  user-select: none;
  touch-action: none;
}

.chatbox-resize-zone.z-n {
  left: 10px;
  right: 10px;
  top: -4px;
  height: 12px;
  cursor: ns-resize;
}
.chatbox-resize-zone.z-s {
  left: 10px;
  right: 10px;
  bottom: -4px;
  height: 12px;
  cursor: ns-resize;
}
.chatbox-resize-zone.z-e {
  top: 10px;
  bottom: 10px;
  right: -4px;
  width: 12px;
  cursor: ew-resize;
}
.chatbox-resize-zone.z-w {
  top: 10px;
  bottom: 10px;
  left: -4px;
  width: 12px;
  cursor: ew-resize;
}
.chatbox-resize-zone.z-ne {
  right: -4px;
  top: -4px;
  width: 16px;
  height: 16px;
  cursor: nesw-resize;
}
.chatbox-resize-zone.z-nw {
  left: -4px;
  top: -4px;
  width: 16px;
  height: 16px;
  cursor: nwse-resize;
}
.chatbox-resize-zone.z-se {
  right: -4px;
  bottom: -4px;
  width: 16px;
  height: 16px;
  cursor: nwse-resize;
}
.chatbox-resize-zone.z-sw {
  left: -4px;
  bottom: -4px;
  width: 16px;
  height: 16px;
  cursor: nesw-resize;
}

.chatbox-header {
  padding: 10px 12px;
  border-bottom: 1px solid #eef0f3;
  display: flex;
  flex-direction: column;
  gap: 8px;
  background: linear-gradient(180deg, #ffffff, #f6f9ff);
}

.chatbox-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  min-width: 0;
}

/* 移动端顶栏：返回 + 居中标题 + 右侧菜单（对齐常见对话 App） */
.chatbox-header-row--mobile .chatbox-title {
  justify-content: center;
  text-align: center;
  font-weight: 600;
}

.chatbox-back-btn {
  flex-shrink: 0;
  margin-right: 4px;
}

.chatbox-title {
  font-weight: 700;
  color: #303133;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  flex: 1 1 auto;
  min-width: 0;
  white-space: nowrap;
}

.chatbox-runtime {
  width: 100%;
  padding: 6px 8px;
  font-size: 12px;
  color: #606266;
  line-height: 1.45;
  white-space: normal;
  word-break: break-word;
  max-height: 3.2em;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  background: rgba(64, 158, 255, 0.06);
  border-radius: 8px;
  box-sizing: border-box;
}

.chatbox-actions {
  flex: 0 0 auto;
  display: inline-flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 4px;
}

.chatbox-title-dot {
  width: 9px;
  height: 9px;
  border-radius: 999px;
  background: #67c23a;
  box-shadow: 0 0 0 4px rgba(103, 194, 58, 0.12);
}

.chatbox-messages {
  flex: 1;
  min-height: 0;
  padding: 12px;
  overflow: auto;
  background: #f7f8fb;
  -webkit-overflow-scrolling: touch;
}

.chatbox-msg {
  display: flex;
  margin-bottom: 10px;
}

.chatbox-msg.user {
  justify-content: flex-end;
}

.chatbox-msg.assistant {
  justify-content: flex-start;
}

.chatbox-bubble {
  max-width: 85%;
  padding: 10px 12px;
  border-radius: 12px;
  line-height: 1.5;
  font-size: 14px;
  white-space: pre-wrap;
  word-break: break-word;
}

.chatbox-msg.user .chatbox-bubble {
  background: linear-gradient(135deg, #409eff, #5daeff);
  color: #ffffff;
  border-top-right-radius: 6px;
}

.chatbox-msg.assistant .chatbox-bubble {
  background: #ffffff;
  color: #303133;
  border: 1px solid #eef0f3;
  border-top-left-radius: 6px;
  /* 助手内容为 HTML 块级元素时，父级 pre-wrap 容易造成底部多余空白，改用 normal */
  white-space: normal;
}

.chatbox-text-wrap {
  width: 100%;
}

.chatbox-text {
  width: 100%;
}

.chatbox-stream-plain {
  white-space: pre-wrap;
  word-break: break-word;
  line-height: 1.5;
}

/** 正文延迟展示阶段：与时间线同屏，弱化提示文案 */
.chatbox-body-pending {
  color: #909399;
  font-style: normal;
}

.chatbox-typewriter-caret {
  display: inline-block;
  width: 2px;
  height: 1em;
  margin-left: 2px;
  background: #409eff;
  vertical-align: -0.12em;
  animation: chatbox-caret-blink 1s step-end infinite;
}

@keyframes chatbox-caret-blink {
  50% {
    opacity: 0;
  }
}

.chatbox-md :deep(p) {
  margin: 0 0 8px;
}

.chatbox-md :deep(ul),
.chatbox-md :deep(ol) {
  margin: 8px 0;
  padding-left: 1.35em;
  box-sizing: border-box;
}

.chatbox-md :deep(ul) {
  list-style-type: disc;
}

.chatbox-md :deep(ol) {
  list-style-type: decimal;
}

.chatbox-md :deep(li) {
  margin: 5px 0;
  line-height: 1.55;
  padding-left: 2px;
}

/* 列表项里 markdown-it 常包一层 p，收敛多余间距 */
.chatbox-md :deep(li > p) {
  margin: 0;
  display: inline;
}

.chatbox-md :deep(p:last-child) {
  margin-bottom: 0;
}

.chatbox-md :deep(p:empty) {
  display: none;
}

.chatbox-md :deep(code) {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace;
  font-size: 12px;
  background: rgba(64, 158, 255, 0.08);
  border: 1px solid rgba(64, 158, 255, 0.18);
  padding: 1px 6px;
  border-radius: 6px;
}

.chatbox-md :deep(pre) {
  margin: 8px 0;
  padding: 10px 12px;
  background: #0b1020;
  color: #e6edf3;
  border-radius: 10px;
  overflow: auto;
}

.chatbox-md :deep(pre code) {
  background: transparent;
  border: none;
  padding: 0;
  color: inherit;
}

.chatbox-md :deep(a) {
  color: #409eff;
  text-decoration: none;
}

.chatbox-md :deep(a:hover) {
  text-decoration: underline;
}

/* 后端 plan 事件：完整执行计划（先于下方逐步工具时间线） */
.chatbox-agent-plan-overview {
  margin-bottom: 12px;
  padding: 10px 12px;
  background: #f8fafc;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
}

.chatbox-agent-plan-overview-title {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.chatbox-agent-plan-overview-body {
  margin: 0;
  font-size: 12px;
  line-height: 1.55;
  color: #606266;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Microsoft YaHei', sans-serif;
}

/* Agent 过程时间线：按计划依次 执行 → 返回说明 */
.chatbox-agent-timeline {
  margin-bottom: 10px;
  padding: 8px 0 10px;
  border-bottom: 1px dashed #eef0f3;
  border-left: 2px solid #e4e7ed;
  padding-left: 12px;
  margin-left: 4px;
}

.chatbox-agent-step {
  position: relative;
  padding-bottom: 10px;
}

.chatbox-agent-step:last-child {
  padding-bottom: 0;
}

.chatbox-agent-step-head {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 4px;
}

.chatbox-agent-step-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #c0c4cc;
  flex-shrink: 0;
}

.chatbox-agent-step[data-kind='plan'] .chatbox-agent-step-dot {
  background: #409eff;
}

.chatbox-agent-step[data-kind='tool'] .chatbox-agent-step-dot {
  background: #e6a23c;
}

.chatbox-agent-step[data-kind='result'] .chatbox-agent-step-dot {
  background: #67c23a;
}

.chatbox-agent-step-title {
  font-size: 12px;
  font-weight: 600;
  color: #303133;
}

.chatbox-agent-step-body {
  font-size: 12px;
  color: #606266;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-word;
  padding-left: 12px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}

.chatbox-pre {
  margin: 0;
  font-size: 12px;
  color: #e6edf3;
  padding: 10px;
  overflow: auto;
}

.chatbox-card {
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid #eef0f3;
  background: #ffffff;
}

.chatbox-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 8px 10px;
  background: linear-gradient(180deg, #ffffff, #f7faff);
  border-bottom: 1px solid #eef0f3;
  cursor: pointer;
  user-select: none;
}

.chatbox-card-title {
  font-size: 13px;
  font-weight: 700;
  color: #303133;
}

.chatbox-card-meta {
  font-size: 12px;
  color: #909399;
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.chatbox-card-meta-link {
  color: #409eff;
}

.chatbox-card-body {
  padding: 10px;
  background: #0b1020;
}

.chatbox-mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace;
}

.chatbox-muted {
  color: rgba(230, 237, 243, 0.8);
  font-size: 12px;
  margin-bottom: 6px;
}

.chatbox-pill {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 999px;
  border: 1px solid #e4e7ed;
  background: #ffffff;
  color: #606266;
}

.chatbox-pill.ok {
  border-color: rgba(103, 194, 58, 0.35);
  color: #67c23a;
}

.chatbox-plan-goal {
  color: rgba(230, 237, 243, 0.92);
  font-size: 12px;
  margin-bottom: 10px;
}

.chatbox-plan-steps {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.chatbox-plan-step {
  display: flex;
  gap: 10px;
}

.chatbox-plan-step-index {
  width: 22px;
  height: 22px;
  border-radius: 999px;
  background: rgba(64, 158, 255, 0.12);
  color: #9dc9ff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  flex: 0 0 auto;
}

.chatbox-plan-step-main {
  flex: 1;
}

.chatbox-plan-step-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.chatbox-plan-step-reason {
  color: rgba(230, 237, 243, 0.86);
  font-size: 12px;
}

.chatbox-tag {
  font-size: 12px;
  padding: 1px 8px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  color: rgba(230, 237, 243, 0.9);
  background: rgba(255, 255, 255, 0.06);
}

.chatbox-tag.tool {
  border-color: rgba(64, 158, 255, 0.35);
  color: #9dc9ff;
}

.chatbox-tag.respond {
  border-color: rgba(103, 194, 58, 0.35);
  color: #b3f1c1;
}

.chatbox-status {
  color: #909399;
  font-size: 12px;
  padding: 6px 2px;
}

.chatbox-error {
  color: #f56c6c;
  font-size: 12px;
  padding: 6px 2px;
}

.chatbox-input {
  border-top: 1px solid #eef0f3;
  padding: 10px;
  background: #fff;
}

.chatbox-input-inner {
  display: block;
}

.chatbox-input-actions {
  display: flex;
  justify-content: flex-end;
  align-items: flex-end;
  margin-top: 8px;
  gap: 8px;
}

/* 折叠「执行过程」：默认收起，减少主对话区噪音 */
.chatbox-mobile-process {
  margin-bottom: 10px;
  border-radius: 12px;
  border: 1px solid #e8e8ea;
  background: #fafafa;
  overflow: hidden;
}

.chatbox-mobile-process-summary {
  list-style: none;
  cursor: pointer;
  padding: 10px 12px;
  font-size: 13px;
  font-weight: 600;
  color: #606266;
  user-select: none;
  display: flex;
  align-items: center;
  gap: 8px;
}

.chatbox-mobile-process-summary::-webkit-details-marker {
  display: none;
}

.chatbox-mobile-process-summary::before {
  content: '';
  width: 0;
  height: 0;
  border-left: 5px solid transparent;
  border-right: 5px solid transparent;
  border-top: 6px solid #909399;
  transform: rotate(-90deg);
  transition: transform 0.2s ease;
  flex-shrink: 0;
}

.chatbox-mobile-process[open] > .chatbox-mobile-process-summary::before {
  transform: rotate(0deg);
}

.chatbox-mobile-process-body {
  padding: 0 10px 10px;
  border-top: 1px dashed #e4e7ed;
}

.chatbox-mobile-process-body .chatbox-agent-plan-overview,
.chatbox-mobile-process-body .chatbox-agent-timeline {
  margin-bottom: 0;
}

.chatbox-mobile-process-body .chatbox-agent-timeline {
  border-bottom: none;
  padding-bottom: 0;
}

.chatbox-drag-handle {
  cursor: grab;
}

.chatbox-drag-handle.disabled {
  cursor: default;
}

@media (max-width: 768px) {
  .chatbox-overlay {
    padding: 0;
    align-items: stretch;
    justify-content: stretch;
  }

  .chatbox-panel {
    width: 100vw;
    height: 100vh;
    max-height: none;
    border-radius: 0;
    border: none;
    box-shadow: none;
    padding-bottom: env(safe-area-inset-bottom);
  }

  .chatbox-header {
    padding-top: calc(12px + env(safe-area-inset-top));
    padding-left: 14px;
    padding-right: 14px;
    background: #fff;
    border-bottom: 1px solid #e6e6e6;
    box-shadow: 0 2px 8px rgba(0, 21, 41, 0.06);
  }

  .chatbox-title {
    font-size: 17px;
  }

  .chatbox-more-btn {
    padding: 8px 10px;
    min-width: 40px;
  }

  .chatbox-fab {
    right: 14px;
    bottom: calc(18px + env(safe-area-inset-bottom));
    padding: 14px 16px;
    box-shadow: 0 4px 14px rgba(64, 158, 255, 0.35);
  }

  .chatbox-messages {
    background: #f5f5f5;
  }

  .chatbox-msg.assistant .chatbox-bubble {
    max-width: 92%;
    border-radius: 14px;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  }

  .chatbox-input {
    padding: 10px 12px;
    padding-bottom: calc(10px + env(safe-area-inset-bottom));
    border-top: 1px solid #e6e6e6;
    background: #f7f7f8;
  }

  .chatbox-input-inner {
    display: flex;
    align-items: flex-end;
    gap: 10px;
    background: #fff;
    border-radius: 22px;
    border: 1px solid #e5e5e7;
    padding: 8px 8px 8px 14px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  }

  .chatbox-input-inner :deep(.el-textarea) {
    flex: 1;
    min-width: 0;
  }

  .chatbox-input-inner :deep(.el-textarea__inner) {
    border: none;
    box-shadow: none;
    background: transparent;
    padding: 8px 0;
    font-size: 16px;
    line-height: 1.45;
    resize: none;
  }

  .chatbox-input-inner :deep(.el-textarea__inner):focus {
    box-shadow: none;
  }

  .chatbox-input-inner .chatbox-input-actions {
    margin-top: 0;
    flex-shrink: 0;
    align-items: center;
  }

  .chatbox-send-btn.is-circle {
    width: 40px;
    height: 40px;
    padding: 0;
  }

  .chatbox-msg.user .chatbox-bubble {
    max-width: 85%;
    border-radius: 18px 18px 6px 18px;
    font-size: 16px;
    line-height: 1.5;
  }

  .chatbox-msg.assistant .chatbox-bubble {
    max-width: 100%;
    font-size: 15px;
    line-height: 1.65;
    border: none;
    background: #fff;
  }

  .chatbox-md :deep(p),
  .chatbox-md :deep(li) {
    font-size: 15px;
    line-height: 1.65;
  }

  .chatbox-runtime {
    max-height: none;
    -webkit-line-clamp: unset;
    line-clamp: unset;
  }
}
</style>
