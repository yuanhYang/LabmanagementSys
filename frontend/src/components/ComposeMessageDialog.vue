<template>
  <el-dialog
    v-model="visible"
    title="写消息"
    class="compose-message-dialog"
    :width="isMobile ? '92%' : '600px'"
    @close="handleClose"
  >
    <el-form
      ref="composeFormRef"
      :model="composeForm"
      :rules="composeRules"
      :label-width="isMobile ? 'auto' : '120px'"
      :label-position="isMobile ? 'top' : 'right'"
      size="large"
    >
      <el-form-item label="发送范围" prop="scope">
        <el-select
          v-model="composeForm.scope"
          placeholder="选择发送范围"
          :disabled="isStudent"
          @change="handleScopeChange"
          style="width: 100%"
        >
          <el-option v-for="opt in scopeOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
        </el-select>
      </el-form-item>

      <el-form-item label="接收者" prop="recipient" v-if="composeForm.scope === 'individual'">
        <el-select
          v-model="composeForm.recipient"
          placeholder="输入学号/工号、姓名或用户名搜索接收者"
          filterable
          remote
          :remote-method="searchUsers"
          :loading="userSearchLoading"
          clearable
          style="width: 100%"
        >
          <el-option
            v-for="user in userOptions"
            :key="user.id"
            :label="`${user.name} (${user.user_id})`"
            :value="user.id"
          />
        </el-select>
        <div class="form-tip">
          <el-text type="info" size="small">提示：可以输入学号/工号、姓名或用户名进行搜索</el-text>
        </div>
      </el-form-item>

      <el-form-item label="消息类型" prop="message_type">
        <el-select
          v-model="composeForm.message_type"
          placeholder="选择消息类型"
          :disabled="isStudent"
        >
          <el-option
            v-for="opt in messageTypeOptions"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </el-select>
      </el-form-item>

      <el-form-item label="主题" prop="subject">
        <el-input v-model="composeForm.subject" placeholder="输入消息主题" />
      </el-form-item>

      <el-form-item label="内容" prop="content">
        <el-input
          v-model="composeForm.content"
          type="textarea"
          :rows="6"
          placeholder="输入消息内容"
          size="default"
        />
      </el-form-item>

      <el-form-item v-if="!isStudent" label="邮件通知">
        <div class="email-notification-options">
          <el-radio-group v-model="composeForm.send_email" size="small">
            <el-radio :label="false" border>仅站内信</el-radio>
            <el-radio :label="true" border>发送邮件通知</el-radio>
          </el-radio-group>
        </div>
        <div class="form-tip">
          <el-text type="info" size="small">开启后，系统将同时发送邮件通知给接收者</el-text>
        </div>
      </el-form-item>
    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button type="primary" @click="handleSendMessage" :loading="sending">发送</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { createMessage } from '../api/messages'
import type { CreateMessageRequest, MessageEmailResponse } from '../api/messages'
import { getUsers } from '../api/auth'
import type { User } from '../api/auth'
import { TokenManager } from '../utils/auth'

interface Props {
  modelValue: boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  success: []
}>()

const visible = computed({
  get: () => props.modelValue,
  set: value => emit('update:modelValue', value),
})

const sending = ref(false)
const userSearchLoading = ref(false)
const userOptions = ref<User[]>([])

const currentUser = ref<any>(null)
const isMobile = ref(false)

const isStudent = computed(() => {
  const u = currentUser.value
  if (!u) return false
  if (u.user_type) return u.user_type === 'student'
  return u.roles?.some((r: any) => ['学生', 'student'].includes(r.name))
})

const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

const scopeOptions = computed(() => {
  if (isStudent.value) {
    return [{ label: '发送给个人', value: 'individual' }]
  }
  return [
    { label: '发送给个人', value: 'individual' },
    { label: '全站广播', value: 'all' },
    { label: '仅学生', value: 'students' },
    { label: '仅教师', value: 'teachers' },
    { label: '仅管理员', value: 'admins' },
  ]
})

const messageTypeOptions = computed(() => {
  if (isStudent.value) {
    return [{ label: '普通消息', value: 'personal' }]
  }
  return [
    { label: '普通消息', value: 'personal' },
    { label: '系统通知', value: 'system_notice' },
    { label: '提醒消息', value: 'reminder' },
    { label: '公告通知', value: 'announcement' },
    { label: '维护通知', value: 'maintenance' },
  ]
})

