<template>
  <el-dialog
    :model-value="visible"
    title="归还设备"
    :width="isMobile ? '94%' : '560px'"
    :top="isMobile ? '6vh' : undefined"
    @close="handleClose"
    class="return-device-dialog"
  >
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      :label-position="isMobile ? 'top' : 'right'"
      :label-width="isMobile ? 'auto' : '120px'"
      size="large"
    >
      <el-form-item label="设备信息">
        <div class="device-info">
          <div class="device-name">{{ record?.device_name }}</div>
          <div class="device-model">{{ record?.device_model }}</div>
        </div>
      </el-form-item>

      <el-form-item label="借用学生">
        <div class="student-info">
          <div class="student-name">{{ record?.student_name }}</div>
          <div class="student-id">{{ record?.student_id }} - {{ record?.student_class }}</div>
        </div>
      </el-form-item>

      <el-form-item label="借用日期">
        <div class="borrow-date">
          {{ record?.borrow_date ? formatDateTime(record.borrow_date) : '未知' }}
        </div>
      </el-form-item>

      <el-form-item label="预期归还">
        <div class="expected-return">
          {{ record?.expected_return_date ? formatDateTime(record.expected_return_date) : '未知' }}
        </div>
      </el-form-item>

      <el-form-item label="归还日期" prop="return_date">
        <el-date-picker
          v-model="form.return_date"
          type="date"
          placeholder="选择归还日期"
          :disabled-date="disabledDate"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="归还备注">
        <el-input
          v-model="form.notes"
          type="textarea"
          :rows="3"
          placeholder="请输入归还备注（可选）"
          size="default"
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">确认归还</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, watch, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { returnDevice } from '../api/borrow'
import type { BorrowRecord } from '../api/borrow'

interface Props {
  visible: boolean
  record: BorrowRecord | null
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
const isMobile = ref(false)

const updateIsMobile = () => {
  isMobile.value = window.matchMedia('(max-width: 768px)').matches
}

onMounted(() => {
  updateIsMobile()
  window.addEventListener('resize', updateIsMobile, { passive: true })
})

onUnmounted(() => {
  window.removeEventListener('resize', updateIsMobile)
})

// 表单数据
const form = reactive({
  return_date: '',
  notes: '',
})

const toDateOnly = (date: Date) => {
  const pad2 = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}`
}

const toEndOfDay = (dateStr: string) => {
  return dateStr ? `${dateStr} 23:59:59` : ''
}

// 表单验证规则
const rules = {
  return_date: [{ required: true, message: '请选择归还日期', trigger: 'change' }],
}

// 监听记录变化，设置默认归还日期
watch(
  () => props.record,
  newRecord => {
    if (newRecord) {
      // 默认设置为今天
      form.return_date = toDateOnly(new Date())
      form.notes = ''
    }
  },
  { immediate: true }
)

// 日期限制函数
const disabledDate = (time: Date) => {
  // 禁用今天之前的日期
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return time.getTime() < today.getTime()
}


// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  form.return_date = ''
  form.notes = ''
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value || !props.record) return

  try {
    await formRef.value.validate()
    submitting.value = true

    const formData = {
      return_date: toEndOfDay(form.return_date),
      notes: form.notes,
    }

    await returnDevice(props.record.record_id, formData)
    ElMessage.success('设备归还成功')

    emit('success')
  } catch (error) {
    console.error('归还设备失败:', error)
    ElMessage.error('归还设备失败')
  } finally {
    submitting.value = false
  }
}

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}
</script>

<style scoped>
.return-device-dialog :deep(.el-dialog__body) {
  padding-top: 10px;
}

.return-device-dialog :deep(.el-form-item) {
  margin-bottom: 14px;
}

.return-device-dialog :deep(.el-form-item__content) {
  min-width: 0;
}

.device-info,
.student-info {
  padding: 8px 12px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.device-name,
.student-name {
  font-weight: 500;
  color: #303133;
}

.device-model,
.student-id {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.borrow-date,
.expected-return {
  color: #606266;
}

.dialog-footer {
  text-align: right;
}

@media (max-width: 768px) {
  .device-info,
  .student-info {
    padding: 10px 12px;
  }

  .dialog-footer {
    display: flex;
    gap: 10px;
    justify-content: flex-end;
  }
}
</style>
