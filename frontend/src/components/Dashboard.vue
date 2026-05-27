<template>
  <div class="dashboard">
    <!-- 统计卡 + 紧凑欢迎：欢迎区移到右侧并缩小高度，避免单独占一整行大横幅 -->
    <el-row :gutter="12" class="stats-welcome-row">
      <el-col :xs="24" :lg="18">
        <el-row :gutter="12" class="stats-cards">
      <el-col :xs="12" :sm="12" :md="6" :lg="6">
        <el-card class="stat-card stat-card--students" shadow="hover">
          <div class="stat-card__inner">
            <div class="stat-card__text">
              <div class="stat-card__label">学生总数</div>
              <div class="stat-card__value">{{ stats.total_students }}</div>
            </div>
            <div class="stat-card__icon stat-card__icon--students" aria-hidden="true">
              <el-icon :size="30"><User /></el-icon>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="12" :sm="12" :md="6" :lg="6">
        <el-card class="stat-card stat-card--devices" shadow="hover">
          <div class="stat-card__inner">
            <div class="stat-card__text">
              <div class="stat-card__label">设备总数</div>
              <div class="stat-card__value">{{ stats.total_devices }}</div>
            </div>
            <div class="stat-card__icon stat-card__icon--devices" aria-hidden="true">
              <el-icon :size="30"><Monitor /></el-icon>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="12" :sm="12" :md="6" :lg="6">
        <el-card class="stat-card stat-card--labs" shadow="hover">
          <div class="stat-card__inner">
            <div class="stat-card__text">
              <div class="stat-card__label">实验室总数</div>
              <div class="stat-card__value">{{ stats.total_labs }}</div>
            </div>
            <div class="stat-card__icon stat-card__icon--labs" aria-hidden="true">
              <el-icon :size="30"><OfficeBuilding /></el-icon>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="12" :sm="12" :md="6" :lg="6">
        <el-card class="stat-card stat-card--borrowed" shadow="hover">
          <div class="stat-card__inner">
            <div class="stat-card__text">
              <div class="stat-card__label">已借出设备</div>
              <div class="stat-card__value">{{ stats.borrowed_devices }}</div>
            </div>
            <div class="stat-card__icon stat-card__icon--borrowed" aria-hidden="true">
              <el-icon :size="30"><Document /></el-icon>
            </div>
          </div>
        </el-card>
      </el-col>
        </el-row>
      </el-col>
      <el-col :xs="24" :lg="6">
        <div class="welcome-compact">
          <div class="welcome-compact__top">
            <div class="welcome-compact__avatar" aria-hidden="true">
              <el-icon :size="22"><User /></el-icon>
            </div>
            <div class="welcome-compact__main">
              <div class="welcome-compact__title">
                您好，{{ currentUser?.name || '用户' }}
              </div>
              <div class="welcome-compact__sub">工作台 · 数据与待办</div>
            </div>
          </div>
          <div class="welcome-compact__meta">
            <span class="welcome-compact__time">
              <el-icon><Calendar /></el-icon>
              {{ currentTime }}
            </span>
            <span v-if="lastUpdateTime" class="welcome-compact__update">统计 {{ lastUpdateTime }}</span>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 站内信与借用申请并排，减少纵向堆叠与「每张都是大圆角卡片」的重复感 -->
    <el-row :gutter="12" class="messages-borrow-row">
      <el-col :xs="24" :lg="12" class="messages-section">
        <el-card class="dash-feed-card" shadow="never">
          <template #header>
            <div class="card-header dash-feed-card__head">
              <span class="dash-feed-card__title">站内信</span>
              <div class="header-actions dash-feed-card__actions">
                <el-badge :value="unreadBadgeCount" :hidden="unreadBadgeCount === 0">
                  <el-button type="primary" link @click="fetchMessages">
                    <el-icon><Refresh /></el-icon>
                  </el-button>
                </el-badge>
                <!-- 与借用卡右侧占位同宽，保证两列标题栏对齐 -->
                <div class="dash-feed-card__secondary-slot">
                  <el-button
                    v-if="canSendMessage"
                    type="primary"
                    plain
                    size="small"
                    @click="handleCompose"
                  >
                    <el-icon><Edit /></el-icon>
                    <span class="compose-text">写消息</span>
                  </el-button>
                </div>
              </div>
            </div>
          </template>
          <!-- 副栏：站内信为 Tab，借用侧为说明条，二者同高同分割线样式 -->
          <el-tabs v-model="messageTab" class="message-tabs message-tabs--inbox" @tab-change="fetchMessages">
            <el-tab-pane label="发给我的" name="received" />
            <el-tab-pane label="我发送的" name="sent" />
          </el-tabs>
          <div
            v-loading="messagesLoading"
            class="dash-feed-list"
            :class="displayMessages.length === 0 ? 'dash-feed-list--empty' : 'dash-feed-list--scroll'"
          >
            <div v-if="displayMessages.length === 0" class="dash-feed-empty">暂无站内信</div>
            <div v-else>
              <div
                v-for="message in displayMessages.slice(0, 5)"
                :key="message.message_id"
                class="dash-feed-item"
                :class="{
                  'dash-feed-item--unread':
                    messageTab !== 'sent' && !message.is_read && message.sender !== currentUser?.id,
                }"
                @click="handleMessageClick(message)"
              >
                <div class="dash-feed-item__body">
                  <div class="dash-feed-item__top">
                    <div class="dash-feed-item__title">{{ message.subject }}</div>
                    <el-tag :type="getMessageTypeTagType(message.message_type)" size="small" class="dash-feed-item__tag">
                      {{ message.message_type_display }}
                    </el-tag>
                  </div>
                  <div class="dash-feed-item__meta">
                    <span class="dash-feed-item__meta-left">{{
                      messageTab === 'sent'
                        ? message.scope !== 'individual'
                          ? message.scope_display
                          : message.recipient_name || '-'
                        : message.sender_name
                    }}</span>
                    <span class="dash-feed-item__meta-time">{{ formatTime(message.created_at) }}</span>
                  </div>
                </div>
                <div
                  v-if="messageTab !== 'sent' && !message.is_read && message.sender !== currentUser?.id"
                  class="dash-feed-item__dot"
                  aria-hidden="true"
                />
              </div>
            </div>
          </div>
          <!-- 固定高度卡片内：提示用户完整列表在弹窗/列表页，避免继续撑高卡片 -->
          <p class="dash-feed-card__hint" role="note">
            <template v-if="displayMessages.length > 5">
              此处最多预览 5 条，另有 {{ displayMessages.length - 5 }} 条请在「查看全部」中查看。
            </template>
            <template v-else>更多记录请使用下方「查看全部」。</template>
          </p>
          <div class="card-footer dash-feed-card__footer">
            <el-button type="primary" link @click="viewAllMessages">查看全部</el-button>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="12" class="borrow-section">
        <el-card class="dash-feed-card" shadow="never">
          <template #header>
            <div class="card-header dash-feed-card__head">
              <span class="dash-feed-card__title">{{ isStudent ? '我的借用申请' : '借用申请管理' }}</span>
              <div class="header-actions dash-feed-card__actions">
                <el-badge :value="pendingRequestCount" :hidden="pendingRequestCount === 0">
                  <el-button type="primary" link @click="fetchBorrowRequests">
                    <el-icon><Refresh /></el-icon>
                  </el-button>
                </el-badge>
                <!-- 与站内信「写消息」区域同宽占位，双卡页头操作区对齐 -->
                <div class="dash-feed-card__secondary-slot" aria-hidden="true" />
              </div>
            </div>
          </template>
          <div class="dash-feed-toolbar">
            <span class="dash-feed-toolbar__text">{{ isStudent ? '我的最近申请' : '最近申请动态' }}</span>
          </div>
          <div
            v-loading="borrowRequestsLoading"
            class="dash-feed-list"
            :class="borrowRequests.length === 0 ? 'dash-feed-list--empty' : 'dash-feed-list--scroll'"
          >
            <div v-if="borrowRequests.length === 0" class="dash-feed-empty">
              {{ isStudent ? '暂无借用申请' : '暂无借用申请' }}
            </div>
            <div v-else>
              <div
                v-for="request in borrowRequests.slice(0, 5)"
                :key="request.request_id"
                class="dash-feed-item"
                @click="handleBorrowRequestClick(request)"
              >
                <div class="dash-feed-item__body">
                  <div class="dash-feed-item__top">
                    <div class="dash-feed-item__title">{{ request.device_name }}</div>
                    <el-tag :type="getRequestStatusTagType(request.status)" size="small" class="dash-feed-item__tag">
                      {{ request.status_display }}
                    </el-tag>
                  </div>
                  <div class="dash-feed-item__meta">
                    <span class="dash-feed-item__meta-left">
                      <template v-if="!isStudent">
                        <span class="dash-feed-item__sub">{{ request.student_name }}</span>
                      </template>
                      <span v-if="request.borrow_time_tag" class="dash-feed-item__pill">{{ request.borrow_time_tag }}</span>
                    </span>
                    <span class="dash-feed-item__meta-time">{{ formatTime(request.request_date) }}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <p class="dash-feed-card__hint" role="note">
            <template v-if="borrowRequests.length > 5">
              此处最多预览 5 条，另有 {{ borrowRequests.length - 5 }} 条请在「查看全部」中查看。
            </template>
            <template v-else>更多记录请使用下方「查看全部」。</template>
          </p>
          <div class="card-footer dash-feed-card__footer">
            <el-button type="primary" link @click="viewAllBorrowRequests">查看全部</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 站内信查看全部弹窗 -->
    <MessageListDialog v-model="messageListDialogVisible" @message-status-changed="handleMessageStatusChanged" />

    <!-- 借用申请查看全部弹窗 -->
    <BorrowRequestListDialog
      v-model="borrowRequestListDialogVisible"
      :is-student="isStudent"
      @create-request="handleCreateBorrowRequest"
    />

    <!-- 图表区：主内容用扁平边框即可，不必与统计卡同样「大圆角 + 悬停阴影」 -->
    <el-row :gutter="12" class="chart-row">
      <el-col :xs="24" :sm="24" :md="8">
        <el-card class="dash-chart-card" shadow="never">
          <template #header>
            <div class="dash-chart-header">
              <div class="dash-chart-header__titles">
                <span class="dash-chart-header__title">设备状态分布</span>
                <span class="dash-chart-header__subtitle">台账各状态数量对比</span>
              </div>
              <el-button type="primary" link @click="refreshStats">刷新</el-button>
            </div>
          </template>
          <div class="chart-container chart-container--status">
            <div v-if="deviceStatusLoading" class="loading-container">
              <el-icon class="is-loading"><Loading /></el-icon>
              <span>加载中...</span>
            </div>
            <div v-else class="status-chart">
              <div v-for="item in deviceStatusData" :key="item.status" class="status-item">
                <span class="status-name">{{ getStatusName(item.status) }}</span>
                <div class="status-bar">
                  <div
                    class="status-fill"
                    :style="{
                      width: `${(item.count / maxStatusCount) * 100}%`,
                      backgroundColor: getStatusColor(item.status),
                    }"
                  />
                </div>
                <span class="status-count">{{ item.count }}</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="24" :md="8">
        <el-card class="dash-chart-card" shadow="never">
          <template #header>
            <div class="dash-chart-header">
              <div class="dash-chart-header__titles">
                <span class="dash-chart-header__title">设备利用率</span>
                <span class="dash-chart-header__subtitle">可用 / 借出 / 维护占比</span>
              </div>
              <el-button type="primary" link @click="refreshStats">刷新</el-button>
            </div>
          </template>
          <div class="chart-container utilization-card">
            <div class="utilization-main">
              <el-progress
                type="dashboard"
                :percentage="deviceUtilizationPercent"
                :width="120"
                :stroke-width="10"
              />
              <div class="utilization-metrics">
                <div class="metric">
                  <span class="label">总设备</span>
                  <span class="value">{{ stats.total_devices }}</span>
                </div>
                <div class="metric">
                  <span class="label">可用</span>
                  <span class="value">{{ stats.available_devices }}</span>
                </div>
                <div class="metric">
                  <span class="label">借出</span>
                  <span class="value">{{ stats.borrowed_devices }}</span>
                </div>
                <div class="metric">
                  <span class="label">维护</span>
                  <span class="value">{{ stats.maintenance_devices }}</span>
                </div>
              </div>
            </div>
            <div class="utilization-foot">
              <el-tag v-if="stats.overdue_borrows > 0" type="danger">逾期 {{ stats.overdue_borrows }}</el-tag>
              <el-tag v-else type="success">无逾期</el-tag>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="24" :md="8">
        <el-card class="dash-chart-card" shadow="never">
          <template #header>
            <div class="dash-chart-header">
              <div class="dash-chart-header__titles">
                <span class="dash-chart-header__title">登录趋势</span>
              </div>
              <div class="dash-chart-header__actions">
                <el-button type="primary" link @click="openLoginStatsDialog">
                  <el-icon><FullScreen /></el-icon>
                  放大
                </el-button>
                <el-button type="primary" link @click="refreshLoginStats">刷新</el-button>
              </div>
            </div>
          </template>
          <div class="chart-container chart-container--login">
            <div v-if="loginStatsLoading" class="loading-container">
              <el-icon class="is-loading"><Loading /></el-icon>
              <span>加载中...</span>
            </div>
            <div v-else-if="loginChartHasData" class="login-chart-slot">
              <LoginAnalysisBarChart
                :categories="loginChartCategories"
                :login-counts="loginChartLoginSeries"
                :user-counts="loginChartUserSeries"
                height="200px"
                :resize-signal="loginMainChartResizeSignal"
              />
            </div>
            <div v-else class="login-trend__empty">暂无登录统计数据</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 详细统计信息 -->
    <el-row :gutter="12" class="detail-stats">
      <el-col :xs="24" :sm="24" :md="12">
        <el-card class="detail-card">
          <template #header>
            <span>设备统计</span>
          </template>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="可用设备">
              <el-tag type="success">{{ stats.available_devices }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="已借出设备">
              <el-tag type="warning">{{ stats.borrowed_devices }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="维护中设备">
              <el-tag type="info">{{ stats.maintenance_devices }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="逾期借用">
              <el-tag type="danger">{{ stats.overdue_borrows }}</el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="24" :md="12">
        <el-card class="detail-card">
          <template #header>
            <span>系统信息</span>
          </template>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="当前时间">
              {{ currentTime }}
            </el-descriptions-item>
            <el-descriptions-item label="系统状态">
              <el-tag type="success">正常运行</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="数据更新时间">
              {{ lastUpdateTime }}
            </el-descriptions-item>
            <el-descriptions-item label="总设备数">
              <el-tag type="primary">{{ stats.total_devices }}</el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>

    <!-- 消息详情对话框 -->
    <MessageDetailDialog
      :visible="messageDetailVisible"
      :message="currentMessage"
      @update:visible="messageDetailVisible = $event"
      @message-read="handleMessageRead"
    />

    <!-- 借用申请详情对话框 -->
    <BorrowRequestDetailDialog
      :visible="borrowRequestDetailVisible"
      :request="currentBorrowRequest"
      @update:visible="borrowRequestDetailVisible = $event"
      @approve="handleRequestApprove"
      @reject="handleRequestReject"
    />

    <!-- 写消息对话框 -->
    <ComposeMessageDialog
      v-model="composeDialogVisible"
      @success="handleComposeSuccess"
    />

    <el-dialog
      v-model="loginStatsDialogVisible"
      title="登录趋势"
      width="80%"
      destroy-on-close
      @opened="onLoginDialogOpened"
    >
      <div class="chart-dialog-toolbar">
        <el-select v-model="loginStatsDialogDays" style="width: 180px" @change="fetchLoginStatsForDialog">
          <el-option label="近7天" :value="7" />
          <el-option label="近14天" :value="14" />
          <el-option label="近30天" :value="30" />
          <el-option label="近90天" :value="90" />
          <el-option label="近半年" :value="180" />
        </el-select>
      </div>
      <div v-loading="loginStatsDialogLoading" class="chart-dialog-body chart-dialog-body--login">
        <div v-if="loginDialogChartHasData" class="login-dialog-scroll">
          <LoginAnalysisBarChart
            :categories="loginDialogCategories"
            :login-counts="loginDialogLoginSeries"
            :user-counts="loginDialogUserSeries"
            height="360px"
            :chart-min-width="loginDialogChartMinWidth"
            :resize-signal="loginDialogChartResizeSignal"
          />
        </div>
        <div v-else class="login-trend__empty">暂无数据，请调整时间范围或稍后重试</div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import {
  ref,
  reactive,
  computed,
  onMounted,
  onUnmounted,
  watch,
  nextTick,
  defineAsyncComponent,
} from 'vue'
import { ElMessage } from 'element-plus'
import {
  Monitor,
  OfficeBuilding,
  Document,
  Loading,
  Refresh,
  FullScreen,
  User,
  Calendar,
  Edit,
} from '@element-plus/icons-vue'
import {
  getDashboardStats,
  getDeviceStatusDistribution,
  getLoginStats,
} from '../api/statistics'
import {
  getMessageFeed,
  getUnreadMessageCount,
  markMessageAsRead,
  markAllMessagesAsRead,
} from '../api/messages'
import { getBorrowRequests } from '../api/borrowRequests'
import { getCurrentUser } from '../api/auth'
// 定义emit事件
const emit = defineEmits<{
  (e: 'navigate', menu: string): void
}>()
const MessageDetailDialog = defineAsyncComponent(() => import('./MessageDetailDialog.vue'))
const BorrowRequestDetailDialog = defineAsyncComponent(
  () => import('./BorrowRequestDetailDialog.vue')
)
const MessageListDialog = defineAsyncComponent(() => import('./MessageListDialog.vue'))
const BorrowRequestListDialog = defineAsyncComponent(() => import('./BorrowRequestListDialog.vue'))
import ComposeMessageDialog from './ComposeMessageDialog.vue'
/** 登录趋势 ECharts 按需异步加载，避免首屏与 Dashboard 主包过大 */
const LoginAnalysisBarChart = defineAsyncComponent(() => import('./charts/LoginAnalysisBarChart.vue'))
import type {
  DashboardStats,
  DeviceStatusDistribution,
  LoginStats,
} from '../api/statistics'
import type { Message } from '../api/messages'
import type { BorrowRequest } from '../api/borrowRequests'

// 响应式数据
const stats = reactive<DashboardStats>({
  total_students: 0,
  total_devices: 0,
  total_labs: 0,
  borrowed_devices: 0,
  available_devices: 0,
  overdue_borrows: 0,
  maintenance_devices: 0,
})

const deviceStatusData = ref<DeviceStatusDistribution[]>([])
const loginStatsData = ref<LoginStats[]>([])
const deviceStatusLoading = ref(false)
const loginStatsLoading = ref(false)
const currentTime = ref('')
const lastUpdateTime = ref('')

// 通知和消息相关数据
const messages = ref<Message[]>([])
const personalMessages = ref<Message[]>([])
const borrowRequests = ref<BorrowRequest[]>([])
const messagesLoading = ref(false)
const borrowRequestsLoading = ref(false)
const unreadMessageCount = ref(0)
const pendingRequestCount = ref(0)
const currentUser = ref<any>(null)

const messageTab = ref<'received' | 'sent'>('received')

const displayMessages = computed(() => {
  const list = messages.value || []
  const userId = currentUser.value?.id

  if (!userId) return []

  if (messageTab.value === 'sent') {
    return list.filter(m => m.sender === userId)
  }

  return list.filter(m => {
    if (m.scope === 'individual') return m.recipient === userId
    return !m.recipient
  })
})

const unreadBadgeCount = computed(() => {
  if (messageTab.value === 'sent') return 0
  return unreadMessageCount.value
})

const loginStatsDialogVisible = ref(false)
const loginStatsDialogDays = ref(7)
const loginStatsDialogData = ref<LoginStats[]>([])
const loginStatsDialogLoading = ref(false)

const deviceUtilizationPercent = computed(() => {
  const total = Number(stats.total_devices) || 0
  if (!total) return 0
  return Math.round((Number(stats.borrowed_devices || 0) / total) * 100)
})

// 登录趋势图：主卡片与弹窗分别绑定 ECharts 数据（双柱图，风格对齐 vue-pure-admin）
const loginChartHasData = computed(() => loginStatsData.value.length > 0)
const loginChartCategories = computed(() =>
  loginStatsData.value.map(d => formatDate(d.date, { month: 'numeric', day: 'numeric' })),
)
const loginChartLoginSeries = computed(() => loginStatsData.value.map(d => d.login_count))
const loginChartUserSeries = computed(() => loginStatsData.value.map(d => d.unique_users))

const loginDialogChartHasData = computed(() => loginStatsDialogData.value.length > 0)
const loginDialogCategories = computed(() =>
  loginStatsDialogData.value.map(d => formatDate(d.date, { month: 'numeric', day: 'numeric' })),
)
const loginDialogLoginSeries = computed(() => loginStatsDialogData.value.map(d => d.login_count))
const loginDialogUserSeries = computed(() => loginStatsDialogData.value.map(d => d.unique_users))
/** 多日数据时拉宽画布，外层横向滚动，避免标签挤成一团 */
const loginDialogChartMinWidth = computed(() =>
  Math.max(560, loginStatsDialogData.value.length * 28),
)

const loginMainChartResizeSignal = ref(0)
const loginDialogChartResizeSignal = ref(0)

function onLoginDialogOpened() {
  nextTick(() => {
    loginDialogChartResizeSignal.value++
  })
}

watch(
  () => loginStatsLoading.value,
  loading => {
    if (!loading) {
      nextTick(() => {
        loginMainChartResizeSignal.value++
      })
    }
  },
)

watch(
  () => loginStatsDialogLoading.value,
  loading => {
    if (!loading) {
      nextTick(() => {
        loginDialogChartResizeSignal.value++
      })
    }
  },
)

// 详情对话框状态
const messageDetailVisible = ref(false)
const borrowRequestDetailVisible = ref(false)
const currentMessage = ref<Message | null>(null)
const currentBorrowRequest = ref<BorrowRequest | null>(null)

// 列表弹窗状态
const messageListDialogVisible = ref(false)
const borrowRequestListDialogVisible = ref(false)

// 写信对话框状态
const composeDialogVisible = ref(false)

let timeInterval: number | null = null

// 计算属性
const isStudent = computed(() => {
  if (!currentUser.value) return false
  // 优先使用user_type字段判断用户类型
  if (currentUser.value.user_type) {
    return currentUser.value.user_type === 'student'
  }
  // 如果没有user_type字段，则通过角色判断
  return currentUser.value.roles?.some((role: any) => ['学生', 'student'].includes(role.name))
})

// 计算属性：是否可以发送消息
const canSendMessage = computed(() => {
  if (!currentUser.value) return false
  // 站内信：学生也允许单独发送（群发限制在前端/后端均有校验）
  return true
})

// 获取当前用户信息
const fetchCurrentUser = async () => {
  try {
    const response = await getCurrentUser()
    currentUser.value = response
  } catch (error) {
    console.error('获取用户信息失败:', error)
  }
}

// 获取仪表板统计数据
const fetchDashboardStats = async () => {
  try {
    const data = await getDashboardStats()
    Object.assign(stats, data)
    lastUpdateTime.value = new Date().toLocaleString('zh-CN')
  } catch (error) {
    console.error('获取仪表板统计失败:', error)
    ElMessage.error('获取统计数据失败')
  }
}

// 获取设备状态分布
const fetchDeviceStatusDistribution = async () => {
  deviceStatusLoading.value = true
  try {
    const data = await getDeviceStatusDistribution()
    deviceStatusData.value = data
  } catch (error) {
    console.error('获取设备状态分布失败:', error)
    // 不显示错误消息，避免干扰用户体验
    // ElMessage.error('获取设备状态分布失败')
    deviceStatusData.value = []
  } finally {
    deviceStatusLoading.value = false
  }
}

// 获取登录统计
const fetchLoginStats = async () => {
  loginStatsLoading.value = true
  try {
    const data = await getLoginStats(7) // 获取最近7天的数据
    loginStatsData.value = data
  } catch (error) {
    console.error('获取登录统计失败:', error)
    ElMessage.error('获取登录统计失败')
  } finally {
    loginStatsLoading.value = false
  }
}

const fetchLoginStatsForDialog = async () => {
  loginStatsDialogLoading.value = true
  try {
    const data = await getLoginStats(loginStatsDialogDays.value)
    loginStatsDialogData.value = data || []
  } catch (error) {
    console.error('获取登录统计失败:', error)
    ElMessage.error('获取登录统计失败')
  } finally {
    loginStatsDialogLoading.value = false
  }
}

const openLoginStatsDialog = async () => {
  loginStatsDialogVisible.value = true
  loginStatsDialogDays.value = 7
  await fetchLoginStatsForDialog()
}

// 刷新统计数据
const refreshStats = async () => {
  await Promise.all([
    fetchDashboardStats(),
    fetchDeviceStatusDistribution(),
    fetchLoginStats(),
  ])
  ElMessage.success('数据已刷新')
}

// 刷新登录统计
const refreshLoginStats = async () => {
  await fetchLoginStats()
  ElMessage.success('登录统计已刷新')
}

// 获取状态颜色
const getStatusColor = (status: string) => {
  const colorMap: Record<string, string> = {
    available: '#67c23a',
    borrowed: '#e6a23c',
    maintenance: '#409eff',
    damaged: '#f56c6c',
    retired: '#909399',
  }
  return colorMap[status] || '#909399'
}

// 获取状态名称
const getStatusName = (status: string) => {
  const nameMap: Record<string, string> = {
    available: '可用',
    borrowed: '已借出',
    maintenance: '维护中',
    damaged: '损坏',
    retired: '已报废',
  }
  return nameMap[status] || status
}

// 获取消息类型标签类型
const getMessageTypeTagType = (messageType: string) => {
  const typeMap: Record<string, string> = {
    borrow_request: 'warning',
    system_notice: 'info',
    personal: 'primary',
    reminder: 'warning',
    announcement: 'success',
    maintenance: 'danger',
  }
  return typeMap[messageType] || 'info'
}

// 获取借用请求状态标签类型
const getRequestStatusTagType = (status: string) => {
  const typeMap: Record<string, string> = {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
    cancelled: 'info',
  }
  return typeMap[status] || 'info'
}

// 格式化日期
const formatDate = (date: string, options?: Intl.DateTimeFormatOptions) => {
  if (options) {
    return new Date(date).toLocaleDateString('zh-CN', options)
  }
  return new Date(date).toLocaleDateString('zh-CN')
}

// 格式化时间
const formatTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

// 获取消息列表
const fetchMessages = async () => {
  messagesLoading.value = true
  try {
    // 默认：近一周 + 未读置顶且永远包含；仪表盘最多拉取20条
    const response = await getMessageFeed({
      period: 'week',
      include_unread: true,
      page: 1,
      page_size: 20,
      sent: messageTab.value === 'sent' ? 'true' : 'false',
      exclude_message_type: 'borrow_request',
    })

    const allMessages = response.results || []
    personalMessages.value = allMessages.filter(m => m.scope === 'individual')
    messages.value = allMessages

    await fetchUnreadMessageCount()
  } catch (error) {
    console.error('获取消息失败:', error)
    ElMessage.error('获取消息失败')
  } finally {
    messagesLoading.value = false
  }
}

// 获取借用请求列表
const fetchBorrowRequests = async () => {
  borrowRequestsLoading.value = true
  try {
    const params: any = { page_size: 10 }

    // 后端已经根据用户角色自动过滤，不需要前端传递额外参数
    // BorrowRequestViewSet的get_queryset方法会自动处理用户隔离

    const response = await getBorrowRequests(params)
    borrowRequests.value = response.results

    // 计算待处理申请数量
    pendingRequestCount.value = response.results.filter(
      (req: BorrowRequest) => req.status === 'pending'
    ).length
  } catch (error) {
    console.error('获取借用请求失败:', error)
    ElMessage.error('获取借用请求失败')
  } finally {
    borrowRequestsLoading.value = false
  }
}

// 获取未读消息数量
const fetchUnreadMessageCount = async () => {
  try {
    const response = await getUnreadMessageCount()
    unreadMessageCount.value = response.unread_count
  } catch (error) {
    console.error('获取未读消息数量失败:', error)
  }
}

// 处理消息点击
const handleMessageClick = async (message: Message) => {
  currentMessage.value = message
  messageDetailVisible.value = true

  // 标记已读：
  // - 个人消息：接收者可标记
  // - 通知类消息：可见范围用户可标记（recipient 为空且 scope != individual）
  // - 发送者查看自己的消息不改变已读
  const canMarkRead =
    !message.is_read &&
    currentUser.value &&
    message.sender !== currentUser.value.id &&
    (
      message.recipient === currentUser.value.id ||
      (!message.recipient && message.scope !== 'individual')
    )

  if (canMarkRead) {
    try {
      await markMessageAsRead(message.message_id)
      message.is_read = true
      await fetchUnreadMessageCount()
    } catch (error) {
      console.error('标记消息为已读失败:', error)
      // 如果是发送方查看自己的消息，不显示错误提示
      if (
        (error as any).response?.data?.message?.includes('发送方查看自己的邮件不会更改已读状态')
      ) {
        return
      }
      ElMessage.error('操作失败')
    }
  }
}

// 标记所有消息为已读
const _markAllAsRead = async () => {
  try {
    await markAllMessagesAsRead()
    messages.value.forEach(message => {
      message.is_read = true
    })
    unreadMessageCount.value = 0
    ElMessage.success('所有消息已标记为已读')
  } catch (error) {
    console.error('批量标记为已读失败:', error)
    ElMessage.error('操作失败')
  }
}

// 查看所有消息
const viewAllMessages = () => {
  messageListDialogVisible.value = true
}

// 处理消息状态变化
const handleMessageStatusChanged = () => {
  // 重新获取消息列表和未读消息数量
  fetchMessages()
}

// 查看所有借用请求
const viewAllBorrowRequests = () => {
  borrowRequestListDialogVisible.value = true
}

// 处理新建借用申请
const handleCreateBorrowRequest = () => {
  emit('navigate', 'borrow-requests')
}

// 写消息
const handleCompose = () => {
  composeDialogVisible.value = true
}

const handleComposeSuccess = () => {
  fetchMessages()
}

// 处理借用请求点击
const handleBorrowRequestClick = (request: BorrowRequest) => {
  currentBorrowRequest.value = request
  borrowRequestDetailVisible.value = true
}

// 处理消息已读事件
const handleMessageRead = (messageId: number) => {
  // 更新消息状态
  const message = personalMessages.value.find(m => m.message_id === messageId)
  if (message) {
    message.is_read = true
  }
  // 重新获取未读消息数量
  fetchUnreadMessageCount()
}

// 处理申请批准事件
const handleRequestApprove = (requestId: number) => {
  // 更新申请状态
  const request = borrowRequests.value.find(r => r.request_id === requestId)
  if (request) {
    request.status = 'approved'
    request.status_display = '已批准'
  }
  // 重新获取申请列表
  fetchBorrowRequests()
}

// 处理申请拒绝事件
const handleRequestReject = (requestId: number) => {
  // 更新申请状态
  const request = borrowRequests.value.find(r => r.request_id === requestId)
  if (request) {
    request.status = 'rejected'
    request.status_display = '已拒绝'
  }
  // 重新获取申请列表
  fetchBorrowRequests()
}

// 计算最大数量（用于图表比例）
const maxStatusCount = computed(() => {
  return Math.max(...deviceStatusData.value.map(item => item.count), 1)
})


// 更新时间
const updateCurrentTime = () => {
  currentTime.value = new Date().toLocaleString('zh-CN')
}

onMounted(() => {
  // 初始化数据
  refreshStats()

  // 获取用户信息
  fetchCurrentUser()

  // 获取消息和借用请求
  fetchMessages()
  fetchBorrowRequests()

  // 设置时间更新
  updateCurrentTime()
  timeInterval = setInterval(updateCurrentTime, 1000) as unknown as number
})

onUnmounted(() => {
  if (timeInterval) {
    clearInterval(timeInterval)
  }
})
</script>

<style scoped>
.dashboard {
  padding: 0;
  height: 100%;
  width: 100%;
  overflow-y: auto;
}

/* 统计 + 欢迎同一行：大屏欢迎在右侧，小屏欢迎落到统计下方 */
.stats-welcome-row {
  margin-bottom: 12px;
  align-items: stretch;
}

.stats-cards {
  margin-bottom: 0;
}

@media (max-width: 991px) {
  .stats-welcome-row .stats-cards {
    margin-bottom: 12px;
  }
}

/* 紧凑欢迎条：高度与统计卡接近，弱渐变、小圆角，避免再占一整行大横幅 */
.welcome-compact {
  height: 100%;
  min-height: 120px;
  box-sizing: border-box;
  padding: 12px 14px;
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
  background: linear-gradient(
    120deg,
    rgba(64, 158, 255, 0.08) 0%,
    var(--el-fill-color-blank) 55%
  );
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 8px;
}

.welcome-compact__top {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.welcome-compact__avatar {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(64, 158, 255, 0.12);
  color: var(--el-color-primary);
  border: 1px solid rgba(64, 158, 255, 0.18);
}

.welcome-compact__main {
  min-width: 0;
  flex: 1;
}

.welcome-compact__title {
  font-size: 15px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  line-height: 1.35;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.welcome-compact__sub {
  margin-top: 2px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.4;
}

.welcome-compact__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 12px;
  font-size: 11px;
  color: var(--el-text-color-secondary);
  align-items: center;
}

.welcome-compact__time {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.welcome-compact__update {
  opacity: 0.9;
}

/* 站内信 + 借用并排：列等高拉伸，内部卡片锁高度，「查看全部」始终对齐 */
.messages-borrow-row {
  margin-bottom: 12px;
}

.messages-borrow-row.el-row {
  align-items: stretch;
}

.messages-borrow-row > :deep(.el-col) {
  display: flex;
  flex-direction: column;
}

/* 与 vue-pure-admin 统计卡接近：细边框、悬停阴影、图标区为浅色底+品牌色图标 */
.stat-card {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  transition:
    border-color var(--auth-transition, 0.28s ease),
    box-shadow var(--auth-transition, 0.28s ease);
}

.stat-card :deep(.el-card__body) {
  padding: 18px 20px;
}

.stat-card__inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  min-height: 56px;
}

.stat-card__text {
  flex: 1;
  min-width: 0;
}

.stat-card__label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  line-height: 1.4;
  margin-bottom: 6px;
}

.stat-card__value {
  font-size: 26px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.02em;
}

.stat-card__icon {
  flex-shrink: 0;
  width: 56px;
  height: 56px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-card__icon--students {
  background: linear-gradient(135deg, rgba(64, 158, 255, 0.14), rgba(64, 158, 255, 0.06));
  color: var(--el-color-primary);
}

.stat-card__icon--devices {
  background: linear-gradient(135deg, rgba(230, 162, 60, 0.18), rgba(230, 162, 60, 0.06));
  color: var(--el-color-warning);
}

.stat-card__icon--labs {
  background: linear-gradient(135deg, rgba(103, 194, 58, 0.16), rgba(103, 194, 58, 0.06));
  color: var(--el-color-success);
}

.stat-card__icon--borrowed {
  background: linear-gradient(135deg, rgba(245, 108, 108, 0.14), rgba(245, 108, 108, 0.06));
  color: var(--el-color-danger);
}

.message-tabs {
  margin-bottom: 8px;
}

.message-tabs :deep(.el-tabs__header) {
  margin-bottom: 0;
}

/* 站内信 Tab：与下方 dash-feed-toolbar 同高、同底部分割线，双卡副栏视觉统一 */
.message-tabs--inbox {
  margin-bottom: 6px;
  flex-shrink: 0;
}

.message-tabs--inbox :deep(.el-tabs__header) {
  margin: 0;
}

.message-tabs--inbox :deep(.el-tabs__nav-wrap::after) {
  height: 1px;
  background-color: var(--el-border-color-lighter);
}

.message-tabs--inbox :deep(.el-tabs__item) {
  padding: 0 12px;
  height: 34px;
  line-height: 34px;
  font-size: 13px;
}

.message-tabs--inbox :deep(.el-tabs__active-bar) {
  height: 2px;
}

/* 借用卡副栏：无 Tab 时用静态说明条，高度与 Tab 栏一致 */
.dash-feed-toolbar {
  display: flex;
  align-items: center;
  min-height: 34px;
  margin-bottom: 6px;
  padding-bottom: 0;
  border-bottom: 1px solid var(--el-border-color-lighter);
  box-sizing: content-box;
  flex-shrink: 0;
}

.dash-feed-toolbar__text {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  line-height: 34px;
}

.chart-dialog-toolbar {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 12px;
}

.chart-dialog-body {
  min-height: 320px;
}

.trend-line-wrapper--dialog {
  height: 320px;
}

.trend-line-wrapper.trend-line-wrapper--dialog {
  height: 320px !important;
}

.trend-line-scroll {
  width: 100%;
  height: 100%;
  overflow-x: auto;
  overflow-y: hidden;
}

.chart-row {
  margin-bottom: 16px;
}

/* 与统计卡一致的图表容器：细边框 + 圆角 + 悬停阴影 */
.dash-chart-card {
  height: 100%;
  min-height: 300px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  transition:
    border-color var(--auth-transition, 0.28s ease),
    box-shadow var(--auth-transition, 0.28s ease);
  display: flex;
  flex-direction: column;
}

.dash-chart-card :deep(.el-card__header) {
  padding: 14px 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.dash-chart-card :deep(.el-card__body) {
  padding: 16px;
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.dash-chart-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
}

.dash-chart-header__titles {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.dash-chart-header__title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  line-height: 1.3;
}

.dash-chart-header__subtitle {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.4;
}

.dash-chart-header__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: nowrap;
  white-space: nowrap;
}

.chart-container {
  flex: 1;
  min-height: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
}

.chart-container--status {
  min-height: 200px;
}

.chart-container--login {
  min-height: 200px;
}

.login-chart-slot {
  flex: 1;
  min-height: 0;
  width: 100%;
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #909399;
}

.status-chart {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 14px;
  justify-content: center;
}

/* 状态行：标签 | 进度条 | 数值（更易扫读，接近 pure-admin 列表型图表） */
.status-item {
  display: grid;
  grid-template-columns: minmax(72px, 88px) 1fr minmax(28px, 40px);
  align-items: center;
  gap: 10px;
}

.status-bar {
  width: 100%;
  height: 10px;
  background-color: var(--el-fill-color-light);
  border-radius: 999px;
  overflow: hidden;
}

.status-fill {
  height: 100%;
  border-radius: 999px;
  transition: width 0.35s var(--auth-transition, ease);
  min-width: 0;
}

.status-name {
  font-size: 13px;
  color: var(--el-text-color-regular);
}

.status-count {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--el-text-color-primary);
  text-align: right;
  font-size: 14px;
}

.trend-chart {
  height: 100%;
  display: flex;
  align-items: flex-end;
  gap: 10px;
  padding: 10px 0;
}


.utilization-card {
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.utilization-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.utilization-metrics {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 10px;
}

.metric {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
  background: #f5f7fa;
  border-radius: 8px;
}

.metric .label {
  color: #606266;
  font-size: 12px;
}

.metric .value {
  color: #303133;
  font-weight: 700;
}

.utilization-foot {
  margin-top: 10px;
  display: flex;
  justify-content: flex-end;
}

.trend-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
}

.trend-bar {
  width: 100%;
  height: 120px;
  background-color: #f5f7fa;
  border-radius: 4px;
  display: flex;
  align-items: flex-end;
  margin-bottom: 10px;
}

.trend-fill {
  width: 100%;
  background: linear-gradient(135deg, #409eff 0%, #67c23a 100%);
  border-radius: 4px;
  transition: height 0.3s ease;
}

.trend-date {
  font-size: 12px;
  color: #909399;
  margin-bottom: 5px;
}

.trend-count {
  font-size: 14px;
  font-weight: bold;
  color: #303133;
}

.detail-stats {
  margin-bottom: 12px;
}

.detail-card {
  height: 200px;
  border-radius: 6px;
  border: 1px solid var(--el-border-color-lighter);
  box-shadow: none;
}

.quick-actions {
  display: flex;
  flex-direction: column;
  gap: 12px;
  align-items: stretch;
}

.quick-actions .el-button {
  justify-content: flex-start;
  text-align: left;
  height: 45px;
  font-size: 14px;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.quick-actions .el-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.quick-actions .el-button .el-icon {
  margin-right: 8px;
  font-size: 16px;
}

.login-trend__empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  min-height: 160px;
}

.chart-dialog-body--login {
  min-height: 320px;
}

.login-dialog-scroll {
  width: 100%;
  overflow-x: auto;
  overflow-y: hidden;
  border-radius: 6px;
  background: var(--el-fill-color-blank);
}

/* 站内信 + 借用申请：共用「信息流卡片」样式，结构、间距、列表行完全一致 */
.messages-section,
.borrow-section {
  margin-bottom: 0;
}

/* 卡片根节点参与纵向 flex：header 固定高，body 吃满剩余高度 */
.dash-feed-card.el-card {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  flex: 1;
  width: 100%;
  min-width: 0;
  display: flex;
  flex-direction: column;
  /* 锁定最小高度：双列时两卡同高；列表在内部滚动，不继续撑开外壳 */
  min-height: 420px;
}

.dash-feed-card :deep(.el-card__header) {
  flex-shrink: 0;
  padding: 10px 14px;
  background: var(--el-fill-color-blank);
}

.dash-feed-card :deep(.el-card__body) {
  flex: 1;
  min-height: 0;
  padding: 0 12px 10px;
  display: flex;
  flex-direction: column;
  gap: 0;
  overflow: hidden;
}

.dash-feed-card__head {
  gap: 8px;
  align-items: center;
}

.dash-feed-card__title {
  font-size: 15px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  letter-spacing: 0.02em;
}

.dash-feed-card__actions {
  gap: 6px;
  align-items: center;
}

/* 右侧第二操作位：有按钮则展示，无则占位，保证两卡标题栏宽度一致 */
.dash-feed-card__secondary-slot {
  min-width: 88px;
  min-height: 24px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 列表区：在 body 内 flex:1，超出高度只在框内滚动，不把卡片撑高 */
.dash-feed-list {
  flex: 1;
  min-height: 0;
  border-radius: 4px;
  box-sizing: border-box;
}

.dash-feed-list--scroll {
  overflow-x: hidden;
  overflow-y: auto;
  border: 1px solid var(--el-border-color-lighter);
  background: var(--el-fill-color-blank);
}

.dash-feed-list--empty {
  overflow: hidden;
  border: 1px dashed var(--el-border-color);
  background: var(--el-fill-color-lighter);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 12px;
}

.dash-feed-empty {
  margin: 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  line-height: 1.5;
}

.dash-feed-card :deep(.dash-feed-list.el-loading-parent) {
  min-height: 0;
}

.dash-feed-list--empty :deep(.el-loading-mask) {
  border-radius: 4px;
}

/* 预览说明：固定在列表与页脚之间 */
.dash-feed-card__hint {
  flex-shrink: 0;
  margin: 8px 0 0;
  padding: 0 4px;
  font-size: 12px;
  line-height: 1.45;
  color: var(--el-text-color-secondary);
  text-align: center;
}

/* 列表行：站内信 / 借用共用布局（标题+标签 | 次行：左说明 + 右时间） */
.dash-feed-item {
  padding: 10px 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  cursor: pointer;
  transition: background-color 0.2s ease;
  position: relative;
}

.dash-feed-item:last-child {
  border-bottom: none;
}

.dash-feed-item:hover {
  background-color: var(--el-fill-color-light);
}

.dash-feed-item--unread {
  background-color: rgba(64, 158, 255, 0.06);
  border-left: 3px solid var(--el-color-primary);
  padding-left: 9px;
}

.dash-feed-item__body {
  flex: 1;
  min-width: 0;
  padding-right: 12px;
}

.dash-feed-item__top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 6px;
}

.dash-feed-item__title {
  font-weight: 500;
  color: var(--el-text-color-primary);
  line-height: 1.4;
  flex: 1;
  min-width: 0;
}

.dash-feed-item__tag {
  flex-shrink: 0;
}

.dash-feed-item__meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.dash-feed-item__meta-left {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  min-width: 0;
  font-weight: 500;
  color: var(--el-text-color-regular);
}

.dash-feed-item__meta-time {
  flex-shrink: 0;
  color: var(--el-text-color-placeholder);
}

.dash-feed-item__sub {
  font-weight: 500;
  color: var(--el-text-color-regular);
}

.dash-feed-item__pill {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 3px;
  font-size: 11px;
  font-family: ui-monospace, monospace;
  background: var(--el-color-success-light-9);
  color: var(--el-color-success);
}

.dash-feed-item__dot {
  position: absolute;
  top: 50%;
  right: 10px;
  transform: translateY(-50%);
  width: 8px;
  height: 8px;
  background-color: var(--el-color-danger);
  border-radius: 50%;
}

.card-footer {
  padding: 10px 0 0;
  text-align: center;
  border-top: 1px solid var(--el-border-color-lighter);
  display: flex;
  justify-content: center;
}

.dash-feed-card__footer {
  flex-shrink: 0;
  margin-top: 6px;
  padding-top: 8px;
  border-top-color: var(--el-border-color-extra-light);
}

.form-tip {
  margin-top: 4px;
}

/* 响应式设计 - 平板设备 */
@media (max-width: 1024px) {
  .dashboard {
    padding: 15px;
  }

  .stats-cards .el-col {
    margin-bottom: 15px;
  }

  .stat-card :deep(.el-card__body) {
    padding: 14px 16px;
  }

  .stat-card__value {
    font-size: 22px;
  }

  .stat-card__label {
    font-size: 12px;
  }

  .chart-row .el-col {
    margin-bottom: 15px;
  }

  .dash-chart-card {
    min-height: 280px;
  }

  .detail-stats .el-col {
    margin-bottom: 15px;
  }

  .detail-card {
    height: auto;
    min-height: 180px;
  }

  .messages-borrow-row > .el-col {
    margin-bottom: 12px;
  }
}

/* 响应式设计 - 手机设备 */
@media (max-width: 768px) {
  .dashboard {
    padding: 10px;
  }

  .card-header {
    flex-wrap: nowrap;
    gap: 8px;
  }

  .compose-text {
    display: none;
  }

  .stats-cards .el-col {
    margin-bottom: 10px;
  }

  .stat-card {
    border-radius: 10px;
  }

  .stat-card :deep(.el-card__body) {
    padding: 12px 14px;
  }

  .stat-card__inner {
    flex-direction: column;
    text-align: center;
    gap: 10px;
    min-height: auto;
  }

  .stat-card__icon {
    width: 48px;
    height: 48px;
  }

  .stat-card__icon :deep(svg) {
    width: 24px;
    height: 24px;
  }

  .stat-card__value {
    font-size: 20px;
  }

  .stat-card__label {
    font-size: 12px;
    margin-bottom: 4px;
  }

  .chart-row .el-col {
    margin-bottom: 15px;
  }

  .dash-chart-card {
    min-height: 260px;
  }

  .detail-stats .el-col {
    margin-bottom: 15px;
  }

  .detail-card {
    height: auto;
    min-height: 160px;
  }

  .messages-borrow-row > .el-col {
    margin-bottom: 12px;
  }

  .welcome-compact {
    min-height: auto;
    padding: 10px 12px;
  }

  .welcome-compact__title {
    font-size: 14px;
    white-space: normal;
  }

  .dash-feed-item {
    padding: 12px;
  }

  .dash-feed-item__title {
    font-size: 14px;
  }

  .dash-feed-item__meta {
    font-size: 11px;
  }

  .dash-feed-card.el-card {
    min-height: 400px;
  }

  .el-dialog {
    width: 95% !important;
    margin: 5vh auto !important;
  }

  .compose-form .el-form-item__label {
    font-size: 13px;
    padding-bottom: 5px;
  }

  .compose-form .el-input__inner,
  .compose-form .el-select__input {
    font-size: 14px;
    height: 38px;
    line-height: 38px;
  }

  .status-bar {
    height: 9px;
  }

  .status-name,
  .status-count {
    font-size: 12px;
  }

  .trend-chart {
    height: 150px;
  }

  .trend-bar {
    height: 100px;
  }

}

/* 响应式设计 - 小屏手机 */
@media (max-width: 480px) {
  .dashboard {
    padding: 8px;
  }

  .card-header {
    gap: 6px;
  }

  .stats-cards .el-col {
    margin-bottom: 8px;
  }

  .stat-card :deep(.el-card__body) {
    padding: 10px 12px;
  }

  .stat-card__icon {
    width: 44px;
    height: 44px;
  }

  .stat-card__icon :deep(svg) {
    width: 22px;
    height: 22px;
  }

  .stat-card__value {
    font-size: 18px;
  }

  .stat-card__label {
    font-size: 11px;
  }

  .dash-chart-card {
    min-height: 240px;
  }

  .detail-card {
    min-height: 140px;
  }

  .dash-feed-item {
    padding: 10px;
  }

  .dash-feed-item__title {
    font-size: 13px;
  }

  .dash-feed-item__meta {
    font-size: 10px;
  }

  .dash-feed-card.el-card {
    min-height: 360px;
  }

  .el-dialog {
    width: 98% !important;
    margin: 2vh auto !important;
  }

  .compose-form .el-form-item__label {
    font-size: 12px;
  }

  .compose-form .el-input__inner,
  .compose-form .el-select__input {
    font-size: 13px;
    height: 36px;
    line-height: 36px;
  }

  .status-bar {
    height: 8px;
  }

  .status-name,
  .status-count {
    font-size: 11px;
  }

  .trend-chart {
    height: 120px;
  }

  .trend-bar {
    height: 80px;
  }
}

/* 响应式设计 - 超小屏设备 */
@media (max-width: 360px) {
  .dashboard {
    padding: 5px;
  }

  .stats-cards .el-col {
    width: 50% !important;
    margin-bottom: 6px;
  }

  .stat-card :deep(.el-card__body) {
    padding: 8px 10px;
  }

  .stat-card__icon {
    width: 40px;
    height: 40px;
  }

  .stat-card__icon :deep(svg) {
    width: 20px;
    height: 20px;
  }

  .stat-card__value {
    font-size: 16px;
  }

  .stat-card__label {
    font-size: 10px;
  }

  .dash-chart-card {
    min-height: 220px;
  }

  .detail-card {
    min-height: 120px;
  }

  .dash-feed-item {
    padding: 8px;
  }

  .dash-feed-item__title {
    font-size: 12px;
  }

  .dash-feed-item__meta {
    font-size: 9px;
  }

  .dash-feed-card.el-card {
    min-height: 320px;
  }

  .el-dialog {
    width: 100% !important;
    margin: 0 !important;
    border-radius: 0;
  }

  .compose-form .el-form-item__label {
    font-size: 11px;
  }

  .compose-form .el-input__inner,
  .compose-form .el-select__input {
    font-size: 12px;
    height: 34px;
    line-height: 34px;
  }

  .status-bar {
    height: 7px;
  }

  .status-name,
  .status-count {
    font-size: 10px;
  }

  .trend-chart {
    height: 100px;
  }

  .trend-bar {
    height: 60px;
  }
}
</style>
