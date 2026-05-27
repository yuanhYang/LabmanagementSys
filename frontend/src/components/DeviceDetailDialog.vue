<template>
  <el-dialog :model-value="visible" title="设备详情" width="1000px" @close="handleClose">
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="10" animated />
    </div>

    <div v-else-if="deviceDetail" class="device-detail">
      <!-- 设备基本信息 -->
      <el-card class="info-card">
        <template #header>
          <div class="card-header">
            <span>设备基本信息</span>
            <el-tag :type="getStatusType(deviceDetail.device.status)">
              {{ deviceDetail.device.status_display }}
            </el-tag>
          </div>
        </template>

        <el-descriptions :column="isMobile ? 1 : 2" border>
          <el-descriptions-item label="设备ID">
            {{ deviceDetail.device.device_id }}
          </el-descriptions-item>
          <el-descriptions-item label="设备名称">
            {{ deviceDetail.device.name }}
          </el-descriptions-item>
          <el-descriptions-item label="设备型号">
            {{ deviceDetail.device.model }}
          </el-descriptions-item>
          <el-descriptions-item label="所属实验室">
            {{ deviceDetail.device.lab_name }}
          </el-descriptions-item>
          <el-descriptions-item label="实验室位置">
            {{ deviceDetail.device.lab_location }}
          </el-descriptions-item>
          <el-descriptions-item label="购买日期">
            {{ formatDate(deviceDetail.device.purchase_date) }}
          </el-descriptions-item>
          <el-descriptions-item label="借用次数">
            {{ deviceDetail.statistics.total_borrows }}
          </el-descriptions-item>
          <el-descriptions-item label="维护次数">
            {{ deviceDetail.statistics.maintenance_count }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatDateTime(deviceDetail.device.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="更新时间">
            {{ formatDateTime(deviceDetail.device.updated_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="设备描述" :span="2">
            {{ deviceDetail.device.description || '无' }}
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 当前借用信息 -->
      <el-card v-if="deviceDetail.current_borrow" class="info-card">
        <template #header>
          <div class="card-header">
            <span>当前借用信息</span>
            <el-tag type="warning">借用中</el-tag>
          </div>
        </template>

        <el-alert
          :title="`设备当前被 ${deviceDetail.current_borrow.student_name} 借用`"
          type="warning"
          :closable="false"
        >
          <template #default>
            <div class="borrow-info">
              <p>
                <strong>学生姓名:</strong>
                {{ deviceDetail.current_borrow.student_name }}
              </p>
              <p>
                <strong>学号:</strong>
                {{ deviceDetail.current_borrow.student_id }}
              </p>
              <p>
                <strong>班级:</strong>
                {{ deviceDetail.current_borrow.student_class }}
              </p>
              <p>
                <strong>借用日期:</strong>
                {{ formatDateTime(deviceDetail.current_borrow.borrow_date) }}
              </p>
              <p>
                <strong>预期归还:</strong>
                {{ formatDateTime(deviceDetail.current_borrow.expected_return_date) }}
              </p>
              <p>
                <strong>登记教师:</strong>
                {{ deviceDetail.current_borrow.registered_by_name }}
              </p>
              <p v-if="deviceDetail.current_borrow.notes">
                <strong>备注:</strong>
                {{ deviceDetail.current_borrow.notes }}
              </p>
            </div>
          </template>
        </el-alert>
      </el-card>

      <!-- 借用统计 -->
      <el-card class="info-card">
        <template #header>
          <span>借用统计</span>
        </template>

        <el-row :gutter="12">
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ deviceDetail.statistics.total_borrows }}</div>
              <div class="stat-label">总借用次数</div>
            </div>
          </el-col>
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ deviceDetail.statistics.current_borrows }}</div>
              <div class="stat-label">当前借用</div>
            </div>
          </el-col>
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ deviceDetail.statistics.returned_borrows }}</div>
              <div class="stat-label">已归还</div>
            </div>
          </el-col>
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ deviceDetail.statistics.overdue_borrows }}</div>
              <div class="stat-label">逾期记录</div>
            </div>
          </el-col>
        </el-row>
      </el-card>

      <!-- 借用历史 -->
      <el-card class="info-card">
        <template #header>
          <span>借用历史</span>
        </template>

        <el-table :data="deviceDetail.borrow_history" stripe style="width: 100%">
          <el-table-column prop="student_name" label="学生姓名" width="120" />
          <el-table-column prop="student_id" label="学号" width="100" />
          <el-table-column prop="borrow_date" label="借用日期" width="150">
            <template #default="{ row }">
              {{ formatDateTime(row.borrow_date) }}
            </template>
          </el-table-column>
          <el-table-column prop="expected_return_date" label="预期归还" width="150">
            <template #default="{ row }">
              {{ formatDateTime(row.expected_return_date) }}
            </template>
          </el-table-column>
          <el-table-column prop="return_date" label="实际归还" width="150">
            <template #default="{ row }">
              {{ row.return_date ? formatDateTime(row.return_date) : '未归还' }}
            </template>
          </el-table-column>
          <el-table-column prop="status_display" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)" size="small">
                {{ row.status_display }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="registered_by_name" label="登记教师" width="120" />
        </el-table>
      </el-card>

      <!-- 维护历史 -->
      <el-card v-if="deviceDetail.maintenance_history.length > 0" class="info-card">
        <template #header>
          <span>维护历史</span>
        </template>

        <el-table :data="deviceDetail.maintenance_history" stripe>
          <el-table-column prop="maintenance_date" label="维护日期" width="150">
            <template #default="{ row }">
              {{ formatDateTime(row.maintenance_date) }}
            </template>
          </el-table-column>
          <el-table-column prop="content" label="维护内容" min-width="200" />
          <el-table-column prop="personnel" label="维护人员" width="120" />
          <el-table-column prop="cost" label="费用" width="100">
            <template #default="{ row }">
              {{ row.cost ? `¥${row.cost}` : '无' }}
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button
          v-if="
            isStudent &&
            !isAdminOrTeacher &&
            deviceDetail?.device.status === 'available' &&
            !isUserFrozen
          "
          type="success"
          @click="handleBorrowRequest"
        >
          申请借用
        </el-button>
        <el-button
          v-if="
            isStudent &&
            !isAdminOrTeacher &&
            deviceDetail?.device.status === 'available' &&
            isUserFrozen
          "
          type="info"
          disabled
        >
          已被冻结
        </el-button>
        <el-button v-if="isAdminOrTeacher" type="primary" @click="handleEdit">编辑设备</el-button>
      </div>
    </template>
  </el-dialog>

  <!-- 借用请求对话框 -->
  <BorrowRequestDialog
    v-model:visible="borrowRequestDialogVisible"
    :device="deviceDetail?.device"
    @success="handleBorrowRequestSuccess"
  />
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { getDeviceDetailInfo } from '../api/devices'
import { getCurrentUser } from '../api/auth'
import { defineAsyncComponent } from 'vue'
const props = defineProps<Props>()
const emit = defineEmits<Emits>()
const BorrowRequestDialog = defineAsyncComponent(() => import('./BorrowRequestDialog.vue'))
import type { Device as _Device } from '../api/devices'
import type { User } from '../api/auth'

interface Props {
  visible: boolean
  deviceId: number | null
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'edit', deviceId: number): void
  (e: 'borrow', deviceId: number): void
}