const composeForm = reactive({
  recipient: '',
  scope: 'individual',
  message_type: 'personal',
  subject: '',
  content: '',
  expires_at: '',
  send_email: false,
})

const composeFormRef = ref()

const composeRules = computed(() => {
  const rules: any = {
    subject: [{ required: true, message: '请输入消息主题', trigger: 'blur' }],
    content: [{ required: true, message: '请输入消息内容', trigger: 'blur' }],
    scope: [{ required: true, message: '请选择消息范围', trigger: 'change' }],
  }

  if (composeForm.scope === 'individual') {
    rules.recipient = [{ required: true, message: '请选择接收者', trigger: 'change' }]
  }

  return rules
})

const handleScopeChange = (scope: string) => {
  if (scope !== 'individual') {
    composeForm.recipient = ''
    userOptions.value = []
  }
}

const applyStudentRestrictions = () => {
  if (!isStudent.value) return
  composeForm.scope = 'individual'
  composeForm.message_type = 'personal'
  composeForm.send_email = false
}

const searchUsers = async (query: string) => {
  if (!query) {
    userOptions.value = []
    return
  }

  userSearchLoading.value = true
  try {
    const response = await getUsers({ search: query })
    userOptions.value = response.results || []
  } catch (error) {
    console.error('搜索用户失败:', error)
  } finally {
    userSearchLoading.value = false
  }
}

const handleSendMessage = async () => {
  if (!composeFormRef.value) return

  try {
    applyStudentRestrictions()
    await composeFormRef.value.validate()
    sending.value = true

    const messageData: CreateMessageRequest = {
      subject: composeForm.subject,
      content: composeForm.content,
      message_type: composeForm.message_type as CreateMessageRequest['message_type'],
      scope: composeForm.scope as CreateMessageRequest['scope'],
      send_email: composeForm.send_email,
    }

    if (composeForm.scope === 'individual' && composeForm.recipient) {
      messageData.recipient = Number(composeForm.recipient)
    }

    if (composeForm.send_email) {
      if (composeForm.scope === 'individual' && composeForm.recipient) {
        messageData.email_recipients = JSON.stringify([Number(composeForm.recipient)])
      } else {
        messageData.email_recipients = JSON.stringify([])
      }
    } else {
      messageData.email_recipients = JSON.stringify([])
    }

    if (composeForm.expires_at) {
      messageData.expires_at = composeForm.expires_at
    }

    const response = await createMessage(messageData)

    if (composeForm.send_email && 'email_sent' in response) {
      const emailResponse = response as MessageEmailResponse
      if (emailResponse.email_sent) {
        ElMessage.success('消息发送成功，邮件通知已发送')
      } else {
        ElMessage.warning('消息发送成功，但邮件发送失败')
      }
    } else {
      ElMessage.success('消息发送成功')
    }

    emit('success')
    handleClose()
  } catch (error) {
    console.error('发送消息失败:', error)
    ElMessage.error('发送消息失败')
  } finally {
    sending.value = false
  }
}

const handleClose = () => {
  visible.value = false
  composeForm.recipient = ''
  composeForm.scope = 'individual'
  composeForm.message_type = 'personal'
  composeForm.subject = ''
  composeForm.content = ''
  composeForm.expires_at = ''
  composeForm.send_email = false
  userOptions.value = []
}

onMounted(() => {
  currentUser.value = TokenManager.getUser()
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
  applyStudentRestrictions()
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})
</script>

<style scoped>
.dialog-footer {
  text-align: right;
}

.form-tip {
  margin-top: 4px;
}

@media (min-width: 769px) {
  .compose-message-dialog :deep(.el-dialog) {
    width: 600px !important;
    max-width: 600px !important;
  }

  .compose-message-dialog :deep(.el-form-item__label-wrap) {
    width: 120px !important;
    flex: 0 0 120px !important;
  }

  .compose-message-dialog :deep(.el-form-item__label) {
    white-space: nowrap !important;
    word-break: keep-all !important;
    overflow: visible !important;
    width: 120px !important;
    min-width: 120px !important;
    display: inline-flex !important;
    align-items: center !important;
  }

  .compose-message-dialog :deep(.el-form-item__content) {
    flex: 1 1 auto;
    min-width: 0;
  }
}
</style>
