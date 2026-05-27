<template>
  <el-dialog :model-value="visible" title="学生状态管理" width="600px" @close="handleClose">
    <div v-if="student" class="student-status">
      <!-- 当前状态 -->
      <el-card class="status-card">
        <template #header>
          <span>当前状态</span>
        </template>

        <el-descriptions :column="2" border>
          <el-descriptions-item label="学生姓名">
            {{ student.name }}
          </el-descriptions-item>
          <el-descriptions-item label="学号">
            {{ student.student_id }}
          </el-descriptions-item>
          <el-descriptions-item label="当前状态">
            <el-tag :type="getStudentStatusType(student.status)" size="small">
              {{ getStudentStatusDisplay(student.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="班级">
            {{ student.class_no }}
          </el-descriptions-item>
          <el-descriptions-item label="逾期次数">
            <el-tag v-if="student.overdue_count > 0" type="danger" size="small">
              {{ student.overdue_count }}
            </el-tag>
            <span v-else>0</span>
          </el-descriptions-item>
          <el-descriptions-item label="借用次数">
            {{ student.borrow_count }}
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 状态管理表单 -->
      <el-card class="form-card">
        <template #header>
          <span>状态管理</span>
        </template>

        <el-form ref="formRef" :model="statusForm" :rules="rules" label-width="120px" size="large">
          <el-form-item label="账户状态" prop="is_active">
            <el-switch v-model="statusForm.is_active" active-text="启用" inactive-text="禁用" />
          </el-form-item>

          <el-form-item label="状态模式" prop="status">
            <el-radio-group v-model="statusForm.status">
              <el-radio value="normal">正常</el-radio>
              <el-radio value="frozen">冻结</el-radio>
              <el-radio value="banned">禁止登录</el-radio>
            </el-radio-group>
          </el-form-item>

          <el-form-item label="操作原因" prop="reason">
            <el-input
              v-model="statusForm.reason"
              type="textarea"
              :rows="3"
              placeholder="请输入操作原因（可选）"
              size="default"
            />
          </el-form-item>
        </el-form>
      </el-card>

      <!-- 状态说明 -->
      <el-card class="info-card">
        <template #header>
          <span>状态说明</span>
        </template>

        <el-alert title="状态模式说明" type="info" :closable="false">
          <div class="status-info">
            <p>
              <strong>正常：</strong>
              学生可以正常登录和使用系统，可以借用设备
            </p>
            <p>
              <strong>冻结：</strong>
              学生可以登录但无法进行设备借用操作
            </p>
            <p>
              <strong>禁止登录：</strong>
              学生无法登录系统
            </p>
          </div>
        </el-alert>
      </el-card>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">保存</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { updateStudentStatus } from '../api/students'
import type { Student, UpdateStudentStatusRequest } from '../api/students'

interface Props {
  visible: boolean
  student: Student | null
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'success'): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const submitting = ref(false)
const formRef = ref()

// 状态表单
const statusForm = reactive<UpdateStudentStatusRequest>({
  is_active: true,
  status: 'normal',
  reason: '',
})

// 表单验证规则
const rules = {
  is_active: [{ required: true, message: '请选择账户状态', trigger: 'change' }],
  status: [{ required: true, message: '请选择状态模式', trigger: 'change' }],
}

// 监听对话框显示
watch(
  () => props.visible,
  visible => {
    if (visible && props.student) {
      // 初始化表单
      statusForm.is_active = true // 默认启用
      statusForm.status = (props.student.status as 'normal' | 'frozen' | 'banned') || 'normal'
      statusForm.reason = props.student.status_reason || ''
    }
  }
)

// 获取学生状态类型
const getStudentStatusType = (status: string) => {
  const statusMap: Record<string, string> = {
    normal: 'success',
    frozen: 'warning',
    banned: 'danger',
  }
  return statusMap[status] || 'info'
}

// 获取学生状态显示文本
const getStudentStatusDisplay = (status: string) => {
  const statusMap: Record<string, string> = {
    normal: '正常',
    frozen: '冻结',
    banned: '禁止登录',
  }
  return statusMap[status] || status
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value || !props.student) return

  try {
    await formRef.value.validate()
    submitting.value = true

    await updateStudentStatus(props.student.id, statusForm)

    ElMessage.success('状态更新成功')
    emit('success')
    handleClose()
  } catch (error) {
    console.error('更新状态失败:', error)
    ElMessage.error('更新状态失败')
  } finally {
    submitting.value = false
  }
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  // 重置表单
  statusForm.is_active = true
  statusForm.status = 'normal'
  statusForm.reason = ''
}
</script>

<style scoped>
.student-status {
  max-height: 70vh;
  overflow-y: auto;
}

.status-card {
  margin-bottom: 20px;
}

.form-card {
  margin-bottom: 20px;
}

.info-card {
  margin-bottom: 20px;
}

.status-info p {
  margin: 8px 0;
  line-height: 1.5;
}

.dialog-footer {
  text-align: right;
}
</style>