// 响应式数据
const loading = ref(false)
const deviceDetail = ref<any>(null)
const currentUser = ref<User | null>(null)
const borrowRequestDialogVisible = ref(false)

const isMobile = ref(false)
const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

// 计算属性：是否为管理员或教师
const isAdminOrTeacher = computed(() => {
  if (!currentUser.value) return false
  return (
    currentUser.value.is_superuser ||
    currentUser.value.roles.some(role =>
      ['管理员', '超级管理员', '教师', 'admin', 'teacher'].includes(role.name)
    )
  )
})

// 计算属性：是否为学生
const isStudent = computed(() => {
  if (!currentUser.value) return false
  // 优先使用user_type字段判断用户类型
  if (currentUser.value.user_type) {
    return currentUser.value.user_type === 'student'
  }
  // 如果没有user_type字段，则通过角色判断
  return currentUser.value.roles.some(role => ['学生', 'student'].includes(role.name))
})

// 计算属性：用户是否被冻结
const isUserFrozen = computed(() => {
  if (!currentUser.value) return false
  return currentUser.value.status === 'frozen'
})

// 监听对话框显示
watch(
  () => props.visible,
  async visible => {
    if (visible && props.deviceId) {
      await fetchDeviceDetail()
    }
  }
)

// 获取设备详情
const fetchDeviceDetail = async () => {
  if (!props.deviceId) return

  loading.value = true
  try {
    deviceDetail.value = await getDeviceDetailInfo(props.deviceId)
  } catch (error) {
    console.error('获取设备详情失败:', error)
  } finally {
    loading.value = false
  }
}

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
  deviceDetail.value = null
}

// 申请借用
const handleBorrowRequest = () => {
  borrowRequestDialogVisible.value = true
}

// 借用请求成功
const handleBorrowRequestSuccess = () => {
  // 刷新设备详情
  fetchDeviceDetail()
}

// 编辑设备
const handleEdit = () => {
  if (props.deviceId) {
    emit('edit', props.deviceId)
    handleClose()
  }
}

// 登记借用
// const handleBorrow = () => {
//   if (props.deviceId) {
//     emit('borrow', props.deviceId)
//     handleClose()
//   }
// }

// 获取状态类型
const getStatusType = (status: string) => {
  const statusMap: Record<string, string> = {
    available: 'success',
    borrowed: 'warning',
    maintenance: 'info',
    damaged: 'danger',
    retired: 'info',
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

.device-detail {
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

.borrow-info p {
  margin: 8px 0;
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
</style>
