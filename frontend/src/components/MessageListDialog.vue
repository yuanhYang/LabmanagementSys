<template>
  <el-dialog
    v-model="visible"
    title="站内信"
    width="80%"
    :before-close="handleClose"
    class="message-list-dialog"
  >
    <div class="filter-tabs">
      <el-tabs v-model="period" @tab-change="handlePeriodChange">
        <el-tab-pane label="这周" name="week" />
        <el-tab-pane label="这月" name="month" />
        <el-tab-pane label="全部" name="all" />
      </el-tabs>

      <div class="period-picker" v-if="period !== 'all'">
        <el-date-picker
          v-if="period === 'week'"
          v-model="pickedWeek"
          type="week"
          placeholder="选择指定周"
          clearable
          style="width: 220px"
          @change="handleCustomRangeChange"
        />
        <el-date-picker
          v-else
          v-model="pickedMonth"
          type="month"
          placeholder="选择指定月"
          clearable
          style="width: 220px"
          @change="handleCustomRangeChange"
        />
      </div>
    </div>

    <!-- 搜索和操作区域 -->
    <div class="search-section">
      <el-form :model="searchForm" inline>
        <el-form-item label="分组">
          <el-select v-model="searchForm.message_type" placeholder="选择分组" clearable style="width: 150px">
            <el-option label="全部" value="" />
            <el-option label="发给我的" value="received" />
            <el-option label="我发送的" value="sent" />
          </el-select>
        </el-form-item>
        <el-form-item label="消息状态">
          <el-select
            v-model="searchForm.status"
            placeholder="选择消息状态"
            clearable
            style="width: 120px"
          >
            <el-option label="全部" value="" />
            <el-option label="未读" value="unread" />
            <el-option label="已读" value="read" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input
            v-model="searchForm.keyword"
            placeholder="搜索主题或内容"
            clearable
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
          <el-button type="success" @click="handleCompose">
            <el-icon><Edit /></el-icon>
            写消息
          </el-button>
          <el-button type="warning" @click="markAllAsRead" :disabled="!hasUnreadMessages">
            <el-icon><Check /></el-icon>
            全部标记为已读
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 消息列表 -->
    <div class="message-list-section">
      <el-table
        v-loading="loading"
        :data="messageList"
        stripe
        @row-click="handleRowClick"
        class="message-table"
        height="400"
        :row-class-name="getRowClassName"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(isReadForDisplay(row) ? 'read' : 'unread')" size="small">
              {{ isReadForDisplay(row) ? '已读' : '未读' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="getMessageTypeTagType(getTypeKeyForDisplay(row))" size="small">
              {{ getTypeLabelForDisplay(row) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="发送者" prop="sender_name" width="120" />
        <el-table-column label="接收者" width="120">
          <template #default="{ row }">
            {{ row.scope !== 'individual' ? row.scope_display : row.recipient_name }}
          </template>
        </el-table-column>
        <el-table-column label="主题" prop="subject" min-width="200" show-overflow-tooltip />
        <el-table-column label="发送时间" width="160">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button-group>
              <el-button size="small" @click.stop="handleView(row)">
                <el-icon><View /></el-icon>
                查看
              </el-button>
              <el-button
                v-if="
                  !row.is_read && canMarkAsRead(row)
                "
                size="small"
                type="success"
                @click.stop="handleMarkAsRead(row)"
              >
                <el-icon><Check /></el-icon>
                已读
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          :current-page="pagination.page"
          :page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </div>

    <!-- 消息详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      :title="`消息详情 - ${currentMessage?.subject}`"
      width="600px"
      @close="handleCloseDetail"
    >
      <div v-if="currentMessage" class="message-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="发送者">
            {{ currentMessage.sender_name }}
          </el-descriptions-item>
          <el-descriptions-item label="接收者">
            {{ currentMessage.recipient_name }}
          </el-descriptions-item>
          <el-descriptions-item label="消息类型">
            <el-tag :type="getMessageTypeTagType(getTypeKeyForDisplay(currentMessage))">
              {{ getTypeLabelForDisplay(currentMessage) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="消息状态">
            <el-tag :type="getStatusTagType(isReadForDisplay(currentMessage) ? 'read' : 'unread')">
              {{ isReadForDisplay(currentMessage) ? '已读' : '未读' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="发送时间">
            {{ formatDateTime(currentMessage.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="更新时间">
            {{ formatDateTime(currentMessage.updated_at) }}
          </el-descriptions-item>
        </el-descriptions>

        <div class="message-content">
          <h4>消息内容</h4>
          <div class="content-text">{{ currentMessage.content }}</div>
        </div>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="handleCloseDetail">关闭</el-button>
          <el-button
            v-if="shouldShowMarkAsReadButton"
            type="primary"
            @click="currentMessage && handleMarkAsRead(currentMessage)"
          >
            标记为已读
          </el-button>
          <el-button
            v-if="canRecallMessage(currentMessage)"
            type="danger"
            @click="currentMessage && handleRecall(currentMessage)"
          >
            撤回
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 写消息对话框 -->
    <ComposeMessageDialog
      v-model="composeDialogVisible"
      @success="handleComposeSuccess"
    />

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Edit, Check, View } from '@element-plus/icons-vue'
import ComposeMessageDialog from './ComposeMessageDialog.vue'
import {
  getMessageFeed,
  markMessageAsRead,
  recallMessage,
  markAllMessagesAsRead,
} from '../api/messages'
import { getCurrentUser } from '../api/auth'
import type { Message } from '../api/messages'
import type { User } from '../api/auth'

// Props
interface Props {
  modelValue: boolean
}

const props = defineProps<Props>()

// Emits
const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  'message-status-changed': []
}>()

// 响应式数据
const visible = computed({
  get: () => props.modelValue,
  set: value => emit('update:modelValue', value),
})

// 用户信息
const currentUser = ref<User | null>(null)

const canMarkAsRead = (message: Message) => {
  if (!currentUser.value) return false

  // 发送者查看自己的消息不允许标记已读
  if (message.sender === currentUser.value.id) return false

  // 接收者可标记
  if (message.recipient === currentUser.value.id) return true

  // 范围消息（通知类）；管理员/教师不可对他人私信标记，仅参与群发
  if (message.scope !== 'individual' && message.recipient == null) return true

  return false
}

// 与后端一致：发送方 is_read 表示收件人是否已读
const isReadForDisplay = (message: Message | null) => {
  if (!message) return true
  return !!message.is_read
}

const getTypeLabelForDisplay = (message: Message) => {
  if (message.scope !== 'individual') return message.scope_display
  return message.message_type_display
}

const getTypeKeyForDisplay = (message: Message) => {
  if (message.scope !== 'individual') return message.scope
  return message.message_type
}

const loading = ref(false)
const messageList = ref<Message[]>([])
const currentMessage = ref<Message | null>(null)
const detailDialogVisible = ref(false)
const composeDialogVisible = ref(false)

// 时间范围（默认这周）
const period = ref<'week' | 'month' | 'all'>('week')

// 指定周/月（可选，存在则用 start/end 覆盖 period）
const pickedWeek = ref<Date | null>(null)
const pickedMonth = ref<Date | null>(null)

// 搜索表单
const searchForm = reactive({
  message_type: '',
  status: '',
  keyword: '',
})

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
})

// 计算属性
const hasUnreadMessages = computed(() => {
  return messageList.value.some(message => !message.is_read && canMarkAsRead(message))
})

// 判断是否应该显示标记为已读按钮
const shouldShowMarkAsReadButton = computed(() => {
  if (!currentMessage.value || currentMessage.value.is_read) {
    return false
  }
  
  // 如果是个人消息且当前用户是发送者，则不显示标记为已读按钮
  if (currentMessage.value.message_type === 'personal' && 
      currentMessage.value.sender === currentUser.value?.id) {
    return false
  }
  
  // 其他情况显示按钮（接收者、管理员等）
  return true
})

// 计算属性：是否可以撤回消息
const canRecallMessage = computed(() => {
  return (message: Message | null) => {
    if (!message || !currentUser.value) return false

    // 只有发送者可以撤回消息
    const isSender = message.sender === currentUser.value.id

    // 只有未读或已读状态的消息可以撤回
    const canRecall = ['unread', 'read'].includes(message.status)

    // 发送时间不超过24小时
    const messageTime = new Date(message.created_at)
    const now = new Date()
    const hoursDiff = (now.getTime() - messageTime.getTime()) / (1000 * 60 * 60)
    const withinTimeLimit = hoursDiff <= 24

    return isSender && canRecall && withinTimeLimit
  }
})

// 监听弹窗显示状态
watch(visible, newVal => {
  if (newVal) {
    fetchCurrentUser()
    fetchMessages()
  }
})

// 获取当前用户信息
const fetchCurrentUser = async () => {
  try {
    const user = await getCurrentUser()
    currentUser.value = user
  } catch (error) {
    console.error('获取用户信息失败:', error)
  }
}

// 获取消息列表
const fetchMessages = async () => {
  loading.value = true
  try {
    const params: any = {
      period: period.value,
      include_unread: true,
      page: pagination.page,
      page_size: pagination.pageSize,
      search: searchForm.keyword || undefined,
      read_status: searchForm.status || undefined,
      exclude_message_type: 'borrow_request',
    }

    const pad2 = (n: number) => String(n).padStart(2, '0')
    const toLocalIso = (d: Date) => {
      return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}T${pad2(d.getHours())}:${pad2(d.getMinutes())}:${pad2(d.getSeconds())}`
    }

    const applyCustomRange = (start: Date, end: Date) => {
      params.start = toLocalIso(start)
      params.end = toLocalIso(end)
    }

    if (period.value === 'week' && pickedWeek.value) {
      const d = new Date(pickedWeek.value)
      d.setHours(0, 0, 0, 0)
      // Monday as week start
      const day = (d.getDay() + 6) % 7
      const start = new Date(d)
      start.setDate(d.getDate() - day)
      start.setHours(0, 0, 0, 0)
      const end = new Date(start)
      end.setDate(start.getDate() + 6)
      end.setHours(23, 59, 59, 0)
      applyCustomRange(start, end)
    }

    if (period.value === 'month' && pickedMonth.value) {
      const d = new Date(pickedMonth.value)
      const start = new Date(d.getFullYear(), d.getMonth(), 1, 0, 0, 0)
      const end = new Date(d.getFullYear(), d.getMonth() + 1, 0, 23, 59, 59)
      applyCustomRange(start, end)
    }

    if (searchForm.message_type === 'sent') {
      params.sent = 'true'
    } else if (searchForm.message_type === 'received') {
      params.sent = 'false'
    }

    const response = await getMessageFeed(params)

    messageList.value = (response as any).results || []
    pagination.total = (response as any).count || 0
  } catch (error) {
    console.error('获取消息列表失败:', error)
    ElMessage.error('获取消息列表失败')
  } finally {
    loading.value = false
  }
}

const handlePeriodChange = () => {
  pagination.page = 1
  pickedWeek.value = null
  pickedMonth.value = null
  fetchMessages()
}

const handleCustomRangeChange = () => {
  pagination.page = 1
  fetchMessages()
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchMessages()
}

// 重置
const handleReset = () => {
  searchForm.message_type = ''
  searchForm.status = ''
  searchForm.keyword = ''
  pagination.page = 1
  fetchMessages()
}

// 分页处理
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchMessages()
}

const handleCurrentChange = (page: number) => {
  pagination.page = page
  fetchMessages()
}

// 行点击
const handleRowClick = (row: Message) => {
  handleView(row)
}

// 查看消息
const handleView = (message: Message) => {
  currentMessage.value = message
  detailDialogVisible.value = true

  // 如果是未读消息，自动标记为已读
  if (!message.is_read && canMarkAsRead(message)) {
    handleMarkAsRead(message)
  }
}

// 标记为已读
const handleMarkAsRead = async (message: Message) => {
  try {
    await markMessageAsRead(message.message_id)
    message.is_read = true
    ElMessage.success('消息已标记为已读')
    // 通知父组件消息状态已改变
    emit('message-status-changed')
  } catch (error) {
    console.error('标记消息为已读失败:', error)
    ElMessage.error((error as any)?.response?.data?.message || '操作失败')
  }
}

// 全部标记为已读
const markAllAsRead = async () => {
  try {
    await markAllMessagesAsRead()
    messageList.value.forEach(message => {
      message.is_read = true
    })
    ElMessage.success('所有消息已标记为已读')
    // 通知父组件消息状态已改变
    emit('message-status-changed')
  } catch (error) {
    console.error('批量标记为已读失败:', error)
    ElMessage.error('操作失败')
  }
}

// 写消息
const handleCompose = () => {
  composeDialogVisible.value = true
}

const handleComposeSuccess = () => {
  fetchMessages()
}

// 撤回消息
const handleRecall = async (message: Message) => {
  try {
    await ElMessageBox.confirm('确定要撤回这条消息吗？撤回后接收者将无法看到此消息。', '确认撤回', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await recallMessage(message.message_id)
    ElMessage.success('消息已撤回')
    fetchMessages()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('撤回消息失败:', error)
      ElMessage.error('撤回消息失败')
    }
  }
}

// 关闭详情对话框
const handleCloseDetail = () => {
  detailDialogVisible.value = false
  currentMessage.value = null
}

// 关闭主对话框
const handleClose = () => {
  visible.value = false
}

// 获取状态标签类型
const getStatusTagType = (status: string) => {
  const typeMap: Record<string, string> = {
    unread: 'danger',
    read: 'success',
  }
  return typeMap[status] || 'info'
}

// 获取消息类型标签类型
const getMessageTypeTagType = (type: string) => {
  const typeMap: Record<string, string> = {
    all: 'success',
    students: 'warning',
    teachers: 'info',
    admins: 'danger',
    individual: 'primary',
    system_notice: 'primary',
    personal: 'success',
    reminder: 'info',
    announcement: 'warning',
    maintenance: 'danger',
  }
  return typeMap[type] || 'info'
}

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

// 获取表格行的CSS类名
const getRowClassName = ({ row }: { row: any }) => {
  // 只有未读的个人消息才添加蓝色背景
  // 条件：用户未读(is_read=false) 且 消息类型为个人消息 且 消息范围为个人 且 不是自己发送的消息
  if (!row.is_read && 
      row.message_type === 'personal' && 
      row.scope === 'individual' &&
      row.sender !== currentUser.value?.id) {  // 排除自己发送的消息
    return 'unread-personal-message'
  }
  return ''
}
</script>

<style scoped>
.message-list-dialog {
  :deep(.el-dialog__body) {
    padding: 20px;
  }
}

.search-section {
  margin-bottom: 20px;
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

@media (max-width: 768px) {
  .search-section {
    padding: 12px;
  }

  .message-list-section .pagination-container {
    text-align: center;
  }

  .message-list-dialog :deep(.el-select),
  .message-list-dialog :deep(.el-input),
  .message-list-dialog :deep(.el-date-editor) {
    width: 100% !important;
  }
}

.message-list-section .message-table {
  cursor: pointer;
}

.message-list-section .pagination-container {
  margin-top: 20px;
  text-align: right;
}

.message-detail {
  max-height: 500px;
  overflow-y: auto;
}

.message-content {
  margin-top: 20px;
}

.filter-tabs {
  margin-bottom: 15px;
}

.period-picker {
  margin-top: 10px;
}

.message-content h4 {
  margin-bottom: 10px;
  color: #303133;
}

.content-text {
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 4px;
  line-height: 1.6;
  white-space: pre-wrap;
}

.dialog-footer {
  text-align: right;
}

.form-tip {
  margin-top: 4px;
}

/* 未读个人消息的蓝色背景 */
:deep(.unread-personal-message) {
  background-color: #e6f7ff !important;
}

:deep(.unread-personal-message:hover) {
  background-color: #bae7ff !important;
}
</style>
