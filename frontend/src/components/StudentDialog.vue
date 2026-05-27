<template>
  <el-dialog :model-value="visible" :title="dialogTitle" width="600px" @close="handleClose">
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="120px"
      size="large"
      :disabled="mode === 'view'"
    >
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="学号" prop="student_id">
            <el-input v-model="form.student_id" placeholder="请输入学号" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="姓名" prop="name">
            <el-input v-model="form.name" placeholder="请输入姓名" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="性别" prop="gender">
            <el-select v-model="form.gender" placeholder="选择性别" style="width: 100%">
              <el-option label="男" value="M" />
              <el-option label="女" value="F" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="出生日期" prop="birth_date">
            <el-date-picker
              v-model="form.birth_date"
              type="date"
              placeholder="YYYY-MM-DD"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              :default-value="defaultBirthDate"
              style="width: 100%"
            />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="班级" prop="class_no">
            <el-input v-model="form.class_no" placeholder="请输入班级" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="电话" prop="telephone">
            <el-input v-model="form.telephone" placeholder="请输入电话" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="邮箱" prop="email">
            <el-input v-model="form.email" placeholder="请输入邮箱" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="所属学院" prop="college">
            <el-select
              v-model="form.college"
              placeholder="请选择所属学院"
              style="width: 100%"
              clearable
            >
              <el-option
                v-for="college in colleges"
                :key="college.id"
                :label="college.name"
                :value="college.id"
              />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="学生状态" prop="status" v-if="isAdmin">
            <el-select v-model="form.status" placeholder="选择状态" style="width: 100%">
              <el-option label="正常" value="normal" />
              <el-option label="冻结" value="frozen" />
              <el-option label="禁止登录" value="banned" />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="入学时间" prop="in_date">
            <el-date-picker
              v-model="form.in_date"
              type="date"
              placeholder="YYYY-MM-DD"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              :default-value="defaultCurrentDate"
              style="width: 100%"
            />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="借用次数">
            <el-input :value="student?.borrow_count || 0" disabled />
          </el-form-item>
        </el-col>
      </el-row>

      <el-form-item label="地址">
        <el-input v-model="form.address" type="textarea" :rows="3" placeholder="请输入地址" size="default" />
      </el-form-item>
    </el-form>

    <!-- 学生详情信息 -->
    <div v-if="mode === 'view' && props.student" class="student-info">
      <el-divider content-position="left">学生详情</el-divider>

      <el-descriptions :column="2" border>
        <el-descriptions-item label="学生ID">
          {{ props.student.id }}
        </el-descriptions-item>
        <el-descriptions-item label="学号">
          {{ props.student.student_id }}
        </el-descriptions-item>
        <el-descriptions-item label="姓名">
          {{ props.student.name }}
        </el-descriptions-item>
        <el-descriptions-item label="性别">
          {{ props.student.gender_display }}
        </el-descriptions-item>
        <el-descriptions-item label="出生日期">
          {{ formatDate(props.student.birth_date) }}
        </el-descriptions-item>
        <el-descriptions-item label="班级">
          {{ props.student.class_no }}
        </el-descriptions-item>
        <el-descriptions-item label="电话">
          {{ props.student.telephone }}
        </el-descriptions-item>
        <el-descriptions-item label="入学时间">
          {{ formatDate(props.student.in_date) }}
        </el-descriptions-item>
        <el-descriptions-item label="地址">
          {{ props.student.address }}
        </el-descriptions-item>
        <el-descriptions-item label="所属学院">
          {{ props.student.college_name || '未分配' }}
        </el-descriptions-item>
        <el-descriptions-item label="邮箱">
          {{ props.student.email || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="用户名">
          {{ props.student.username }}
        </el-descriptions-item>
        <el-descriptions-item label="最后登录">
          {{ props.student.last_login ? formatDateTime(props.student.last_login) : '从未登录' }}
        </el-descriptions-item>
        <el-descriptions-item label="账户状态">
          <el-tag :type="props.student.is_active ? 'success' : 'danger'">
            {{ props.student.is_active ? '激活' : '未激活' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="用户状态">
          <el-tag :type="getStudentStatusType(props.student.user_status)">
            {{ getStudentStatusDisplay(props.student.user_status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="学生状态">
          <el-tag :type="getStudentStatusType(props.student.status)">
            {{ getStudentStatusDisplay(props.student.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="状态变更原因" v-if="props.student.status_reason">
          {{ props.student.status_reason }}
        </el-descriptions-item>
        <el-descriptions-item label="状态变更时间" v-if="props.student.status_changed_at">
          {{ formatDateTime(props.student.status_changed_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="借用次数">
          {{ props.student.borrow_count }}
        </el-descriptions-item>
        <el-descriptions-item label="总借用次数">
          {{ props.student.total_borrows }}
        </el-descriptions-item>
        <el-descriptions-item label="逾期次数">
          <el-tag :type="props.student.overdue_count > 0 ? 'danger' : 'success'">
            {{ props.student.overdue_count }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ formatDateTime(props.student.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ formatDateTime(props.student.updated_at) }}
        </el-descriptions-item>
      </el-descriptions>

      <!-- 当前借用信息 -->
      <div
        v-if="props.student.current_borrows && props.student.current_borrows.length > 0"
        class="current-borrows"
      >
        <el-divider content-position="left">当前借用设备</el-divider>
        <el-table :data="props.student.current_borrows" size="small">
          <el-table-column prop="device_name" label="设备名称" />
          <el-table-column prop="device_model" label="型号" />
          <el-table-column prop="borrow_date" label="借用日期">
            <template #default="{ row }">
              {{ formatDate(row.borrow_date) }}
            </template>
          </el-table-column>
          <el-table-column prop="expected_return_date" label="预期归还">
            <template #default="{ row }">
              {{ formatDate(row.expected_return_date) }}
            </template>
          </el-table-column>
          <el-table-column prop="status_display" label="状态">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)" size="small">
                {{ row.status_display }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- 学生详情信息 -->
    <div v-if="mode === 'view' && student" class="student-info">
      <el-divider content-position="left">学生详情</el-divider>

      <el-descriptions :column="2" border>
        <el-descriptions-item label="学号">
          {{ student.student_id }}
        </el-descriptions-item>
        <el-descriptions-item label="姓名">
          {{ student.name }}
        </el-descriptions-item>
        <el-descriptions-item label="性别">
          {{ student.gender === 'M' ? '男' : '女' }}
        </el-descriptions-item>
        <el-descriptions-item label="出生日期">
          {{ student.birth_date ? formatDate(student.birth_date) : '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="班级">
          {{ student.class_no }}
        </el-descriptions-item>
        <el-descriptions-item label="联系电话">
          {{ student.telephone || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="入学日期">
          {{ student.in_date ? formatDate(student.in_date) : '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="地址">
          {{ student.address || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="所属学院">
          {{ student.college_name || '未分配' }}
        </el-descriptions-item>
        <el-descriptions-item label="邮箱">
          {{ student.email || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="用户名">
          {{ student.username }}
        </el-descriptions-item>
        <el-descriptions-item label="最后登录">
          {{ student.last_login ? formatDateTime(student.last_login) : '从未登录' }}
        </el-descriptions-item>
        <el-descriptions-item label="账户状态">
          <el-tag :type="student.is_active ? 'success' : 'danger'">
            {{ student.is_active ? '激活' : '未激活' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="用户状态">
          <el-tag :type="getStatusType(student.user_status)">
            {{ getStatusDisplay(student.user_status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(student.status)">
            {{ getStatusDisplay(student.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="借用次数">
          {{ student.borrow_count || 0 }}
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ formatDateTime(student.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ formatDateTime(student.updated_at) }}
        </el-descriptions-item>
      </el-descriptions>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button v-if="isAdmin && mode !== 'add' && props.student" @click="handleResetPassword">
          重置密码
        </el-button>
        <el-button v-if="mode === 'view' && isAdmin" type="primary" @click="handleEdit">
          编辑
        </el-button>
        <el-button v-if="mode === 'view' && !isAdmin" type="primary" @click="handleEditProfile">
          编辑个人信息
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
import { ref, reactive, computed, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { createStudent, updateStudent } from '../api/students'
import { setStudentLoginPassword } from '../api/students'
import { getCurrentUser } from '../api/auth'
import api from '../api/index'
import type { Student } from '../api/students'
import type { User } from '../api/auth'

interface Props {
  visible: boolean
  student: Student | null
  mode: 'view' | 'edit' | 'add'
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'success'): void
  (e: 'edit', student: Student | null): void
  (e: 'editProfile'): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

const defaultBirthDate = new Date(2000, 0, 1)
const defaultCurrentDate = new Date()

// 响应式数据
const formRef = ref()
const submitting = ref(false)
const currentUser = ref<User | null>(null)
const colleges = ref<Array<{ id: number; name: string }>>([])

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
  student_id: '',
  name: '',
  gender: 'M' as 'M' | 'F',
  birth_date: '',
  class_no: '',
  telephone: '',
  email: '',
  in_date: '',
  address: '',
  college: null as number | null,
  status: 'normal' as 'normal' | 'frozen' | 'banned',
})

// 表单验证规则
const rules = {
  student_id: [{ required: true, message: '请输入学号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  gender: [{ required: true, message: '请选择性别', trigger: 'change' }],
  birth_date: [{ required: true, message: '请选择出生日期', trigger: 'change' }],
  class_no: [{ required: true, message: '请输入班级', trigger: 'blur' }],
  telephone: [{ required: true, message: '请输入电话', trigger: 'blur' }],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' },
  ],
  in_date: [{ required: true, message: '请选择入学时间', trigger: 'change' }],
}

// 获取当前用户信息
const fetchCurrentUser = async () => {
  try {
    currentUser.value = await getCurrentUser()
  } catch (error) {
    console.error('获取用户信息失败:', error)
  }
}

// 获取学院列表
const fetchColleges = async () => {
  try {
    const response = await api.get('/colleges/')
    colleges.value = response.data.results || response.data
  } catch (error) {
    console.error('获取学院列表失败:', error)
  }
}

// 计算属性
const dialogTitle = computed(() => {
  if (!isAdmin.value && props.mode === 'edit') {
    return '编辑个人信息'
  }
  const titles = {
    view: '查看学生',
    edit: '编辑学生',
    add: '添加学生',
  }
  return titles[props.mode]
})

const fillFormFromStudent = (s: Student) => {
  form.student_id = s.student_id
  form.name = s.name
  form.gender = s.gender
  form.birth_date = s.birth_date
  form.class_no = s.class_no
  form.telephone = s.telephone
  form.email = s.email || ''
  form.in_date = s.in_date
  form.address = s.address
  form.college = s.college
  form.status = s.status
}

// 监听学生变化，更新表单
watch(
  () => props.student,
  newStudent => {
    if (newStudent && (props.mode === 'edit' || props.mode === 'view')) {
      fillFormFromStudent(newStudent)
    } else if (props.mode === 'add') {
      resetForm()
    }
  },
  { immediate: true }
)

// 监听对话框显示，获取用户信息和学院列表
watch(
  () => props.visible,
  visible => {
    if (visible) {
      fetchCurrentUser()
      fetchColleges()
      // 解决“第二次打开编辑弹窗信息丢失”：visible 变化时也强制回填一次
      if (props.student && (props.mode === 'edit' || props.mode === 'view')) {
        fillFormFromStudent(props.student)
      }
    }
  }
)

// 重置表单
const resetForm = () => {
  form.student_id = ''
  form.name = ''
  form.gender = 'M'
  form.birth_date = ''
  form.class_no = ''
  form.telephone = ''
  form.email = ''
  form.in_date = ''
  form.address = ''
  form.college = null
  form.status = 'normal'
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  // 关闭时不强制清空：否则再次打开同一条记录（props 未变）会看到空表单
  if (props.mode === 'add') resetForm()
}

// 编辑模式
const handleEdit = () => {
  // 通过emit通知父组件切换到编辑模式
  emit('edit', props.student)
}

// 编辑个人信息（学生用户）
const handleEditProfile = () => {
  // 触发父组件的事件，让父组件处理跳转到用户资料编辑
  emit('editProfile')
}

const handleResetPassword = async () => {
  if (!isAdmin.value || !props.student) return
  try {
    await ElMessageBox.confirm('确定要将该学生密码重置为默认密码吗？', '重置密码', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    const res = await setStudentLoginPassword(props.student.id, { reset_default: true })
    ElMessage.success(res.message || '密码已重置')
  } catch (e) {
    if (e !== 'cancel') {
      console.error('重置学生密码失败:', e)
      ElMessage.error('重置密码失败')
    }
  }
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
    submitting.value = true

    const formData = {
      student_id: form.student_id,
      name: form.name,
      gender: form.gender,
      birth_date: form.birth_date,
      class_no: form.class_no,
      telephone: form.telephone,
      email: form.email,
      in_date: form.in_date,
      address: form.address,
      college: form.college,
      status: form.status,
    }

    if (props.mode === 'add') {
      // 只有管理员可以添加学生
      if (!isAdmin.value) {
        ElMessage.error('您没有权限添加学生')
        return
      }
      await createStudent(formData)
      ElMessage.success('学生添加成功')
    } else if (props.mode === 'edit' && props.student) {
      // 学生用户只能编辑自己的信息
      if (!isAdmin.value && currentUser.value) {
        // 检查是否为当前用户的学生记录
        if (props.student.student_id !== currentUser.value.user_id) {
          ElMessage.error('您只能编辑自己的信息')
          return
        }
      }
      await updateStudent(props.student.id, formData)
      ElMessage.success('学生信息更新成功')
    }

    emit('success')
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error('操作失败')
  } finally {
    submitting.value = false
  }
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

// 获取状态类型
const getStatusType = (status: string) => {
  const statusMap: Record<string, string> = {
    normal: 'success',
    frozen: 'warning',
    banned: 'danger',
  }
  return statusMap[status] || 'info'
}

// 获取状态显示文本
const getStatusDisplay = (status: string) => {
  const statusMap: Record<string, string> = {
    normal: '正常',
    frozen: '冻结',
    banned: '禁用',
  }
  return statusMap[status] || status
}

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
</script>

<style scoped>
.student-info {
  margin-top: 20px;
}

.current-borrows {
  margin-top: 20px;
}

.dialog-footer {
  text-align: right;
}
</style>
