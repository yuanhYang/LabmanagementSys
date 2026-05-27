<template>
  <el-dialog :model-value="visible" :title="dialogTitle" width="600px" @close="handleClose">
    <el-form
      v-if="!isViewMode"
      ref="formRef"
      :model="form"
      :rules="rules"
      :label-width="isMobile ? 'auto' : '120px'"
      :label-position="isMobile ? 'top' : 'right'"
      size="large"
      :disabled="isViewMode"
    >
      <el-row :gutter="20">
        <el-col :xs="24" :sm="12">
          <el-form-item label="设备" prop="device">
            <el-select
              v-model="form.device"
              placeholder="选择设备"
              style="width: 100%"
              filterable
              :disabled="isViewMode"
            >
              <el-option
                v-for="device in availableDevices"
                :key="device.device_id"
                :label="`${device.name} (${device.model})`"
                :value="device.device_id"
              />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :xs="24" :sm="12">
          <el-form-item label="学生" prop="student">
            <el-select
              v-model="form.student"
              placeholder="选择学生"
              style="width: 100%"
              filterable
              :disabled="isViewMode"
            >
              <el-option
                v-for="student in students"
                :key="student.id"
                :label="`${student.name} (${student.student_id})`"
                :value="student.id"
              />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :xs="24" :sm="12">
          <el-form-item label="借用日期" prop="borrow_date">
            <el-date-picker
              v-model="form.borrow_date"
              type="date"
              placeholder="选择借用日期"
              :disabled-date="disabledDate"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              style="width: 100%"
            />
          </el-form-item>
        </el-col>
        <el-col :xs="24" :sm="12">
          <el-form-item label="预期归还" prop="expected_return_date">
            <el-date-picker
              v-model="form.expected_return_date"
              type="date"
              placeholder="选择预期归还日期"
              :disabled-date="disabledDate"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              style="width: 100%"
            />
          </el-form-item>
        </el-col>
      </el-row>

      <el-form-item label="备注">
        <el-input v-model="form.notes" type="textarea" :rows="3" placeholder="请输入备注信息" size="default" />
      </el-form-item>
    </el-form>

    <!-- 借用记录详情信息 -->
    <div v-if="isViewMode && record" class="record-info">
      <el-divider content-position="left">借用记录详情</el-divider>

      <el-descriptions :column="isMobile ? 1 : 2" border>
        <el-descriptions-item label="记录ID">
          {{ record.record_id }}
        </el-descriptions-item>
        <el-descriptions-item label="设备名称">
          {{ record.device_name }}
        </el-descriptions-item>
        <el-descriptions-item label="设备型号">
          {{ record.device_model }}
        </el-descriptions-item>
        <el-descriptions-item label="学生姓名">
          {{ record.student_name }}
        </el-descriptions-item>
        <el-descriptions-item label="学号">
          {{ record.student_id }}
        </el-descriptions-item>
        <el-descriptions-item label="班级">
          {{ record.student_class }}
        </el-descriptions-item>
        <el-descriptions-item label="借用日期">
          {{ formatDate(record.borrow_date) }}
        </el-descriptions-item>
        <el-descriptions-item label="预期归还">
          {{ formatDate(record.expected_return_date) }}
        </el-descriptions-item>
        <el-descriptions-item label="实际归还">
          {{ record.return_date ? formatDate(record.return_date) : '未归还' }}
        </el-descriptions-item>
        <el-descriptions-item label="借用状态">
          <el-tag :type="getStatusType(record.status)">
            {{ record.status_display }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="借用天数">{{ record.days_borrowed }} 天</el-descriptions-item>
        <el-descriptions-item label="是否逾期">
          <el-tag :type="record.is_overdue ? 'danger' : 'success'">
            {{ record.is_overdue ? '是' : '否' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">
          {{ record.notes || '无' }}
        </el-descriptions-item>
        <el-descriptions-item label="登记教师">
          {{ record.registered_by_name || '未知' }}
        </el-descriptions-item>
        <el-descriptions-item label="教师ID">
          {{ record.registered_by_id || '未知' }}
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ formatDate(record.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ formatDate(record.updated_at) }}
        </el-descriptions-item>
      </el-descriptions>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button v-if="!isViewMode" type="primary" @click="handleSubmit" :loading="submitting">
          {{ props.mode === 'add' ? '添加' : '保存' }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { createBorrowRecord, updateBorrowRecord } from '../api/borrow'
import { getDevices } from '../api/devices'
import { getStudents } from '../api/students'
import type { BorrowRecord } from '../api/borrow'
import type { Device } from '../api/devices'
import type { Student } from '../api/students'

interface Props {
  visible: boolean
  record: BorrowRecord | null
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
const devices = ref<Device[]>([])
const students = ref<Student[]>([])

const isMobile = ref(false)
const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

// 表单数据
const form = reactive({
  device: null as number | null,
  student: null as number | null,
  borrow_date: '',
  expected_return_date: '',
  notes: '',
})

const toDateOnly = (dateValue: string) => {
  const raw = String(dateValue || '')
  if (raw.length >= 10) return raw.slice(0, 10)
  return raw
}

const toStartOfDay = (dateStr: string) => {
  return dateStr ? `${dateStr} 00:00:00` : ''
}

const toEndOfDay = (dateStr: string) => {
  return dateStr ? `${dateStr} 23:59:59` : ''
}

// 表单验证规则
const rules = {
  device: [{ required: true, message: '请选择设备', trigger: 'change' }],
  student: [{ required: true, message: '请选择学生', trigger: 'change' }],
  borrow_date: [{ required: true, message: '请选择借用日期', trigger: 'change' }],
  expected_return_date: [{ required: true, message: '请选择预期归还日期', trigger: 'change' }],
}

// 计算属性
const dialogTitle = computed(() => {
  const titles = {
    view: '查看借用记录',
    edit: '编辑借用记录',
    add: '新增借用记录',
  }
  return titles[props.mode]
})

// 计算属性：是否为查看模式
const isViewMode = computed(() => props.mode === 'view')

// 可用设备（状态为available的设备）
const availableDevices = computed(() => {
  return devices.value.filter(device => device.status === 'available')
})

// 监听记录变化，更新表单
watch(
  () => props.record,
  newRecord => {
    if (newRecord && (props.mode === 'edit' || props.mode === 'view')) {
      form.device = newRecord.device
      form.student = newRecord.student
      form.borrow_date = toDateOnly(newRecord.borrow_date)
      form.expected_return_date = toDateOnly(newRecord.expected_return_date)
      form.notes = newRecord.notes || ''
    } else if (props.mode === 'add') {
      resetForm()
    }
  },
  { immediate: true }
)

// 获取设备列表
const fetchDevices = async () => {
  try {
    const response = await getDevices()
    devices.value = response.results
  } catch (error) {
    console.error('获取设备列表失败:', error)
  }
}

// 获取学生列表
const fetchStudents = async () => {
  try {
    const response = await getStudents()
    students.value = response.results
  } catch (error) {
    console.error('获取学生列表失败:', error)
  }
}

// 重置表单
const resetForm = () => {
  form.device = null
  form.student = null
  form.borrow_date = ''
  form.expected_return_date = ''
  form.notes = ''
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  resetForm()
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
    submitting.value = true

    const formData = {
      device: form.device!,
      student: form.student!,
      borrow_date: toStartOfDay(form.borrow_date),
      expected_return_date: toEndOfDay(form.expected_return_date),
      notes: form.notes,
    }

    if (props.mode === 'add') {
      await createBorrowRecord(formData)
      ElMessage.success('借用记录添加成功')
    } else if (props.mode === 'edit' && props.record) {
      await updateBorrowRecord(props.record.record_id, formData)
      ElMessage.success('借用记录更新成功')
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
    borrowed: 'warning',
    returned: 'success',
    overdue: 'danger',
    lost: 'info',
  }
  return statusMap[status] || 'info'
}

// 日期限制函数
const disabledDate = (time: Date) => {
  // 禁用今天之前的日期
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return time.getTime() < today.getTime()
}

const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

onMounted(() => {
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
  fetchDevices()
  fetchStudents()
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})
</script>

<style scoped>
.record-info {
  margin-top: 20px;
}

.dialog-footer {
  text-align: right;
}

@media (max-width: 768px) {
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
