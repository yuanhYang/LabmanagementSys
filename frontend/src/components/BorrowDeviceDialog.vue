<template>
  <el-dialog :model-value="visible" title="登记设备借用" width="600px" @close="handleClose">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="120px" size="large">
      <!-- 设备信息 -->
      <el-card class="info-card">
        <template #header>
          <span>设备信息</span>
        </template>
        <div v-if="deviceInfo">
          <p>
            <strong>设备名称:</strong>
            {{ deviceInfo.name }}
          </p>
          <p>
            <strong>设备型号:</strong>
            {{ deviceInfo.model }}
          </p>
          <p>
            <strong>所属实验室:</strong>
            {{ deviceInfo.lab_name }}
          </p>
          <p>
            <strong>当前状态:</strong>
            <el-tag :type="getStatusType(deviceInfo.status)">
              {{ deviceInfo.status_display }}
            </el-tag>
          </p>
        </div>
      </el-card>

      <!-- 借用信息 -->
      <el-card class="form-card">
        <template #header>
          <span>借用信息</span>
        </template>

        <el-form-item label="借用学生" prop="student">
          <el-select
            v-model="form.student"
            placeholder="选择借用学生"
            style="width: 100%"
            filterable
            @change="handleStudentChange"
          >
            <el-option
              v-for="student in students"
              :key="student.id"
              :label="`${student.name} (${student.student_id})`"
              :value="student.id"
            />
          </el-select>
        </el-form-item>

        <el-row :gutter="20">
          <el-col :span="12">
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
          <el-col :span="12">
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

        <el-form-item label="借用备注">
          <el-input
            v-model="form.notes"
            type="textarea"
            :rows="3"
            placeholder="请输入借用备注（可选）"
            size="default"
          />
        </el-form-item>
      </el-card>

      <!-- 学生信息预览 -->
      <el-card v-if="selectedStudent" class="info-card">
        <template #header>
          <span>学生信息</span>
        </template>
        <div class="student-info">
          <p>
            <strong>姓名:</strong>
            {{ selectedStudent.name }}
          </p>
          <p>
            <strong>学号:</strong>
            {{ selectedStudent.student_id }}
          </p>
          <p>
            <strong>班级:</strong>
            {{ selectedStudent.class_no }}
          </p>
          <p>
            <strong>电话:</strong>
            {{ selectedStudent.telephone }}
          </p>
        </div>
      </el-card>
    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">确认借用</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getDevice } from '../api/devices'
import { getStudents } from '../api/students'
import { createBorrowRecord } from '../api/borrow'
import type { Device } from '../api/devices'
import type { Student } from '../api/students'

interface Props {
  visible: boolean
  deviceId: number | null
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
const deviceInfo = ref<Device | null>(null)
const students = ref<Student[]>([])

// 表单数据
const form = reactive({
  student: null as number | null,
  borrow_date: '',
  expected_return_date: '',
  notes: '',
})

const toDateOnly = (date: Date) => {
  const pad2 = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}`
}

const toStartOfDay = (dateStr: string) => {
  return dateStr ? `${dateStr} 00:00:00` : ''
}

const toEndOfDay = (dateStr: string) => {
  return dateStr ? `${dateStr} 23:59:59` : ''
}

// 表单验证规则
const rules = {
  student: [{ required: true, message: '请选择借用学生', trigger: 'change' }],
  borrow_date: [{ required: true, message: '请选择借用日期', trigger: 'change' }],
  expected_return_date: [{ required: true, message: '请选择预期归还日期', trigger: 'change' }],
}

// 计算属性：选中的学生
const selectedStudent = computed(() => {
  if (!form.student) return null
  return students.value.find(s => s.id === form.student)
})

// 监听对话框显示
watch(
  () => props.visible,
  async visible => {
    if (visible && props.deviceId) {
      await fetchDeviceInfo()
      // 设置默认的借用日期为今天
      form.borrow_date = toDateOnly(new Date())
      // 设置默认的预期归还日期为7天后
      const expectedDate = new Date()
      expectedDate.setDate(expectedDate.getDate() + 7)
      form.expected_return_date = toDateOnly(expectedDate)
    }
  }
)

// 获取设备信息
const fetchDeviceInfo = async () => {
  if (!props.deviceId) return

  try {
    deviceInfo.value = await getDevice(props.deviceId)
  } catch (error) {
    console.error('获取设备信息失败:', error)
    ElMessage.error('获取设备信息失败')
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

// 处理学生选择变化
const handleStudentChange = (_studentId: number) => {
  // 可以在这里添加额外的逻辑
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  resetForm()
}

// 重置表单
const resetForm = () => {
  form.student = null
  form.borrow_date = ''
  form.expected_return_date = ''
  form.notes = ''
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value || !props.deviceId) return

  try {
    await formRef.value.validate()
    submitting.value = true

    const borrowData = {
      device: props.deviceId,
      student: form.student!,
      borrow_date: toStartOfDay(form.borrow_date),
      expected_return_date: toEndOfDay(form.expected_return_date),
      notes: form.notes,
    }

    await createBorrowRecord(borrowData)
    ElMessage.success('设备借用登记成功')

    emit('success')
    handleClose()
  } catch (error) {
    console.error('登记借用失败:', error)
    ElMessage.error('登记借用失败')
  } finally {
    submitting.value = false
  }
}

// 日期限制函数
const disabledDate = (time: Date) => {
  // 禁用今天之前的日期
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return time.getTime() < today.getTime()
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

onMounted(() => {
  fetchStudents()
})
</script>

<style scoped>
.info-card,
.form-card {
  margin-bottom: 20px;
}

.student-info p {
  margin: 8px 0;
}

.dialog-footer {
  text-align: right;
}
</style>
