<template>
  <div class="message-management">
    <!-- 搜索和操作区域 -->
    <el-card class="search-card">
      <el-form :model="searchForm" inline>
        <el-form-item label="分组">
          <el-select v-model="searchForm.message_type" placeholder="选择分组" clearable>
            <el-option label="全部" value="" />
            <el-option label="发给我的" value="received" />
            <el-option label="我发送的" value="sent" />
          </el-select>
        </el-form-item>
        <el-form-item label="消息状态">
          <el-select v-model="searchForm.status" placeholder="选择消息状态" clearable>
            <el-option label="全部" value="" />
            <el-option label="未读" value="unread" />
            <el-option label="已读" value="read" />
            <el-option label="已归档" value="archived" />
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
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 消息列表 -->
    <el-card class="list-card">
      <template #header>
        <div class="card-header">
          <span>消息列表</span>
          <div class="header-actions">
            <el-button type="text" @click="markAllAsRead" :disabled="!hasUnreadMessages">
              <el-icon><Check /></el-icon>
              全部标记为已读
            </el-button>
            <el-button type="text" @click="refreshMessages">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="messageList"
        stripe
        @row-click="handleRowClick"
        class="message-table"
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
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button-group>
              <el-button size="small" @click.stop="handleView(row)">
                <el-icon><View /></el-icon>
                查看
              </el-button>
              <el-button
                v-if="!row.is_read && canMarkAsRead(row)"
                size="small"
                type="success"
                @click.stop="handleMarkAsRead(row)"
              >
                <el-icon><Check /></el-icon>
                已读
              </el-button>
              <el-button
                v-if="row.status !== 'archived'"
                size="small"
                type="warning"
                @click.stop="handleArchive(row)"
              >
                <el-icon><Folder /></el-icon>
                归档
              </el-button>
              <el-button size="small" type="danger" @click.stop="handleDelete(row)">
                <el-icon><Delete /></el-icon>
                删除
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
    </el-card>

    <!-- 消息详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      :title="`消息详情 - ${currentMessage?.subject}`"
      width="720px"
      @close="handleCloseDetail"
    >
      <div v-if="currentMessage" class="message-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="发送者">
            {{ currentMessage.sender_name }}
          </el-descriptions-item>
          <el-descriptions-item label="接收者">
            {{ currentMessage.scope !== 'individual' ? currentMessage.scope_display : currentMessage.recipient_name }}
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

        <!-- 群发/范围通知：每人已读明细（发送者或管理员可查） -->
        <div v-if="currentMessage.scope !== 'individual'" class="read-receipts">
          <h4>阅读情况</h4>
          <el-skeleton v-if="readReceiptsLoading" :rows="3" animated />
          <template v-else-if="readReceiptsData">
            <p class="read-receipts__summary">
              预计受众：{{ readReceiptsData.audience_expected ?? '—' }}，已读
              {{ readReceiptsData.read_count }}
              <template v-if="readReceiptsData.unread_estimate != null">
                ，未读约 {{ readReceiptsData.unread_estimate }}
              </template>
            </p>
            <el-alert
              v-if="readReceiptsData.reads_truncated"
              type="info"
              show-icon
              :closable="false"
              class="read-receipts__hint"
            >
              仅展示前 {{ readReceiptsData.reads.length }} 条记录，总数 {{ readReceiptsData.read_count }}
            </el-alert>
            <el-table :data="readReceiptsData.reads" max-height="280" size="small" stripe border>
              <el-table-column prop="user_name" label="用户" min-width="120" show-overflow-tooltip />
              <el-table-column label="阅读时间" min-width="180">
                <template #default="{ row }">
                  {{ formatDateTime(row.read_at) }}
                </template>
              </el-table-column>
            </el-table>
          </template>
          <el-empty v-else description="暂无阅读明细或无权查看" :image-size="64" />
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
            v-if="currentMessage?.status !== 'archived'"
            type="warning"
            @click="currentMessage && handleArchive(currentMessage)"
          >
            归档
          </el-button>
          <el-button
            v-if="currentMessage && canRecallMessage(currentMessage)"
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
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Edit, Check, View, Folder, Delete } from '@element-plus/icons-vue'
import ComposeMessageDialog from './ComposeMessageDialog.vue'
import {
  getMessages,
  deleteMessage,
  markMessageAsRead,
  markAllMessagesAsRead,
  archiveMessage,
  recallMessage,
  getMessageReadReceipts,
} from '../api/messages'
import { getCurrentUser } from '../api/auth'
import type { Message, MessageReadReceiptsResponse } from '../api/messages'
import type { User } from '../api/auth'

// 响应式数据
const loading = ref(false)
const messageList = ref<Message[]>([])
const currentMessage = ref<Message | null>(null)
const detailDialogVisible = ref(false)
const composeDialogVisible = ref(false)

/** 群发消息阅读明细 */
const readReceiptsLoading = ref(false)
const readReceiptsData = ref<MessageReadReceiptsResponse | null>(null)

// 当前用户
const currentUser = ref<User | null>(null)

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

// 与 canMarkAsRead 一致：群发为 published 时 status 不是 unread，仍以 is_read 为准
const shouldShowMarkAsReadButton = computed(() => {
  const m = currentMessage.value
  if (!m || !currentUser.value || m.is_read) return false
  return canMarkAsRead(m)
})

