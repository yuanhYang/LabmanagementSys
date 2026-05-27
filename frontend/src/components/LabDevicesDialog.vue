<template>
  <el-dialog
    :model-value="visible"
    :title="`${lab?.name} - 设备列表`"
    width="800px"
    @close="handleClose"
  >
    <div v-if="lab" class="lab-devices">
      <!-- 实验室基本信息 -->
      <el-card class="lab-info-card">
        <el-descriptions :column="3" border>
          <el-descriptions-item label="实验室名称">
            {{ lab.name }}
          </el-descriptions-item>
          <el-descriptions-item label="位置">
            {{ lab.location }}
          </el-descriptions-item>
          <el-descriptions-item label="设备总数">
            {{ lab.device_count }}
          </el-descriptions-item>
          <el-descriptions-item label="可用设备">
            <el-tag type="success">{{ lab.available_devices }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="已借出">
            <el-tag type="warning">{{ lab.borrowed_devices }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="维护中">
            <el-tag type="info">{{ lab.maintenance_devices }}</el-tag>
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 设备列表 -->
      <el-card class="devices-card">
        <template #header>
          <div class="card-header">
            <span>设备列表</span>
            <el-button type="text" @click="refreshDevices">刷新</el-button>
          </div>
        </template>

        <el-table :data="devices" v-loading="loading" stripe style="width: 100%">
          <el-table-column prop="device_id" label="设备ID" width="80" />
          <el-table-column prop="name" label="设备名称" min-width="120" />
          <el-table-column prop="model" label="型号" min-width="120" />
          <el-table-column prop="status_display" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)" size="small">
                {{ row.status_display }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="borrow_count" label="借用次数" width="100" />
          <el-table-column label="当前借用者" min-width="100">
            <template #default="{ row }">
              <span v-if="row.current_borrower" class="borrower-name">
                {{ row.current_borrower.student_name }}
              </span>
              <span v-else class="text-muted">无</span>
            </template>
          </el-table-column>
          <el-table-column prop="purchase_date" label="购买日期" width="120">
            <template #default="{ row }">
              {{ formatDate(row.purchase_date) }}
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { getLabDevices } from '../api/labs'
import type { Lab } from '../api/labs'
import type { Device } from '../api/devices'

interface Props {
  visible: boolean
  lab: Lab | null
}

interface Emits {
  (e: 'update:visible', value: boolean): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const loading = ref(false)
const devices = ref<Device[]>([])

// 监听实验室变化，获取设备列表
watch(
  () => props.lab,
  newLab => {
    if (newLab && props.visible) {
      fetchDevices()
    }
  },
  { immediate: true }
)

// 获取实验室设备列表
const fetchDevices = async () => {
  if (!props.lab || !props.lab.lab_id) {
    return
  }

  loading.value = true
  try {
    const data = await getLabDevices(props.lab.lab_id)
    devices.value = data
  } catch (error) {
    console.error('获取实验室设备失败:', error)
    ElMessage.error('获取实验室设备失败')
  } finally {
    loading.value = false
  }
}

// 刷新设备列表
const refreshDevices = () => {
  fetchDevices()
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
}

// 获取状态类型
const getStatusType = (status: string) => {
  const statusMap: Record<string, string> = {
    available: 'success',
    borrowed: 'warning',
    maintenance: 'info',
    damaged: 'danger',
    retired: 'info',
  }
  return statusMap[status] || 'info'
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.lab-devices {
  max-height: 600px;
  overflow-y: auto;
}

.lab-info-card {
  margin-bottom: 20px;
}

.devices-card {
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

.text-muted {
  color: #909399;
  font-size: 12px;
}
</style>
