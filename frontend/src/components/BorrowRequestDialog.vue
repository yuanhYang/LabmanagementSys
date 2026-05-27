<template>
  <el-dialog
    :model-value="visible"
    title="申请借用设备"
    width="600px"
    @update:model-value="handleUpdateVisible"
    @close="handleClose"
  >
    <el-form ref="formRef" :model="form" :rules="rules" label-width="120px" size="large">
      <el-form-item label="设备信息">
        <el-input :value="deviceInfo" disabled />
      </el-form-item>

      <el-form-item label="选择教师" prop="teacher">
        <el-select
          v-model="form.teacher"
          placeholder="请选择负责教师"
          style="width: 100%"
          @change="handleTeacherChange"
        >
          <el-option
            v-for="teacher in teachers"
            :key="teacher.id"
            :label="`${teacher.name} (${teacher.teacher_id})`"
            :value="teacher.id"
          />
        </el-select>
      </el-form-item>

      <el-form-item label="借用日期" prop="expected_borrow_date">
        <el-date-picker
          v-model="form.expected_borrow_date"
          type="date"
          placeholder="选择借用日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          :disabled-date="disabledDate"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="归还日期" prop="expected_return_date">
        <el-date-picker
          v-model="form.expected_return_date"
          type="date"
          placeholder="选择归还日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          :disabled-date="disabledDate"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="借用用途" prop="purpose">
        <el-input
          v-model="form.purpose"
          type="textarea"
          :rows="4"
          placeholder="请详细说明借用设备的用途"
          size="default"
        />
      </el-form-item>
      <el-form-item label="邮件通知">
        <div class="email-notification-options">
          <el-radio-group v-model="form.send_email_notification" size="small">
            <el-radio :label="false" border>仅站内信</el-radio>
            <el-radio :label="true" border>发送邮件通知</el-radio>
          </el-radio-group>
        </div>
        <div class="form-tip">
          <el-text type="info" size="small">开启后，系统将同时发送邮件通知给负责教师和您自己</el-text>
        </div>
      </el-form-item>
    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">提交申请</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, watch, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { createBorrowRequest, getDeviceTeachers, type BorrowRequestEmailResponse } from '../api/borrowRequests'
import type { Device } from '../api/devices'
// 定义教师类型
interface Teacher {
  id: number
  teacher_id: string
  name: string
  email: string
  telephone: string
  position: string
}

interface Props {
  visible: boolean
  device: Device | null
}

interface Emits {
  (e: 'update:visible', visible: boolean): void
  (e: 'success'): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const formRef = ref()
const submitting = ref(false)
const teachers = ref<Teacher[]>([])

// 表单数据
const form = reactive({
  student: null, // 学生信息，由后端自动设置
  teacher: null, // 教师ID，必须选择
  expected_borrow_date: '',
  expected_return_date: '',
  purpose: '',
  send_email_notification: true,
})

// 表单验证规则
const rules = {
  teacher: [{ required: true, message: '请选择负责教师', trigger: 'change' }],
  expected_borrow_date: [{ required: true, message: '请选择借用日期', trigger: 'change' }],
  expected_return_date: [{ required: true, message: '请选择归还日期', trigger: 'change' }],
  purpose: [
    { required: true, message: '请填写借用用途', trigger: 'blur' },
    { min: 5, message: '借用用途至少需要5个字符', trigger: 'blur' },
  ],
}

// 计算属性
const deviceInfo = computed(() => {
  if (!props.device) return ''
  return `${props.device.name} (${props.device.model}) - ${props.device.lab_name}`
})

// 获取设备相关的教师
const fetchTeachers = async () => {
  if (!props.device) return

  try {
    const response = await getDeviceTeachers(props.device.device_id)
    teachers.value = response
  } catch (error) {
    console.error('获取教师列表失败:', error)
    ElMessage.error('获取教师列表失败')
  }
}

// 教师选择变化
const handleTeacherChange = (teacherId: number) => {
  const teacher = teachers.value.find(t => t.id === teacherId)
  if (teacher) {
    console.log('选择的教师:', teacher.name)
  }
}

const toStartOfDay = (dateStr: string) => {
  return dateStr ? `${dateStr} 00:00:00` : ''
}

const toEndOfDay = (dateStr: string) => {
  return dateStr ? `${dateStr} 23:59:59` : ''
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value) return

  try {
    // 先验证teacher字段
    if (!form.teacher) {
      ElMessage.error('请选择负责教师')
      return
    }

    await formRef.value.validate()

    submitting.value = true

    // 创建借用请求（不传递student字段，由后端自动设置）
    const response = await createBorrowRequest({
      device: props.device!.device_id,
      teacher: Number(form.teacher),
      expected_borrow_date: toStartOfDay(form.expected_borrow_date),
      expected_return_date: toEndOfDay(form.expected_return_date),
      purpose: form.purpose,
      send_email_notification: form.send_email_notification,
    })

    // 检查是否发送了邮件
    if (form.send_email_notification && 'email_sent' in response) {
      const emailResponse = response as BorrowRequestEmailResponse
      if (emailResponse.email_sent) {
        ElMessage.success('借用申请已提交，邮件通知已发送给教师')
      } else {
        ElMessage.warning('借用申请已提交，但邮件发送失败')
      }
    } else {
      ElMessage.success('借用申请已提交，请等待教师审批')
    }
    emit('success')
    handleClose()
  } catch (error: unknown) {
    console.error('提交借用申请失败:', error)

    // 显示后端返回的具体错误信息
    if (error && typeof error === 'object' && 'response' in error) {
      const errorData = (error as any).response?.data
      if (errorData.non_field_errors && errorData.non_field_errors.length > 0) {
        ElMessage.error(errorData.non_field_errors[0])
      } else if (errorData.error) {
        ElMessage.error(errorData.error)
      } else if (typeof errorData === 'string') {
        ElMessage.error(errorData)
      } else {
        // 显示字段错误
        const fieldErrors = ([] as string[]).concat(...(Object.values(errorData) as string[][]))
        if (fieldErrors.length > 0) {
          ElMessage.error(fieldErrors[0])
        } else {
          ElMessage.error('提交借用申请失败')
        }
      }
    } else {
      ElMessage.error('提交借用申请失败')
    }
  } finally {
    submitting.value = false
  }
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  // 重置表单
  form.teacher = null
  form.expected_borrow_date = ''
  form.expected_return_date = ''
  form.purpose = ''
  form.send_email_notification = true
  teachers.value = []
}

// 处理对话框显示状态更新
const handleUpdateVisible = (value: boolean) => {
  emit('update:visible', value)
}

// 监听对话框显示
watch(
  () => props.visible,
  visible => {
    if (visible && props.device) {
      fetchTeachers()
    }
  }
)

// 日期限制函数
const disabledDate = (time: Date) => {
  // 禁用今天之前的日期
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return time.getTime() < today.getTime()
}

// 初始化
onMounted(() => {
  if (props.visible && props.device) {
    fetchTeachers()
  }
})
</script>

<style scoped>
.dialog-footer {
  text-align: right;
}
</style>
