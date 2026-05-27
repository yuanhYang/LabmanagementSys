<template>
  <el-dialog
    :model-value="visible"
    title="个人信息"
    :width="isMobile ? '92%' : '800px'"
    @close="handleClose"
  >
    <el-tabs v-model="activeTab" class="profile-tabs">
      <!-- 基本信息 -->
      <el-tab-pane label="基本信息" name="basic">
        <el-form
          ref="basicFormRef"
          :model="basicForm"
          :rules="basicRules"
          :label-width="isMobile ? 'auto' : '120px'"
          :label-position="isMobile ? 'top' : 'right'"
          size="large"
        >
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="用户ID" prop="user_id">
                <el-input v-model="basicForm.user_id" disabled />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="用户名" prop="username">
                <el-input v-model="basicForm.username" disabled />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="姓名" prop="name">
                <el-input v-model="basicForm.name" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="邮箱" prop="email">
                <el-input v-model="basicForm.email" />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="管理域" prop="domain_id">
                <el-input-number v-model="basicForm.domain_id" :min="1" disabled />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="用户类型">
                <el-tag :type="getUserTypeTagType(basicForm.user_type)">
                  {{ getUserTypeDisplay(basicForm.user_type) }}
                </el-tag>
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="账户状态">
                <el-tag :type="getStatusTagType(basicForm.status)">
                  {{ getStatusDisplay(basicForm.status) }}
                </el-tag>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="激活状态">
                <el-tag :type="basicForm.is_active ? 'success' : 'danger'">
                  {{ basicForm.is_active ? '已激活' : '未激活' }}
                </el-tag>
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="创建时间">
                <el-input :value="formatDate(basicForm.created_at)" disabled />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="更新时间">
                <el-input :value="formatDate(basicForm.updated_at)" disabled />
              </el-form-item>
            </el-col>
          </el-row>
        </el-form>
      </el-tab-pane>

      <!-- 角色权限 -->
      <el-tab-pane label="角色权限" name="permissions">
        <div class="permissions-section">
          <h4>用户角色</h4>
          <div class="roles-list">
            <el-tag v-for="role in userRoles" :key="role.role_id" type="primary" class="role-tag">
              {{ role.name }}
            </el-tag>
            <el-empty v-if="userRoles.length === 0" description="暂无角色" />
          </div>

          <h4 style="margin-top: 30px">用户权限</h4>
          <div class="permissions-list">
            <el-table :data="userPermissions" stripe>
              <el-table-column prop="resource" label="资源" width="150" />
              <el-table-column prop="action" label="操作" width="120" />
              <el-table-column prop="description" label="描述" />
            </el-table>
            <el-empty v-if="userPermissions.length === 0" description="暂无权限" />
          </div>
        </div>
      </el-tab-pane>

      <!-- 修改密码 -->
      <el-tab-pane label="修改密码" name="password">
        <el-form
          ref="passwordFormRef"
          :model="passwordForm"
          :rules="passwordRules"
          :label-width="isMobile ? 'auto' : '120px'"
          :label-position="isMobile ? 'top' : 'right'"
          size="large"
        >
          <el-form-item label="当前密码" prop="current_password">
            <el-input
              v-model="passwordForm.current_password"
              type="password"
              show-password
              placeholder="请输入当前密码"
            />
          </el-form-item>

          <el-form-item label="新密码" prop="new_password">
            <el-input
              v-model="passwordForm.new_password"
              type="password"
              show-password
              placeholder="请输入新密码"
            />
          </el-form-item>

          <el-form-item label="确认密码" prop="confirm_password">
            <el-input
              v-model="passwordForm.confirm_password"
              type="password"
              show-password
              placeholder="请再次输入新密码"
            />
          </el-form-item>
        </el-form>
      </el-tab-pane>
    </el-tabs>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button
          v-if="activeTab === 'basic'"
          type="primary"
          @click="handleUpdateBasic"
          :loading="basicSubmitting"
        >
          保存修改
        </el-button>
        <el-button
          v-if="activeTab === 'password'"
          type="primary"
          @click="handleUpdatePassword"
          :loading="passwordSubmitting"
        >
          修改密码
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getCurrentUser, updateUser, changePassword } from '../api/auth'
import type { User } from '../api/auth'

interface Props {
  visible: boolean
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'success'): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const activeTab = ref('basic')
const basicFormRef = ref()
const passwordFormRef = ref()
const basicSubmitting = ref(false)
const passwordSubmitting = ref(false)

const isMobile = ref(false)

const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

// 用户信息
const currentUser = ref<User | null>(null)

// 基本信息表单
const basicForm = reactive({
  user_id: '',
  username: '',
  name: '',
  email: '',
  domain_id: 1,
  is_active: true,
  status: 'normal' as 'normal' | 'frozen' | 'banned',
  user_type: 'admin' as 'admin' | 'student' | 'teacher',
  created_at: '',
  updated_at: '',
})

// 密码修改表单
const passwordForm = reactive({
  current_password: '',
  new_password: '',
  confirm_password: '',
})

