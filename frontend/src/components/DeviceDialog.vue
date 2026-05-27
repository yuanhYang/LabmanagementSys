<template>
  <el-dialog :model-value="visible" :title="dialogTitle" width="800px" @close="handleClose">
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="120px"
      size="large"
      :disabled="mode === 'view' && !isAdminOrTeacher"
    >
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="设备名称" prop="name">
            <el-input v-model="form.name" placeholder="请输入设备名称" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="设备型号" prop="model">
            <el-input v-model="form.model" placeholder="请输入设备型号" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="购买日期" prop="purchase_date">
            <el-date-picker
              v-model="form.purchase_date"
              type="date"
              placeholder="选择购买日期"
              style="width: 100%"
            />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="设备状态" prop="status">
            <el-select v-model="form.status" placeholder="选择设备状态" style="width: 100%">
              <el-option label="可用" value="available" />
              <el-option label="已借出" value="borrowed" />
              <el-option label="维护中" value="maintenance" />
              <el-option label="损坏" value="damaged" />
              <el-option label="已报废" value="retired" />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="所属实验室" prop="lab">
            <el-select v-model="form.lab" placeholder="选择实验室" style="width: 100%">
              <el-option
                v-for="lab in labs"
                :key="lab.lab_id"
                :label="lab.name"
                :value="lab.lab_id"
              />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="借用次数">
            <el-input :value="device?.borrow_count || 0" disabled />
          </el-form-item>
        </el-col>
      </el-row>

      <el-form-item label="设备描述">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="3"
          placeholder="请输入设备描述"
          size="default"
        />
      </el-form-item>
    </el-form>

    <!-- 设备详情信息 -->
    <div v-if="mode === 'view' && device" class="device-info">
      <el-divider content-position="left">设备详情</el-divider>

      <el-descriptions :column="2" border>
        <el-descriptions-item label="设备ID">
          {{ device.device_id }}
        </el-descriptions-item>
        <el-descriptions-item label="设备名称">
          {{ device.name }}
        </el-descriptions-item>
        <el-descriptions-item label="设备型号">
          {{ device.model }}
        </el-descriptions-item>
        <el-descriptions-item label="设备状态">
          <el-tag :type="getStatusType(device.status)">
            {{ device.status_display }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="所属实验室">
          {{ device.lab_name }}
        </el-descriptions-item>
        <el-descriptions-item label="实验室位置">
          {{ device.lab_location }}
        </el-descriptions-item>
        <el-descriptions-item label="购买日期">
          {{ formatDate(device.purchase_date) }}
        </el-descriptions-item>
        <el-descriptions-item label="借用次数">
          {{ device.borrow_count }}
        </el-descriptions-item>
        <el-descriptions-item label="维护次数">
          {{ device.maintenance_count }}
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ formatDateTime(device.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ formatDateTime(device.updated_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="设备描述" :span="2">
          {{ device.description || '无' }}
        </el-descriptions-item>
      </el-descriptions>

      <!-- 当前借用信息 -->
      <div v-if="device.current_borrower_info" class="borrow-info">
        <el-divider content-position="left">当前借用信息</el-divider>
        <el-alert
          :title="`设备当前被 ${device.current_borrower_info.student_name} 借用`"
          type="warning"
          :closable="false"
        >
          <template #default>
            <p>
              <strong>学生姓名:</strong>
              {{ device.current_borrower_info.student_name }}
            </p>
            <p>
              <strong>学号:</strong>
              {{ device.current_borrower_info.student_id }}
            </p>
            <p>
              <strong>班级:</strong>
              {{ device.current_borrower_info.student_class }}
            </p>
            <p>
              <strong>借用日期:</strong>
              {{ formatDateTime(device.current_borrower_info.borrow_date) }}
            </p>
            <p>
              <strong>预期归还:</strong>
              {{ formatDateTime(device.current_borrower_info.expected_return_date) }}
            </p>
          </template>
        </el-alert>
      </div>

      <!-- 最后维护信息 -->
      <div v-if="device.last_maintenance" class="maintenance-info">
        <el-divider content-position="left">最后维护信息</el-divider>
        <el-alert title="设备维护记录" type="info" :closable="false">
          <template #default>
            <p>维护日期: {{ formatDateTime(device.last_maintenance.date) }}</p>
            <p>维护内容: {{ device.last_maintenance.content }}</p>
            <p>维护人员: {{ device.last_maintenance.personnel }}</p>
          </template>
        </el-alert>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button
          v-if="isAdminOrTeacher"
          type="primary"
          @click="handleSubmit"
          :loading="submitting"
        >
          {{ mode === 'add' ? '添加' : '保存' }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { createDevice, updateDevice } from '../api/devices'
import { getLabs } from '../api/labs'
import { getCurrentUser } from '../api/auth'
import type { Device } from '../api/devices'
import type { Lab } from '../api/labs'
import type { User } from '../api/auth'

interface Props {
  visible: boolean
  device: Device | null
  mode: 'view' | 'edit' | 'add'
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'success'): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const formRef = ref()
const submitting = ref(false)
const labs = ref<Lab[]>([])
const currentUser = ref<User | null>(null)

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

// 表单数据
const form = reactive({
  name: '',
  model: '',
  purchase_date: '',
  status: 'available',
  lab: null as number | null,
  description: '',
})

// 表单验证规则
const rules = {
  name: [{ required: true, message: '请输入设备名称', trigger: 'blur' }],
  model: [{ required: true, message: '请输入设备型号', trigger: 'blur' }],
  purchase_date: [{ required: true, message: '请选择购买日期', trigger: 'change' }],
  lab: [{ required: true, message: '请选择实验室', trigger: 'change' }],
}

// 获取当前用户信息
const fetchCurrentUser = async () => {
  try {
    currentUser.value = await getCurrentUser()
  } catch (error) {
    console.error('获取用户信息失败:', error)
  }
}

// 计算属性
const dialogTitle = computed(() => {
  const titles = {
    view: '查看设备',
    edit: '编辑设备',
    add: '添加设备',
  }
  return titles[props.mode]
})

// 监听设备变化，更新表单
watch(
  () => props.device,
  newDevice => {
    if (newDevice && (props.mode === 'edit' || props.mode === 'view')) {
      form.name = newDevice.name
      form.model = newDevice.model
      form.purchase_date = newDevice.purchase_date
      form.status = newDevice.status
      form.lab = newDevice.lab
      form.description = newDevice.description || ''
    } else if (props.mode === 'add') {
      resetForm()
    }
  },
  { immediate: true }
)

// 监听对话框显示，获取用户信息和实验室列表
watch(
  () => props.visible,
  visible => {
    if (visible) {
      fetchCurrentUser()
      fetchLabs()
    }
  }
)

// 获取实验室列表
const fetchLabs = async () => {
  try {
    const response = await getLabs()
    labs.value = response.results
  } catch (error) {
    console.error('获取实验室列表失败:', error)
  }
}

// 重置表单
const resetForm = () => {
  form.name = ''
  form.model = ''
  form.purchase_date = ''
  form.status = 'available'
  form.lab = null
  form.description = ''
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  resetForm()
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value) return

  // 检查权限
  if (!isAdminOrTeacher.value) {
    ElMessage.error('您没有权限修改设备信息')
    return
  }

  try {
    await formRef.value.validate()
    submitting.value = true

    const formData = {
      name: form.name,
      model: form.model,
      purchase_date: form.purchase_date,
      status: form.status,
      lab: form.lab!,
      description: form.description,
    }

    // let deviceId: number

    if (props.mode === 'add') {
      await createDevice(formData)
      // deviceId = newDevice.device_id
      ElMessage.success('设备添加成功')
    } else if (props.mode === 'edit' && props.device) {
      await updateDevice(props.device.device_id, formData)
      // deviceId = props.device.device_id
      ElMessage.success('设备更新成功')
    } else {
      // deviceId = props.device!.device_id
    }

    emit('success')
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error('操作失败')
  } finally {
    submitting.value = false
  }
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

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

onMounted(() => {
  fetchLabs()
})
</script>

<style scoped>
.device-info {
  margin-top: 20px;
}

.borrow-info,
.maintenance-info {
  margin-top: 20px;
}

.dialog-footer {
  text-align: right;
}
</style>
