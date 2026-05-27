<template>
  <el-dialog :model-value="visible" title="实验室详情" width="800px" @close="handleClose">
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="8" animated />
    </div>

    <div v-else-if="lab" class="lab-detail">
      <!-- 基本信息 -->
      <el-card class="info-card">
        <template #header>
          <div class="card-header">
            <span>基本信息</span>
            <el-tag type="success">正常</el-tag>
          </div>
        </template>

        <el-descriptions :column="isMobile ? 1 : 2" border>
          <el-descriptions-item label="实验室ID">
            {{ lab.lab_id }}
          </el-descriptions-item>
          <el-descriptions-item label="实验室名称">
            {{ lab.name }}
          </el-descriptions-item>
          <el-descriptions-item label="位置">
            {{ lab.location }}
          </el-descriptions-item>
          <el-descriptions-item label="负责人">
            {{ lab.principal }}
          </el-descriptions-item>
          <el-descriptions-item label="所属学院">
            {{ lab.college_name || '未分配' }}
          </el-descriptions-item>
          <el-descriptions-item label="设备总数">
            {{ lab.device_count || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="可用设备">
            {{ lab.available_devices || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="借用中设备">
            {{ lab.borrowed_devices || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="维护中设备">
            {{ lab.maintenance_devices || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatDateTime(lab.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="更新时间">
            {{ formatDateTime(lab.updated_at) }}
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 实验室描述 -->
      <el-card v-if="lab.description" class="info-card">
        <template #header>
          <span>实验室描述</span>
        </template>
        <p>{{ lab.description }}</p>
      </el-card>

      <!-- 设备统计 -->
      <el-card class="info-card">
        <template #header>
          <span>设备统计</span>
        </template>

        <el-row :gutter="12">
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ lab.device_count || 0 }}</div>
              <div class="stat-label">设备总数</div>
            </div>
          </el-col>
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ lab.available_devices || 0 }}</div>
              <div class="stat-label">可用设备</div>
            </div>
          </el-col>
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ lab.borrowed_devices || 0 }}</div>
              <div class="stat-label">借用中</div>
            </div>
          </el-col>
          <el-col :xs="12" :sm="6">
            <div class="stat-item">
              <div class="stat-number">{{ lab.maintenance_devices || 0 }}</div>
              <div class="stat-label">维护中</div>
            </div>
          </el-col>
        </el-row>
      </el-card>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button v-if="isAdmin" type="primary" @click="handleEdit">编辑</el-button>
        <el-button v-if="isAdmin" type="info" @click="handleDevices">查看设备</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { getLab as _getLab } from '../api/labs'
import { getCurrentUser } from '../api/auth'
import type { Lab } from '../api/labs'
import type { User } from '../api/auth'

interface Props {
  visible: boolean
  lab: Lab | null
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'edit', lab: Lab | null): void
  (e: 'devices', lab: Lab | null): void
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

// 计算属性：是否为管理员
const isAdmin = computed(() => {
  if (!currentUser.value) return false
  return (
    currentUser.value.is_superuser ||
    currentUser.value.roles.some(role => ['管理员', '超级管理员', 'admin'].includes(role.name))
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

onMounted(() => {
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})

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

// 编辑实验室
const handleEdit = () => {
  emit('edit', props.lab)
}

// 查看设备
const handleDevices = () => {
  emit('devices', props.lab)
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

.lab-detail {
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
</style>
