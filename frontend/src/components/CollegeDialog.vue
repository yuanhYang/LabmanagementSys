<template>
  <el-dialog
    :model-value="visible"
    :title="mode === 'add' ? '添加学院' : mode === 'edit' ? '编辑学院' : '学院详情'"
    width="600px"
    @close="handleClose"
  >
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="120px"
      size="large"
      :disabled="mode === 'view'"
    >
      <el-form-item label="学院ID" prop="college_id">
        <el-input
          v-model="form.college_id"
          placeholder="请输入学院ID"
          :disabled="mode === 'edit' || mode === 'view'"
        />
      </el-form-item>

      <el-form-item label="学院名称" prop="name">
        <el-input v-model="form.name" placeholder="请输入学院名称" />
      </el-form-item>

      <el-form-item label="学院描述" prop="description">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="3"
          placeholder="请输入学院描述"
          size="default"
        />
      </el-form-item>

      <el-form-item label="院长" prop="dean">
        <el-input v-model="form.dean" placeholder="请输入院长姓名" />
      </el-form-item>

      <el-form-item label="联系电话" prop="contact_phone">
        <el-input v-model="form.contact_phone" placeholder="请输入联系电话" />
      </el-form-item>

      <el-form-item label="联系邮箱" prop="contact_email">
        <el-input v-model="form.contact_email" placeholder="请输入联系邮箱" />
      </el-form-item>

      <el-form-item label="学院地址" prop="address">
        <el-input v-model="form.address" type="textarea" :rows="2" placeholder="请输入学院地址" size="default" />
      </el-form-item>
    </el-form>

    <!-- 学院详情信息 -->
    <div v-if="mode === 'view' && college" class="college-info">
      <el-divider content-position="left">学院详情</el-divider>

      <el-descriptions :column="2" border>
        <el-descriptions-item label="学院ID">
          {{ college.college_id }}
        </el-descriptions-item>
        <el-descriptions-item label="学院名称">
          {{ college.name }}
        </el-descriptions-item>
        <el-descriptions-item label="学院描述" :span="2">
          {{ college.description || '无' }}
        </el-descriptions-item>
        <el-descriptions-item label="院长">
          {{ college.dean || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="联系电话">
          {{ college.contact_phone || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="联系邮箱">
          {{ college.contact_email || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="学院地址">
          {{ college.address || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ formatDateTime(college.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ formatDateTime(college.updated_at) }}
        </el-descriptions-item>
      </el-descriptions>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button v-if="mode === 'view' && isAdmin" type="primary" @click="handleEdit">
          编辑
        </el-button>
        <el-button
          v-if="mode !== 'view'"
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
import { ref, reactive, watch, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { createCollege, updateCollege, type College } from '../api/colleges'
import { getCurrentUser } from '../api/auth'
import type { User } from '../api/auth'

interface Props {
  visible: boolean
  college: College | null
  mode: 'view' | 'edit' | 'add'
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'success'): void
  (e: 'edit', college: College | null): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const formRef = ref()
const submitting = ref(false)
const currentUser = ref<User | null>(null)

// 计算属性：是否为管理员
const isAdmin = computed(() => {
  if (!currentUser.value) return false
  return (
    currentUser.value.is_superuser ||
    currentUser.value.roles.some(role => ['管理员', '超级管理员', 'admin'].includes(role.name))
  )
})

// 表单数据
const form = reactive({
  college_id: '',
  name: '',
  description: '',
  dean: '',
  contact_phone: '',
  contact_email: '',
  address: '',
})

// 表单验证规则
const rules = {
  college_id: [
    { required: true, message: '请输入学院ID', trigger: 'blur' },
    { pattern: /^[A-Za-z0-9]+$/, message: '学院ID只能包含字母和数字', trigger: 'blur' },
  ],
  name: [{ required: true, message: '请输入学院名称', trigger: 'blur' }],
  contact_email: [{ type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }],
}

// 重置表单
const resetForm = () => {
  Object.assign(form, {
    college_id: '',
    name: '',
    description: '',
    dean: '',
    contact_phone: '',
    contact_email: '',
    address: '',
  })
}

// 监听学院变化
watch(
  () => props.college,
  newCollege => {
    if (newCollege) {
      Object.assign(form, {
        college_id: newCollege.college_id,
        name: newCollege.name,
        description: newCollege.description || '',
        dean: newCollege.dean || '',
        contact_phone: newCollege.contact_phone || '',
        contact_email: newCollege.contact_email || '',
        address: newCollege.address || '',
      })
    } else {
      resetForm()
    }
  },
  { immediate: true }
)

// 监听模式变化
watch(
  () => props.mode,
  newMode => {
    if (newMode === 'add') {
      resetForm()
    }
  }
)

// 监听对话框显示，获取用户信息
watch(
  () => props.visible,
  visible => {
    if (visible) {
      fetchCurrentUser()
    }
  }
)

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
  resetForm()
}

// 编辑学院
const handleEdit = () => {
  emit('edit', props.college)
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
    submitting.value = true

    if (props.mode === 'add') {
      await createCollege(form)
      ElMessage.success('添加成功')
    } else if (props.mode === 'edit' && props.college) {
      await updateCollege(props.college.college_id, form)
      ElMessage.success('更新成功')
    }

    emit('success')
  } catch (error) {
    console.error('操作失败:', error)
    ElMessage.error('操作失败')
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
.college-info {
  margin-top: 20px;
}

.dialog-footer {
  text-align: right;
}
</style>
