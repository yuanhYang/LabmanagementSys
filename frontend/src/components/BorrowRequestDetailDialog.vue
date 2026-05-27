<template>
  <el-dialog
    :model-value="visible"
    title="借用申请详情"
    width="900px"
    @update:model-value="handleUpdateVisible"
    @close="handleClose"
  >
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="6" animated />
    </div>

    <div v-else-if="props.request" class="request-detail">
      <!-- 申请基本信息 -->
      <el-card class="info-card">
        <template #header>
          <div class="card-header">
            <span>申请信息</span>
            <el-tag :type="getRequestStatusType(props.request.status)" size="small">
              {{ props.request.status_display }}
            </el-tag>
          </div>
        </template>

        <el-descriptions :column="isMobile ? 1 : 2" border>
          <el-descriptions-item label="申请ID">
            {{ props.request.request_id }}
          </el-descriptions-item>
          <el-descriptions-item label="申请状态">
            <el-tag :type="getRequestStatusType(props.request.status)" size="small">
              {{ props.request.status_display }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="申请时间">
            {{ formatDateTime(props.request.request_date) }}
          </el-descriptions-item>
          <el-descriptions-item label="处理时间" v-if="props.request.response_date">
            {{ formatDateTime(props.request.response_date) }}
          </el-descriptions-item>
          <el-descriptions-item label="借用时间标签" v-if="props.request.borrow_time_tag">
            <el-tag type="info" size="small">
              {{ props.request.borrow_time_tag }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 学生信息 -->
      <el-card class="student-card">
        <template #header>
          <span>申请学生信息</span>
        </template>

        <el-descriptions :column="isMobile ? 1 : 2" border>
          <el-descriptions-item label="学号">
            {{ props.request.student_id }}
          </el-descriptions-item>
          <el-descriptions-item label="姓名">
            {{ props.request.student_name }}
          </el-descriptions-item>
          <el-descriptions-item label="班级">
            {{ props.request.student_class || '未设置' }}
          </el-descriptions-item>
          <el-descriptions-item label="联系电话">
            {{ props.request.student_phone || '未设置' }}
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 设备信息 -->
      <el-card class="device-card">
        <template #header>
          <span>申请设备信息</span>
        </template>

        <el-descriptions :column="isMobile ? 1 : 2" border>
          <el-descriptions-item label="设备ID">
            {{ props.request.device_id }}
          </el-descriptions-item>
          <el-descriptions-item label="设备名称">
            {{ props.request.device_name }}
          </el-descriptions-item>
          <el-descriptions-item label="设备型号">
            {{ props.request.device_model || '未设置' }}
          </el-descriptions-item>
          <el-descriptions-item label="所属实验室">
            {{ props.request.device_lab || '未设置' }}
          </el-descriptions-item>
          <el-descriptions-item label="设备状态">
            <el-tag :type="getDeviceStatusType(props.request.device_status || '')" size="small">
              {{ props.request.device_status_display }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 借用时间安排 -->
      <el-card class="time-card">
        <template #header>
          <span>借用时间安排</span>
        </template>

        <el-descriptions :column="isMobile ? 1 : 2" border>
          <el-descriptions-item label="借用天数">
            <el-tag type="primary" size="large">
              {{
                calculateDuration(
                  props.request.expected_borrow_date,
                  props.request.expected_return_date
                )
              }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="归还日期">
            <el-tag type="success" size="large">
              {{ formatDate(props.request.expected_return_date) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="借用开始时间" :span="2">
            {{ formatDateTime(props.request.expected_borrow_date) }}
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 借用目的 -->
      <el-card class="purpose-card">
        <template #header>
          <span>借用目的</span>
        </template>

        <div class="purpose-content">
          {{ props.request.purpose }}
        </div>
      </el-card>

      <!-- 教师处理信息 -->
      <el-card
        v-if="props.request.teacher_response || props.request.teacher_name"
        class="teacher-card"
      >
        <template #header>
          <span>教师处理信息</span>
        </template>

        <el-descriptions :column="isMobile ? 1 : 2" border>
          <el-descriptions-item label="处理教师" v-if="props.request.teacher_name">
            {{ props.request.teacher_name }}
          </el-descriptions-item>
          <el-descriptions-item label="处理时间" v-if="props.request.response_date">
            {{ formatDateTime(props.request.response_date) }}
          </el-descriptions-item>
          <el-descriptions-item label="教师回复" v-if="props.request.teacher_response" :span="2">
            <div class="teacher-response">
              {{ props.request.teacher_response }}
            </div>
          </el-descriptions-item>
        </el-descriptions>
      </el-card>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button
          v-if="canApprove && props.request?.status === 'pending'"
          type="success"
          @click="handleApprove"
        >
          批准申请
        </el-button>
        <el-button
          v-if="canReject && props.request?.status === 'pending'"
          type="danger"
          @click="handleReject"
        >
          拒绝申请
        </el-button>
        <el-button
          v-if="canCancel && props.request?.status === 'pending'"
          type="warning"
          @click="handleCancel"
        >
          取消申请
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getCurrentUser } from '../api/auth'
import {
  approveBorrowRequest,
  rejectBorrowRequest,
  cancelBorrowRequest,
} from '../api/borrowRequests'
import type { BorrowRequest } from '../api/borrowRequests'
import type { User } from '../api/auth'

interface Props {
  visible: boolean
  request: BorrowRequest | null
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'approve', requestId: number): void
  (e: 'reject', requestId: number): void
  (e: 'cancel', requestId: number): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const loading = ref(false)
const currentUser = ref<User | null>(null)

const isMobile = ref(false)
const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

// 计算属性：是否可以批准/拒绝
const canApprove = computed(() => {
  if (!currentUser.value || !props.request) return false
  return (
    currentUser.value.is_superuser ||
    currentUser.value.roles.some(role =>
      ['管理员', '超级管理员', 'admin', '教师', 'teacher'].includes(role.name)
    )
  )
})

const canReject = computed(() => {
  return canApprove.value
})

// 计算属性：是否可以取消申请（只有学生本人可以取消待处理的申请）
const canCancel = computed(() => {
  if (!currentUser.value || !props.request) return false

  // 检查是否是学生用户
  const isStudent = currentUser.value.user_type === 'student' || 
    currentUser.value.roles.some(role => ['学生', 'student'].includes(role.name))

  // 检查是否是申请者本人
  const isOwner = currentUser.value.user_id === props.request.student_id

  return isStudent && isOwner && props.request.status === 'pending'
})

// 监听对话框显示
watch(
  () => props.visible,
  async visible => {
    if (visible) {
      await fetchCurrentUser()
    }
  }
)

// 获取当前用户信息
const fetchCurrentUser = async () => {
  try {
    currentUser.value = await getCurrentUser()
  } catch (error) {
    console.error('获取用户信息失败:', error)
  }
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
}

// 处理对话框显示状态更新
const handleUpdateVisible = (value: boolean) => {
  emit('update:visible', value)
}

// 批准申请
const handleApprove = async () => {
  if (!props.request) return

  try {
    await ElMessageBox.confirm(
      `确定要批准学生"${props.request.student_name}"的借用申请吗？`,
      '确认批准',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'success',
      }
    )

    await approveBorrowRequest(props.request.request_id, {
      response: '申请已批准',
      send_email_notification: true,
    })

    emit('approve', props.request.request_id)
    ElMessage.success('申请已批准')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批准申请失败:', error)
      ElMessage.error('操作失败')
    }
  }
}

// 拒绝申请
const handleReject = async () => {
  if (!props.request) return

  try {
    // 使用prompt输入拒绝理由
    const rejectReason = await ElMessageBox.prompt(
      `请输入拒绝学生"${props.request.student_name}"借用申请的理由：`,
      '拒绝申请',
      {
        confirmButtonText: '确定拒绝',
        cancelButtonText: '取消',
        inputType: 'textarea',
        inputPlaceholder: '请输入拒绝理由（可选）',
        inputValidator: value => {
          // 允许空值，但如果有值则至少3个字符
          if (value && value.trim().length < 3) {
            return '拒绝理由至少需要3个字符'
          }
          return true
        },
      }
    )

    await rejectBorrowRequest(props.request.request_id, {
      reject_reason: rejectReason.value || '',
      send_email_notification: true,
    })

    emit('reject', props.request.request_id)
    ElMessage.success('申请已拒绝')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('拒绝申请失败:', error)
      ElMessage.error('操作失败')
    }
  }
}

// 取消申请
const handleCancel = async () => {
  if (!props.request) return

  try {
    await ElMessageBox.confirm(`确定要取消借用申请吗？`, '确认取消', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await cancelBorrowRequest(props.request.request_id)

    emit('cancel', props.request.request_id)
    ElMessage.success('申请已取消')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('取消申请失败:', error)
      ElMessage.error('操作失败')
    }
  }
}

// 获取借用请求状态类型
const getRequestStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
    cancelled: 'info',
  }
  return typeMap[status] || 'info'
}

