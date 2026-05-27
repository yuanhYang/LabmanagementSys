<template>
  <el-dialog
    :model-value="visible"
    title="学生详情"
    width="800px"
    @update:model-value="handleModelValueUpdate"
    @close="handleClose"
  >
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="8" animated />
    </div>

    <div v-else-if="props.student" class="student-detail">
      <!-- 基本信息 -->
      <el-card class="info-card">
        <template #header>
          <div class="card-header">
            <span>基本信息</span>
            <el-tag :type="getStatusType(props.student.status)">
              {{ getStatusDisplay(props.student.status) }}
            </el-tag>
          </div>
        </template>

        <el-descriptions :column="isMobile ? 1 : 2" border>
          <el-descriptions-item label="学号">
            {{ props.student.student_id }}
          </el-descriptions-item>
          <el-descriptions-item label="姓名">
            {{ props.student.name }}
          </el-descriptions-item>
          <el-descriptions-item label="性别">
            {{ props.student.gender_display || (props.student.gender === 'M' ? '男' : '女') }}
          </el-descriptions-item>
          <el-descriptions-item label="出生日期">
            {{ props.student.birth_date ? formatDate(props.student.birth_date) : '未设置' }}
          </el-descriptions-item>
          <el-descriptions-item label="班级">
            {{ props.student.class_no }}
          </el-descriptions-item>
          <el-descriptions-item label="联系电话">
            {{ props.student.telephone || '未设置' }}
          </el-descriptions-item>
          <el-descriptions-item label="邮箱">
            {{ props.student.email || props.student.email_display || '未设置' }}
          </el-descriptions-item>
          <el-descriptions-item label="用户名">
            {{ props.student.username || '未设置' }}
          </el-descriptions-item>
          <el-descriptions-item label="所属学院">
            {{ props.student.college_name || '未分配' }}
          </el-descriptions-item>
          <el-descriptions-item label="入学日期">
            {{ props.student.in_date ? formatDate(props.student.in_date) : '未设置' }}
          </el-descriptions-item>
          <el-descriptions-item label="地址">
            {{ props.student.address || '未设置' }}
          </el-descriptions-item>
          <el-descriptions-item label="最后登录">
            {{ props.student.last_login ? formatDateTime(props.student.last_login) : '从未登录' }}
          </el-descriptions-item>
          <el-descriptions-item label="账户状态">
            <el-tag :type="props.student.is_active ? 'success' : 'danger'">
              {{ props.student.is_active ? '激活' : '未激活' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="用户状态">
            <el-tag :type="getStatusType(props.student.user_status)">
              {{ getStatusDisplay(props.student.user_status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="学生状态">
            <el-tag :type="getStatusType(props.student.status)">
              {{ getStatusDisplay(props.student.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="借用次数">
            {{ props.student.borrow_count || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="总借用次数">
            {{ props.student.total_borrows || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="逾期次数">
            {{ props.student.overdue_count || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatDateTime(props.student.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="更新时间">
            {{ formatDateTime(props.student.updated_at) }}
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 当前借用设备 -->
      <el-card
        v-if="props.student.current_borrows && props.student.current_borrows.length > 0"
        class="info-card"
      >
        <template #header>
          <span>当前借用设备</span>
        </template>

        <el-table :data="props.student.current_borrows" stripe>
          <el-table-column prop="device_name" label="设备名称" width="150" />
          <el-table-column prop="device_model" label="设备型号" width="120" />
          <el-table-column prop="borrow_date" label="借用日期" width="120">
            <template #default="{ row }">
              {{ formatDate(row.borrow_date) }}
            </template>
          </el-table-column>
          <el-table-column prop="expected_return_date" label="预期归还" width="120">
            <template #default="{ row }">
              {{ formatDate(row.expected_return_date) }}
            </template>
          </el-table-column>
          <el-table-column prop="status_display" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="getStudentStatusType(row.status)" size="small">
                {{ row.status_display }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button v-if="isAdmin" @click="handleResetPassword">重置密码</el-button>
        <el-button v-if="isAdmin" type="primary" @click="handleEdit">编辑</el-button>
        <el-button v-if="!isAdmin" type="primary" @click="handleEditProfile">
          编辑个人信息
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getCurrentUser } from '../api/auth'
import { setStudentLoginPassword } from '../api/students'
import type { Student } from '../api/students'
import type { User } from '../api/auth'

interface Props {
  visible: boolean
  student: Student | null
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'edit', student: Student | null): void
  (e: 'editProfile'): void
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

// 计算属性：是否为管理员或教师
const isAdmin = computed(() => {
  if (!currentUser.value) return false
  return (
    currentUser.value.is_superuser ||
    currentUser.value.roles.some(role =>
      ['管理员', '超级管理员', 'admin', '教师', 'teacher'].includes(role.name)
    )
  )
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

// 处理model-value更新
const handleModelValueUpdate = (value: boolean) => {
  emit('update:visible', value)
}

// 编辑学生
const handleEdit = () => {
  emit('edit', props.student)
}

// 编辑个人信息（学生用户）
const handleEditProfile = () => {
  emit('editProfile')
}

const handleResetPassword = async () => {
  if (!isAdmin.value || !props.student) return
  try {
    await ElMessageBox.confirm('确定要将该学生密码重置为默认密码吗？', '重置密码', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    const res = await setStudentLoginPassword(props.student.id, { reset_default: true })
    ElMessage.success(res.message || '密码已重置')
  } catch (e) {
    if (e !== 'cancel') {
      console.error('重置学生密码失败:', e)
      ElMessage.error('重置密码失败')
    }
  }
}

// 获取状态类型
const getStatusType = (status: string) => {
  const statusMap: Record<string, string> = {
    normal: 'success',
    frozen: 'warning',
    banned: 'danger',
  }
  return statusMap[status] || 'info'
}

// 获取状态显示文本
const getStatusDisplay = (status: string) => {
  const statusMap: Record<string, string> = {
    normal: '正常',
    frozen: '冻结',
    banned: '禁用',
  }
  return statusMap[status] || status
}

// 获取学生状态类型
const getStudentStatusType = (status: string) => {
  const statusMap: Record<string, string> = {
    borrowed: 'warning',
    returned: 'success',
    overdue: 'danger',
    lost: 'info',
  }
  return statusMap[status] || 'info'
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

onMounted(() => {
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})

// 初始化
fetchCurrentUser()
</script>

<style scoped>
.loading-container {
  padding: 20px;
}

.student-detail {
  max-height: 70vh;
  overflow-y: auto;
}

.info-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.dialog-footer {
  text-align: right;
}
</style>
