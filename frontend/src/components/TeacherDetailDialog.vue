<template>
  <el-dialog :model-value="visible" title="教师详情" width="800px" @close="handleClose">
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="8" animated />
    </div>

    <div v-else-if="displayTeacher" class="teacher-detail">
      <!-- 基本信息 -->
      <el-card class="info-card">
        <template #header>
          <div class="card-header">
            <span>基本信息</span>
            <el-tag :type="displayTeacher.is_active ? 'success' : 'danger'">
              {{ displayTeacher.is_active ? '正常' : '已禁用' }}
            </el-tag>
          </div>
        </template>

        <el-descriptions :column="isMobile ? 1 : 2" border>
          <el-descriptions-item label="工号">
            {{ displayTeacher.user_id }}
          </el-descriptions-item>
          <el-descriptions-item label="姓名">
            {{ displayTeacher.name }}
          </el-descriptions-item>
          <el-descriptions-item label="用户名">
            {{ displayTeacher.username }}
          </el-descriptions-item>
          <el-descriptions-item label="邮箱">
            {{ displayTeacher.email }}
          </el-descriptions-item>
          <el-descriptions-item label="工号" v-if="displayTeacher.teacher_id">
            {{ displayTeacher.teacher_id }}
          </el-descriptions-item>
          <el-descriptions-item label="部门" v-if="displayTeacher.department">
            {{ displayTeacher.department }}
          </el-descriptions-item>
          <el-descriptions-item label="职位" v-if="displayTeacher.position">
            {{ displayTeacher.position }}
          </el-descriptions-item>
          <el-descriptions-item label="最后登录">
            {{ displayTeacher.last_login ? formatDateTime(displayTeacher.last_login) : '从未登录' }}
          </el-descriptions-item>
          <el-descriptions-item label="注册时间">
            {{ formatDateTime(displayTeacher.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="更新时间">
            {{ formatDateTime(displayTeacher.updated_at) }}
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 统计信息 -->
      <el-card class="info-card">
        <template #header>
          <span>统计信息</span>
        </template>

        <el-row :gutter="12">
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ displayTeacher.approved_borrows || 0 }}</div>
              <div class="stat-label">已批准借用</div>
            </div>
          </el-col>
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ displayTeacher.pending_borrows || 0 }}</div>
              <div class="stat-label">待处理借用</div>
            </div>
          </el-col>
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ displayTeacher.active_days || 0 }}</div>
              <div class="stat-label">活跃天数</div>
            </div>
          </el-col>
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ displayTeacher.processing_efficiency || 0 }}h</div>
              <div class="stat-label">处理效率</div>
            </div>
          </el-col>
        </el-row>
      </el-card>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button v-if="isAdmin" type="primary" @click="handleEdit">编辑</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch, computed, onMounted, onUnmounted } from 'vue'
import { getTeacherDetail } from '../api/teachers'
import type { Teacher } from '../api/teachers'
import { TokenManager } from '../utils/auth'

interface Props {
  visible: boolean
  teacher: Teacher | null
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'edit', teacher: Teacher | null): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const loading = ref(false)
const teacherData = ref<Teacher | null>(null)

const isMobile = ref(false)
const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

const displayTeacher = computed(() => teacherData.value || props.teacher)

// 权限检查
const currentUser = ref(TokenManager.getUser())
const isAdmin = computed(() => {
  return currentUser.value?.roles?.some((role: any) => role.name === '管理员') || false
})

// 监听对话框显示
watch(
  () => props.visible,
  async visible => {
    if (visible && props.teacher) {
      await fetchTeacherDetail()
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

// 获取教师详情
const fetchTeacherDetail = async () => {
  if (!props.teacher) return

  loading.value = true
  try {
    teacherData.value = await getTeacherDetail(props.teacher.id)
  } catch (error) {
    console.error('获取教师详情失败:', error)
  } finally {
    loading.value = false
  }
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  teacherData.value = null
}

// 编辑教师信息
const handleEdit = () => {
  emit('edit', teacherData.value)
}

// 获取活跃天数
const _getActivityDays = (lastLogin: string | null) => {
  if (!lastLogin) return 0

  const now = new Date()
  const loginTime = new Date(lastLogin)
  const diffDays = Math.floor((now.getTime() - loginTime.getTime()) / (1000 * 60 * 60 * 24))
  return Math.max(0, diffDays)
}

// 获取处理效率
const _getApprovalRate = () => {
  if (!teacherData.value) return 0

  const total = (teacherData.value.approved_borrows || 0) + (teacherData.value.pending_borrows || 0)
  if (total === 0) return 100

  return Math.round(((teacherData.value.approved_borrows || 0) / total) * 100)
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

.teacher-detail {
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

.stat-item {
  text-align: center;
  padding: 20px;
  background-color: #f8f9fa;
  border-radius: 8px;
}

.stat-number {
  font-size: 24px;
  font-weight: bold;
  color: #409eff;
  margin-bottom: 8px;
  white-space: nowrap;
  word-break: keep-all;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

.dialog-footer {
  text-align: right;
}

@media (max-width: 768px) {
  .stat-item {
    padding: 12px;
  }

  .stat-number {
    font-size: 20px;
  }

  .dialog-footer {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .dialog-footer .el-button {
    width: 100%;
  }
}
</style>