// 表单验证规则
const basicRules = {
  name: [
    { required: true, message: '请输入姓名', trigger: 'blur' },
    { min: 2, max: 50, message: '姓名长度在 2 到 50 个字符', trigger: 'blur' },
  ],
  email: [{ type: 'email', message: '请输入正确的邮箱地址', trigger: 'blur' }],
}

const passwordRules = {
  current_password: [{ required: true, message: '请输入当前密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度在 6 到 20 个字符', trigger: 'blur' },
  ],
  confirm_password: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    {
      validator: (_rule: any, value: string, callback: (error?: Error) => void) => {
        if (value !== passwordForm.new_password) {
          callback(new Error('两次输入密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur',
    },
  ],
}

// 计算属性
const userRoles = computed(() => {
  return currentUser.value?.roles || []
})

const userPermissions = computed(() => {
  return currentUser.value?.permissions || []
})

// 监听对话框显示
watch(
  () => props.visible,
  async visible => {
    if (visible) {
      await fetchUserInfo()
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

// 获取用户信息
const fetchUserInfo = async () => {
  try {
    const user = await getCurrentUser()
    currentUser.value = user

    // 更新基本信息表单
    Object.assign(basicForm, {
      user_id: user.user_id,
      username: user.username,
      name: user.name,
      email: user.email,
      domain_id: user.domain_id,
      is_active: user.is_active,
      status: user.status,
      user_type: user.user_type,
      created_at: user.created_at,
      updated_at: user.updated_at,
    })
  } catch (error) {
    console.error('获取用户信息失败:', error)
    ElMessage.error('获取用户信息失败')
  }
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  resetForms()
}

// 重置表单
const resetForms = () => {
  passwordForm.current_password = ''
  passwordForm.new_password = ''
  passwordForm.confirm_password = ''
  activeTab.value = 'basic'
}

// 更新基本信息
const handleUpdateBasic = async () => {
  if (!basicFormRef.value) return

  try {
    await basicFormRef.value.validate()
    basicSubmitting.value = true

    await updateUser({
      name: basicForm.name,
      email: basicForm.email,
    })

    ElMessage.success('个人信息更新成功')
    emit('success')
    handleClose()
  } catch (error) {
    console.error('更新个人信息失败:', error)
    ElMessage.error('更新个人信息失败')
  } finally {
    basicSubmitting.value = false
  }
}

// 修改密码
const handleUpdatePassword = async () => {
  if (!passwordFormRef.value) return

  try {
    await passwordFormRef.value.validate()
    passwordSubmitting.value = true

    await changePassword({
      current_password: passwordForm.current_password,
      new_password: passwordForm.new_password,
    })

    ElMessage.success('密码修改成功')
    emit('success')
    handleClose()
  } catch (error) {
    console.error('修改密码失败:', error)
    ElMessage.error('修改密码失败')
  } finally {
    passwordSubmitting.value = false
  }
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

// 获取状态标签类型
const getStatusTagType = (status: string) => {
  switch (status) {
    case 'normal':
      return 'success'
    case 'frozen':
      return 'warning'
    case 'banned':
      return 'danger'
    default:
      return 'info'
  }
}

// 获取状态显示文本
const getStatusDisplay = (status: string) => {
  switch (status) {
    case 'normal':
      return '正常'
    case 'frozen':
      return '冻结'
    case 'banned':
      return '禁止'
    default:
      return '未知'
  }
}

// 获取用户类型标签类型
const getUserTypeTagType = (userType: string) => {
  switch (userType) {
    case 'admin':
      return 'danger'
    case 'teacher':
      return 'primary'
    case 'student':
      return 'success'
    default:
      return 'info'
  }
}

// 获取用户类型显示文本
const getUserTypeDisplay = (userType: string) => {
  switch (userType) {
    case 'admin':
      return '管理员'
    case 'teacher':
      return '教师'
    case 'student':
      return '学生'
    default:
      return '未知'
  }
}
</script>

<style scoped>
.profile-tabs {
  margin-top: 20px;
}

.permissions-section h4 {
  margin: 20px 0 15px 0;
  color: #303133;
  font-weight: 600;
}

.roles-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 20px;
}

.role-tag {
  margin: 0;
}

.permissions-list {
  margin-top: 10px;
}

.dialog-footer {
  text-align: right;
}

/* 响应式设计 */
@media (max-width: 768px) {
  :deep(.el-dialog) {
    margin: 3vh auto !important;
  }

  :deep(.el-dialog__body) {
    padding: 14px 12px;
  }

  :deep(.el-tabs__header) {
    margin: 0 0 10px 0;
  }

  :deep(.el-form-item) {
    margin-bottom: 12px;
  }

  :deep(.el-row) {
    margin-left: 0 !important;
    margin-right: 0 !important;
  }

  :deep(.el-col) {
    max-width: 100% !important;
    flex: 0 0 100% !important;
    margin-bottom: 6px;
  }

  :deep(.el-input),
  :deep(.el-input-number),
  :deep(.el-select),
  :deep(.el-date-editor) {
    width: 100% !important;
  }

  :deep(.el-input-number .el-input__wrapper) {
    width: 100% !important;
  }

}
</style>
