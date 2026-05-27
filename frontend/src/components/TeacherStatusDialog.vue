<template>
  <el-dialog :model-value="visible" title="教师状态管理" width="600px" @close="handleClose">
    <div v-if="teacher" class="teacher-status">
      <!-- 当前状态 -->
      <el-card class="status-card">
        <template #header>
          <span>当前状态</span>
        </template>

        <el-descriptions :column="2" border>
          <el-descriptions-item label="教师姓名">
            {{ teacher.name }}
          </el-descriptions-item>
          <el-descriptions-item label="工号">
            {{ teacher.user_id }}
          </el-descriptions-item>
          <el-descriptions-item label="当前状态">
            <el-tag :type="getStatusType(teacher.is_active)">
              {{ getStatusText(teacher.is_active) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="最后登录">
            {{ teacher.last_login ? formatDateTime(teacher.last_login) : '从未登录' }}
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
              教师可以正常登录和使用系统
            </p>
            <p>
              <strong>冻结：</strong>
              教师可以登录但无法进行借用批准操作
            </p>
            <p>
              <strong>禁止登录：</strong>
              教师无法登录系统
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
import { updateTeacherStatus } from '../api/teachers'
import type { Teacher, UpdateTeacherStatusRequest } from '../api/teachers'

interface Props {
  visible: boolean
  teacher: Teacher | null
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
const statusForm = reactive<UpdateTeacherStatusRequest>({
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
    if (visible && props.teacher) {
      // 初始化表单
      statusForm.is_active = props.teacher.is_active
      statusForm.status = 'normal' // 默认正常状态
      statusForm.reason = ''
    }
  }
)

// 获取状态类型
const getStatusType = (isActive: boolean) => {
  return isActive ? 'success' : 'danger'
}

// 获取状态文本
const getStatusText = (isActive: boolean) => {
  return isActive ? '正常' : '已禁用'
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value || !props.teacher) return

  try {
    await formRef.value.validate()
    submitting.value = true

    await updateTeacherStatus(props.teacher.id, statusForm)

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

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}
</script>

<style scoped>
.teacher-status {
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
