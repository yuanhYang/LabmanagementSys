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
          <el-form-item label="工号" prop="teacher_id">
            <el-input v-model="form.teacher_id" placeholder="请输入工号" />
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
        <el-col :span="24">
          <el-form-item label="职位" prop="position">
            <el-input v-model="form.position" placeholder="请输入职位" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="联系电话" prop="telephone">
            <el-input v-model="form.telephone" placeholder="请输入联系电话" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="邮箱" prop="email">
            <el-input v-model="form.email" placeholder="请输入邮箱" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="入职日期" prop="hire_date">
            <el-date-picker
              v-model="form.hire_date"
              type="date"
              placeholder="YYYY-MM-DD"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              :default-value="defaultHireDate"
              style="width: 100%"
            />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="所属学院" prop="college">
            <el-select v-model="form.college" placeholder="选择学院" style="width: 100%">
              <el-option
                v-for="college in colleges"
                :key="college.college_id"
                :label="college.name"
                :value="college.college_id"
              />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="所属实验室" prop="lab">
            <el-select v-model="form.lab" placeholder="选择实验室" style="width: 100%">
              <el-option
                v-for="lab in labs"
                :key="lab.lab_id"
                :label="lab.name"
                :value="lab.lab_id"
              />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>

      <el-form-item label="地址" prop="address">
        <el-input v-model="form.address" type="textarea" :rows="2" placeholder="请输入地址" size="default" />
      </el-form-item>
    </el-form>

    <!-- 教师详情信息 -->
    <div v-if="mode === 'view' && teacher" class="teacher-info">
      <el-divider content-position="left">教师详情</el-divider>

      <el-descriptions :column="2" border>
        <el-descriptions-item label="工号">
          {{ teacher.teacher_id }}
        </el-descriptions-item>
        <el-descriptions-item label="姓名">
          {{ teacher.name }}
        </el-descriptions-item>
        <el-descriptions-item label="性别">
          {{ teacher.gender === 'M' ? '男' : '女' }}
        </el-descriptions-item>
        <el-descriptions-item label="职位">
          {{ teacher.position || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="联系电话">
          {{ teacher.telephone || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="邮箱">
          {{ teacher.email }}
        </el-descriptions-item>
        <el-descriptions-item label="所属学院">
          {{ teacher.college_name || '未分配' }}
        </el-descriptions-item>
        <el-descriptions-item label="所属实验室">
          {{ teacher.lab_name || '未分配' }}
        </el-descriptions-item>
        <el-descriptions-item label="入职日期">
          {{ teacher.hire_date ? formatDate(teacher.hire_date) : '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="地址">
          {{ teacher.address || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ formatDateTime(teacher.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ formatDateTime(teacher.updated_at) }}
        </el-descriptions-item>
      </el-descriptions>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button v-if="isAdmin && mode !== 'add' && props.teacher" @click="handleResetPassword">
          重置密码
        </el-button>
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
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { updateTeacher, createTeacher, type Teacher } from '../api/teachers'
import { setTeacherLoginPassword } from '../api/teachers'
import { getColleges, type College } from '../api/colleges'
import { getLabs, type Lab } from '../api/labs'
import { getCurrentUser } from '../api/auth'
import type { User } from '../api/auth'

interface Props {
  visible: boolean
  teacher: Teacher | null
  mode: 'view' | 'edit' | 'add'
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'success'): void
  (e: 'edit', teacher: Teacher | null): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

const defaultBirthDate = new Date(1985, 0, 1)
const defaultHireDate = new Date()

// 响应式数据
const formRef = ref()
const submitting = ref(false)
const colleges = ref<College[]>([])
const labs = ref<Lab[]>([])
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
  teacher_id: '',
  name: '',
  gender: 'M',
  birth_date: '',
  position: '',
  telephone: '',
  email: '',
  hire_date: '',
  address: '',
  college: null as number | null,
  lab: null as number | null,
})

// 表单验证规则
const rules = {
  teacher_id: [{ required: true, message: '请输入工号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  gender: [{ required: true, message: '请选择性别', trigger: 'change' }],
  birth_date: [{ required: true, message: '请选择出生日期', trigger: 'change' }],
  position: [{ required: true, message: '请输入职位', trigger: 'blur' }],
  telephone: [
    { required: true, message: '请输入联系电话', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号码', trigger: 'blur' }
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' },
  ],
  hire_date: [{ required: true, message: '请选择入职日期', trigger: 'change' }],
  address: [{ required: true, message: '请输入地址', trigger: 'blur' }],
  college: [{ required: true, message: '请选择学院', trigger: 'change' }],
}

// 计算属性
const dialogTitle = computed(() => {
  const titles = {
    view: '查看教师',
    edit: '编辑教师',
    add: '添加教师',
  }
  return titles[props.mode]
})

// 监听教师变化，更新表单
watch(
  () => props.teacher,
  newTeacher => {
    if (newTeacher && (props.mode === 'edit' || props.mode === 'view')) {
      form.teacher_id = newTeacher.teacher_id
      form.name = newTeacher.name
      form.gender = newTeacher.gender || 'M'
      form.birth_date = newTeacher.birth_date || ''
      form.position = newTeacher.position || ''
      form.telephone = newTeacher.telephone || ''
      form.email = newTeacher.email
      form.hire_date = newTeacher.hire_date || ''
      form.address = newTeacher.address || ''
      form.college = newTeacher.college || null
      form.lab = newTeacher.lab || null
    } else if (props.mode === 'add') {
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

// 监听对话框显示，获取用户信息和学院列表
watch(
  () => props.visible,
  async visible => {
    if (visible) {
      await fetchCurrentUser()
      // 只有管理员才获取学院列表和实验室列表
      if (isAdmin.value) {
        fetchColleges()
        fetchLabs()
      }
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

// 获取学院列表
const fetchColleges = async () => {
  try {
    const response = await getColleges()
    colleges.value = response.results
  } catch (error) {
    console.error('获取学院列表失败:', error)
  }
}

// 获取实验室列表
const fetchLabs = async () => {
  try {
    const response = await getLabs()
    labs.value = response.results
  } catch (error) {
    console.error('获取实验室列表失败:', error)
  }
}

// 重置表单
const resetForm = () => {
  form.teacher_id = ''
  form.name = ''
  form.gender = 'M'
  form.birth_date = ''
  form.position = ''
  form.telephone = ''
  form.email = ''
  form.hire_date = ''
  form.address = ''
  form.college = null
  form.lab = null
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  if (props.mode === 'add') resetForm()
}

// 编辑教师
const handleEdit = () => {
  emit('edit', props.teacher)
}

const handleResetPassword = async () => {
  if (!isAdmin.value || !props.teacher) return
  try {
    await ElMessageBox.confirm('确定要将该教师密码重置为默认密码吗？', '重置密码', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    const res = await setTeacherLoginPassword(props.teacher.id, { reset_default: true })
    ElMessage.success(res.message || '密码已重置')
  } catch (e) {
    if (e !== 'cancel') {
      console.error('重置教师密码失败:', e)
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

    // 格式化日期为YYYY-MM-DD格式
    const formatDateForAPI = (dateStr: string) => {
      if (!dateStr) return ''
      // 如果已经是YYYY-MM-DD格式，直接返回
      if (/^\d{4}-\d{2}-\d{2}$/.test(dateStr)) {
        return dateStr
      }
      // 处理ISO格式或其他格式
      const date = new Date(dateStr)
      if (isNaN(date.getTime())) {
        return ''
      }
      return date.toISOString().split('T')[0]
    }

    const formData = {
      teacher_id: form.teacher_id,
      name: form.name,
      gender: form.gender,
      birth_date: formatDateForAPI(form.birth_date),
      position: form.position,
      telephone: form.telephone,
      email: form.email,
      hire_date: formatDateForAPI(form.hire_date),
      address: form.address,
      college: form.college!,
      lab: form.lab,
    }

    if (props.mode === 'edit' && props.teacher) {
      await updateTeacher(props.teacher.id, formData)
      ElMessage.success('教师信息更新成功')
    } else if (props.mode === 'add') {
      await createTeacher(formData)
      ElMessage.success('教师创建成功')
    }

    emit('success')
  } catch (error) {
    console.error('操作失败:', error)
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

onMounted(() => {
  // 初始化时获取用户信息
  fetchCurrentUser()
})
</script>

<style scoped>
.teacher-info {
  margin-top: 20px;
}

.dialog-footer {
  text-align: right;
}

/* 响应式设计 - 平板设备 */
@media (max-width: 1024px) {
  .el-dialog {
    width: 90% !important;
    max-width: 600px;
  }
}

/* 响应式设计 - 手机设备 */
@media (max-width: 768px) {
  .el-dialog {
    width: 95% !important;
    max-width: none;
    margin: 5vh auto !important;
  }

  .el-form-item__label {
    font-size: 14px;
    line-height: 1.4;
    padding-bottom: 5px;
  }

  .el-input__inner,
  .el-select__input {
    font-size: 14px;
    height: 40px;
    line-height: 40px;
  }

  .el-date-editor {
    width: 100% !important;
  }

  .el-form-item {
    margin-bottom: 18px;
  }

  .el-row {
    margin: 0;
  }

  .el-col {
    width: 100% !important;
    margin-bottom: 10px;
  }

  .el-col[class*="span-"] {
    flex: 0 0 100% !important;
    max-width: 100% !important;
  }

  .dialog-footer {
    text-align: center;
    padding: 10px 0;
  }

  .dialog-footer .el-button {
    width: 45%;
    margin: 0 2.5%;
  }
}

/* 响应式设计 - 小屏手机 */
@media (max-width: 480px) {
  .el-dialog {
    width: 98% !important;
    margin: 2vh auto !important;
  }

  .el-dialog__header {
    padding: 15px 15px 10px;
  }

  .el-dialog__body {
    padding: 15px;
  }

  .el-dialog__footer {
    padding: 10px 15px 15px;
  }

  .el-form-item__label {
    font-size: 13px;
    padding-bottom: 3px;
  }

  .el-input__inner,
  .el-select__input {
    font-size: 13px;
    height: 38px;
    line-height: 38px;
  }

  .el-form-item {
    margin-bottom: 15px;
  }

  .dialog-footer .el-button {
    width: 48%;
    margin: 0 1%;
    font-size: 14px;
  }

  .teacher-info .el-descriptions {
    font-size: 13px;
  }

  .teacher-info .el-descriptions__label {
    font-size: 12px;
  }
}

/* 响应式设计 - 超小屏设备 */
@media (max-width: 360px) {
  .el-dialog {
    width: 100% !important;
    margin: 0 !important;
    border-radius: 0;
  }

  .el-dialog__header {
    padding: 12px 12px 8px;
  }

  .el-dialog__body {
    padding: 12px;
  }

  .el-dialog__footer {
    padding: 8px 12px 12px;
  }

  .el-form-item__label {
    font-size: 12px;
  }

  .el-input__inner,
  .el-select__input {
    font-size: 12px;
    height: 36px;
    line-height: 36px;
  }

  .dialog-footer .el-button {
    width: 49%;
    font-size: 13px;
    height: 36px;
  }
}
</style>