// 获取设备状态类型
const getDeviceStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    available: 'success',
    borrowed: 'warning',
    maintenance: 'info',
    damaged: 'danger',
    retired: 'info',
  }
  return typeMap[status] || 'info'
}

// 计算借用时长
const calculateDuration = (startDate: string, endDate: string) => {
  const start = new Date(startDate)
  const end = new Date(endDate)
  const diffMs = end.getTime() - start.getTime()
  const diffDays = Math.ceil(diffMs / (1000 * 60 * 60 * 24))

  return `${diffDays}天`
}

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

// 格式化日期（只显示日期）
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

// 初始化
fetchCurrentUser()

onMounted(() => {
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})
</script>

<style scoped>
.loading-container {
  padding: 20px;
}

.request-detail {
  max-height: 70vh;
  overflow-y: auto;
}

.info-card,
.student-card,
.device-card,
.time-card,
.purpose-card,
.teacher-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.purpose-content {
  padding: 16px 0;
  line-height: 1.6;
  color: #606266;
  white-space: pre-wrap;
  word-break: break-word;
}

.teacher-response {
  padding: 12px;
  background-color: #f5f7fa;
  border-radius: 4px;
  line-height: 1.6;
  color: #606266;
  white-space: pre-wrap;
  word-break: break-word;
}

.dialog-footer {
  text-align: right;
}
</style>