const canMarkAsRead = (message: Message) => {
  if (!currentUser.value) return false

  // 发送者查看自己的消息不允许标记已读
  if (message.sender === currentUser.value.id) return false

  // 接收者可标记
  if (message.recipient === currentUser.value.id) return true

  // 范围消息（通知类）：后端按 scope 校验；管理员/教师不可对他人私信标记，仅可参与群发已读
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
      page: pagination.page,
      page_size: pagination.pageSize,
      message_type: undefined,
      status: searchForm.status || undefined,
      search: searchForm.keyword || undefined,
      exclude_message_type: 'borrow_request',
    }

    if (searchForm.message_type === 'sent') {
      params.sent = 'true'
    } else if (searchForm.message_type === 'received') {
      params.sent = 'false'
    }

    const response = await getMessages(params)
    messageList.value = response.results
    pagination.total = response.count
  } catch (error) {
    console.error('获取消息列表失败:', error)
    ElMessage.error('获取消息列表失败')
  } finally {
    loading.value = false
  }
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

// 刷新
const refreshMessages = () => {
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

/** 加载群发/范围通知的阅读明细 */
const loadReadReceipts = async (message: Message) => {
  if (message.scope === 'individual') {
    readReceiptsData.value = null
    return
  }
  readReceiptsLoading.value = true
  readReceiptsData.value = null
  try {
    readReceiptsData.value = await getMessageReadReceipts(message.message_id)
  } catch (e) {
    console.error('获取阅读明细失败:', e)
    readReceiptsData.value = null
  } finally {
    readReceiptsLoading.value = false
  }
}

// 查看消息
const handleView = (message: Message) => {
  currentMessage.value = message
  detailDialogVisible.value = true
  void loadReadReceipts(message)

  // 未读且有权标记时自动已读（群发 status 常为 published，不能用 status===unread 判断）
  if (!message.is_read && canMarkAsRead(message)) {
    handleMarkAsRead(message)
  }
}

// 标记为已读（成功后重新拉列表：管理员代读时数据库 status 可能仍为 unread，避免乐观更新写错）
const handleMarkAsRead = async (message: Message) => {
  try {
    await markMessageAsRead(message.message_id)
    ElMessage.success('消息已标记为已读')
    await fetchMessages()
    if (currentMessage.value?.message_id === message.message_id && message.scope !== 'individual') {
      await loadReadReceipts(message)
    }
  } catch (error) {
    console.error('标记消息为已读失败:', error)
    ElMessage.error((error as any)?.response?.data?.message || '操作失败')
  }
}

// 归档消息
const handleArchive = async (message: Message) => {
  try {
    await ElMessageBox.confirm('确定要归档这条消息吗？', '确认归档', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await archiveMessage(message.message_id)
    message.status = 'archived'
    message.status_display = '已归档'
    ElMessage.success('消息已归档')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('归档消息失败:', error)
      ElMessage.error('操作失败')
    }
  }
}

// 删除消息
const handleDelete = async (message: Message) => {
  try {
    await ElMessageBox.confirm('确定要删除这条消息吗？删除后无法恢复。', '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await deleteMessage(message.message_id)
    ElMessage.success('消息已删除')
    fetchMessages()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除消息失败:', error)
      ElMessage.error('操作失败')
    }
  }
}

// 全部标记为已读
const markAllAsRead = async () => {
  try {
    await markAllMessagesAsRead()

    const unreadMessages = messageList.value.filter(msg => !msg.is_read && canMarkAsRead(msg))
    unreadMessages.forEach(message => {
      message.status = 'read'
      message.status_display = '已读'
      message.is_read = true
    })

    ElMessage.success('所有消息已标记为已读')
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
  readReceiptsData.value = null
}


// 获取状态标签类型
const getStatusTagType = (status: string) => {
  const typeMap: Record<string, string> = {
    unread: 'danger',
    read: 'success',
    archived: 'info',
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
const getRowClassName = ({ row }: { row: Message }) => {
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

// 初始化
onMounted(() => {
  fetchCurrentUser()
  fetchMessages()
})
</script>

<style scoped>
.message-management {
  padding: 0;
  height: 100%;
  width: 100%;
  overflow-y: auto;
}

.search-card,
.list-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.message-table {
  cursor: pointer;
}

.pagination-container {
  margin-top: 20px;
  text-align: right;
}

@media (max-width: 768px) {
  .card-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }

  .header-actions {
    width: 100%;
    flex-wrap: wrap;
  }

  .pagination-container {
    text-align: center;
  }
}

.message-detail {
  max-height: 500px;
  overflow-y: auto;
}

.message-content {
  margin-top: 20px;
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

.read-receipts {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.read-receipts h4 {
  margin-bottom: 12px;
  color: #303133;
}

.read-receipts__summary {
  margin: 0 0 12px;
  font-size: 14px;
  color: #606266;
}

.read-receipts__hint {
  margin-bottom: 10px;
}

.dialog-footer {
  text-align: right;
}

/* 未读个人消息的蓝色背景 */
:deep(.unread-personal-message) {
  background-color: #e6f7ff !important;
}

:deep(.unread-personal-message:hover) {
  background-color: #bae7ff !important;
}
</style>
