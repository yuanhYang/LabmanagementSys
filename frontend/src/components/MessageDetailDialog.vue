<template>
  <el-dialog
    :model-value="visible"
    title="消息详情"
    width="800px"
    @update:model-value="handleUpdateVisible"
    @close="handleClose"
  >
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="5" animated />
    </div>

    <div v-else-if="props.message" class="message-detail">
      <!-- 消息基本信息 -->
      <el-card class="info-card">
        <template #header>
          <div class="card-header">
            <span>消息信息</span>
            <el-tag :type="getMessageTypeTagType(getTypeKeyForDisplay(props.message))" size="small">
              {{ getTypeLabelForDisplay(props.message) }}
            </el-tag>
          </div>
        </template>

        <el-descriptions :column="isMobile ? 1 : 2" border>
          <el-descriptions-item label="消息ID">
            {{ props.message.message_id }}
          </el-descriptions-item>
          <el-descriptions-item label="消息类型">
            {{ getTypeLabelForDisplay(props.message) }}
          </el-descriptions-item>
          <el-descriptions-item label="发送者">
            {{ props.message.sender_name }}
          </el-descriptions-item>
          <el-descriptions-item label="接收者">
            {{ props.message.recipient_name || '全站通知' }}
          </el-descriptions-item>
          <el-descriptions-item label="消息范围">
            {{ getScopeDisplay(props.message.scope) }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusType(isReadForDisplay(props.message) ? 'read' : 'unread')" size="small">
              {{ isReadForDisplay(props.message) ? '已读' : '未读' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="发送时间">
            {{ formatDateTime(props.message.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="发布时间" v-if="props.message.published_at">
            {{ formatDateTime(props.message.published_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="过期时间" v-if="props.message.expires_at">
            {{ formatDateTime(props.message.expires_at) }}
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 消息内容 -->
      <el-card class="content-card">
        <template #header>
          <span>消息内容</span>
        </template>

        <div class="message-content">
          <h3 class="message-subject">{{ props.message.subject }}</h3>
          <div class="message-body">
            {{ props.message.content }}
          </div>
        </div>
      </el-card>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button v-if="canDeleteMessage" type="danger" @click="handleDelete" :loading="deleting">
          删除消息
        </el-button>
        <el-button
          v-if="!props.message?.is_read && canMarkAsRead"
          type="primary"
          @click="handleMarkAsRead"
        >
          标记为已读
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { markMessageAsRead, deleteMessage } from '../api/messages'
import { getCurrentUser } from '../api/auth'
import type { Message } from '../api/messages'
import type { User } from '../api/auth'

interface Props {
  visible: boolean
  message: Message | null
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'message-read', messageId: number): void
  (e: 'message-deleted', messageId: number): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const loading = ref(false)
const _markingRead = ref(false)
const deleting = ref(false)
const currentUser = ref<User | null>(null)

const isMobile = ref(false)
const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

// 获取当前用户信息
const fetchCurrentUser = async () => {
  try {
    const user = await getCurrentUser()
    currentUser.value = user
  } catch (error) {
    console.error('获取用户信息失败:', error)
  }
}

// 监听对话框显示
watch(
  () => props.visible,
  async visible => {
    if (visible) {
      await fetchCurrentUser()
      // 只有接收者查看消息时才自动标记为已读
      if (
        props.message &&
        !props.message.is_read &&
        currentUser.value &&
        props.message.recipient === currentUser.value.id
      ) {
        await handleMarkAsRead()
      }
    }
  }
)

onMounted(() => {
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
}

// 处理对话框显示状态更新
const handleUpdateVisible = (value: boolean) => {
  emit('update:visible', value)
}

// 标记为已读
const handleMarkAsRead = async () => {
  if (!props.message) return

  try {
    await markMessageAsRead(props.message.message_id)
    emit('message-read', props.message.message_id)
    ElMessage.success('消息已标记为已读')
  } catch (error: any) {
    console.error('标记消息为已读失败:', error)
    // 如果是发送方查看自己的消息，不显示错误提示
    if (error.response?.data?.message?.includes('发送方查看自己的邮件不会更改已读状态')) {
      return
    }
    ElMessage.error('操作失败')
  }
}

// 计算是否可以删除消息
const canDeleteMessage = computed(() => {
  if (!props.message || !currentUser.value) return false

  // 检查用户角色
  const userRoles = currentUser.value.roles || []
  const isStudent = userRoles.some((role: any) => ['学生', 'student'].includes(role.name))

  // 学生不能删除任何消息
  if (isStudent) {
    return false
  }

  // 管理员可以删除任何消息
  if (
    currentUser.value.is_superuser ||
    userRoles.some((role: any) => ['管理员', 'admin'].includes(role.name))
  ) {
    return true
  }

  // 非学生用户（教师等）可以删除自己发送的消息
  if (props.message.sender === currentUser.value.id) {
    return true
  }

  return false
})

// 计算是否可以标记消息为已读
const canMarkAsRead = computed(() => {
  if (!props.message || !currentUser.value) return false

  // 如果是个人消息且当前用户是发送者，则不能标记为已读
  if (props.message.message_type === 'personal' && 
      props.message.sender === currentUser.value.id) {
    return false
  }

  // 检查用户角色
  const userRoles = currentUser.value.roles || []
  const isStudent = userRoles.some((role: any) => ['学生', 'student'].includes(role.name))

  // 学生只能标记个人消息为已读
  if (isStudent) {
    return props.message.scope === 'individual' && props.message.recipient === currentUser.value.id
  }

  // 管理员和教师可以标记任何消息为已读
  return true
})

// 与后端一致：发送方 is_read 表示「对方是否已读」，不再强制显示为已读
const isReadForDisplay = (message: Message) => {
  return !!message.is_read
}

const getTypeLabelForDisplay = (message: Message) => {
  if (message.scope !== 'individual') return getScopeDisplay(message.scope)
  return message.message_type_display
}

const getTypeKeyForDisplay = (message: Message) => {
  if (message.scope !== 'individual') return message.scope
  return message.message_type
}

// 删除消息
const handleDelete = async () => {
  if (!props.message) return

  try {
    await ElMessageBox.confirm('确定要删除这条消息吗？删除后无法恢复。', '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    deleting.value = true
    await deleteMessage(props.message.message_id)
    ElMessage.success('消息已删除')
    emit('message-deleted', props.message.message_id)
    emit('update:visible', false)
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('删除消息失败:', error)
      ElMessage.error('删除消息失败')
    }
  } finally {
    deleting.value = false
  }
}

// 获取消息类型标签类型
const getMessageTypeTagType = (messageType: string) => {
  const typeMap: Record<string, string> = {
    all: 'success',
    students: 'warning',
    teachers: 'info',
    admins: 'danger',
    individual: 'primary',
    borrow_request: 'warning',
    system_notice: 'info',
    personal: 'primary',
    reminder: 'warning',
    announcement: 'success',
    maintenance: 'danger',
  }
  return typeMap[messageType] || 'info'
}

// 获取状态类型
const getStatusType = (status: string) => {
  const statusMap: Record<string, string> = {
    unread: 'warning',
    read: 'success',
    archived: 'info',
    draft: 'info',
    published: 'success',
  }
  return statusMap[status] || 'info'
}

// 获取状态显示文本
const getStatusDisplay = (status: string) => {
  const statusMap: Record<string, string> = {
    unread: '未读',
    read: '已读',
    archived: '已归档',
    draft: '草稿',
    published: '已发布',
  }
  return statusMap[status] || status
}

// 获取范围显示文本
const getScopeDisplay = (scope: string) => {
  const scopeMap: Record<string, string> = {
    all: '全站通知',
    students: '学生通知',
    teachers: '教师通知',
    admins: '管理员通知',
    individual: '个人消息',
  }
  return scopeMap[scope] || scope
}

// 获取借用请求状态类型
const _getRequestStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
    cancelled: 'info',
  }
  return typeMap[status] || 'info'
}

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}
</script>

<style scoped>
.loading-container {
  padding: 20px;
}

.message-detail {
  max-height: 70vh;
  overflow-y: auto;
}

.info-card,
.content-card,
.related-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.message-content {
  padding: 16px 0;
}

.message-subject {
  margin: 0 0 16px 0;
  color: #303133;
  font-size: 18px;
  font-weight: 600;
}

.message-body {
  line-height: 1.6;
  color: #606266;
  white-space: pre-wrap;
  word-break: break-word;
}

.dialog-footer {
  text-align: right;
}
</style>
