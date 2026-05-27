<template>
  <!-- 与登录页共用 AuthLayout；注册字段多，使用宽卡片 + 分步降低首屏压力 -->
  <AuthLayout :wide-card="true" slogan="学生在线注册，教师账号由管理员统一开通">
    <div class="register-page">
      <header class="register-page__head">
        <h2 class="register-page__title">学生注册</h2>
        <p class="register-page__sub">分步填写信息，最后一步提交并校验邮箱验证码</p>
      </header>

      <el-alert type="info" :closable="false" show-icon class="register-page__hint">
        <template #title>教师用户说明</template>
        <template #default>
          教师账号由管理员创建，无需在此注册；如需开通请联系管理员。
        </template>
      </el-alert>

      <!-- 移动端用简洁步骤条，避免横向标题溢出 -->
      <el-steps
        :active="registerStep"
        finish-status="success"
        align-center
        class="register-page__steps"
        :simple="isMobile"
      >
        <el-step title="基本信息" />
        <el-step title="联系与学院" />
        <el-step title="账户与验证" />
      </el-steps>

      <!-- size="large"：单行输入/选择/日期统一高度；地址等多行框单独 default，见下 -->
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        class="register-page__form"
        size="large"
        :label-width="isMobile ? 'auto' : '100px'"
        :label-position="isMobile ? 'top' : 'right'"
        @submit.prevent="onRegisterClick"
      >
        <!-- 第一步：学籍与个人信息 -->
        <div v-show="registerStep === 0" class="register-page__step-body">
          <el-row :gutter="20">
            <el-col :xs="24" :sm="12">
              <el-form-item label="学号" prop="student_id">
                <el-input v-model="form.student_id" placeholder="请输入学号" @blur="checkStudentId" />
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12">
              <el-form-item label="姓名" prop="name">
                <el-input v-model="form.name" placeholder="请输入姓名" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="20">
            <el-col :xs="24" :sm="12">
              <el-form-item label="性别" prop="gender">
                <el-select v-model="form.gender" placeholder="请选择性别" style="width: 100%">
                  <el-option label="男" value="M" />
                  <el-option label="女" value="F" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12">
              <el-form-item label="出生日期" prop="birth_date">
                <el-date-picker
                  v-model="form.birth_date"
                  type="date"
                  placeholder="请选择出生日期"
                  style="width: 100%"
                  format="YYYY-MM-DD"
                  value-format="YYYY-MM-DD"
                />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="20">
            <el-col :xs="24" :sm="12">
              <el-form-item label="班级编号" prop="class_no">
                <el-input v-model="form.class_no" placeholder="如：计算机2024-1" />
                <div class="form-hint">示例：计算机2024-1、软件2024-1</div>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12">
              <el-form-item label="入学时间" prop="in_date">
                <el-date-picker
                  v-model="form.in_date"
                  type="date"
                  placeholder="请选择入学时间"
                  style="width: 100%"
                  format="YYYY-MM-DD"
                  value-format="YYYY-MM-DD"
                />
              </el-form-item>
            </el-col>
          </el-row>
        </div>

        <!-- 第二步：联系方式 + 学院 -->
        <div v-show="registerStep === 1" class="register-page__step-body">
          <el-row :gutter="20">
            <el-col :xs="24" :sm="12">
              <el-form-item label="手机号码" prop="telephone">
                <el-input v-model="form.telephone" placeholder="请输入手机号码" />
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12">
              <el-form-item label="邮箱" prop="email">
                <el-input v-model="form.email" placeholder="请输入邮箱" @blur="checkEmail" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="地址" prop="address" class="register-page__item--block">
            <el-input
              v-model="form.address"
              type="textarea"
              size="default"
              :rows="isMobile ? 2 : 3"
              placeholder="请输入详细地址"
            />
          </el-form-item>
          <el-form-item label="所属学院" prop="college">
            <el-select
              v-model="form.college"
              placeholder="请选择所属学院"
              style="width: 100%"
              filterable
              :loading="collegesLoading"
              :disabled="collegesLoading"
            >
              <el-option v-for="c in colleges" :key="c.id" :label="c.name" :value="c.id" />
            </el-select>
          </el-form-item>
        </div>

        <!-- 第三步：密码 + 邮箱验证码 -->
        <div v-show="registerStep === 2" class="register-page__step-body">
          <el-row :gutter="20">
            <el-col :xs="24" :sm="12">
              <el-form-item label="密码" prop="password">
                <el-input v-model="form.password" type="password" placeholder="请输入密码" show-password />
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12">
              <el-form-item label="确认密码" prop="password_confirm">
                <el-input
                  v-model="form.password_confirm"
                  type="password"
                  placeholder="请再次输入密码"
                  show-password
                />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="验证码" prop="verification_code">
            <div class="register-page__code-row">
              <el-input v-model="form.verification_code" placeholder="请输入邮箱验证码" class="register-page__code-input" />
              <el-button
                type="primary"
                size="large"
                :loading="sendingCode"
                :disabled="!form.email || !isEmailValid"
                class="register-page__send-code"
                @click="sendCode"
              >
                {{ sendingCode ? '发送中...' : '发送验证码' }}
              </el-button>
            </div>
          </el-form-item>
        </div>

        <div class="register-page__nav">
          <el-button v-if="registerStep > 0" @click="prevStep">上一步</el-button>
          <div class="register-page__nav-spacer" />
          <el-button v-if="registerStep < 2" type="primary" @click="nextStep">下一步</el-button>
          <el-button v-else type="primary" :loading="loading" @click="onRegisterClick">注册</el-button>
        </div>

        <div class="register-page__footer">
          <el-link type="primary" :underline="false" @click="goToLogin">已有账号？立即登录</el-link>
        </div>
      </el-form>
    </div>
  </AuthLayout>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useMediaQuery } from '@vueuse/core'
import { ElMessage, ElMessageBox } from 'element-plus'
import AuthLayout from '../layouts/AuthLayout.vue'
import {
  sendVerificationCode,
  studentRegister,
  getColleges,
  checkEmailAvailability,
  checkStudentIdAvailability,
  type StudentRegistrationRequest,
  type College,
} from '../api/auth'

const router = useRouter()

/** 与原先 window.innerWidth < 768 一致，用于表单项纵向排布 */
const isMobile = useMediaQuery('(max-width: 767px)')

const formRef = ref()
const loading = ref(false)
const sendingCode = ref(false)
const colleges = ref<College[]>([])
const isEmailValid = ref(false)
const isStudentIdValid = ref(false)
const collegesLoading = ref(false)

/** 当前分步：0 基本信息 → 1 联系与学院 → 2 账户与验证码 */
const registerStep = ref(0)

/** 每步需通过校验的字段（顺序与模板分区一致） */
const STEP_FIELDS: string[][] = [
  ['student_id', 'name', 'gender', 'birth_date', 'class_no', 'in_date'],
  ['telephone', 'email', 'address', 'college'],
  ['password', 'password_confirm', 'verification_code'],
]

let emailCheckTimer: number | null = null
let studentIdCheckTimer: number | null = null

const COLLEGES_CACHE_KEY = 'colleges_cache'
const COLLEGES_CACHE_EXPIRY = 'colleges_cache_expiry'
const CACHE_DURATION = 30 * 60 * 1000

const form = reactive<StudentRegistrationRequest>({
  student_id: '',
  name: '',
  gender: 'M',
  birth_date: '',
  class_no: '',
  telephone: '',
  in_date: '',
  address: '',
  college: 0,
  email: '',
  password: '',
  password_confirm: '',
  verification_code: '',
})

const rules = {
  student_id: [
    { required: true, message: '请输入学号', trigger: 'blur' },
    { pattern: /^\d+$/, message: '学号必须为数字', trigger: 'blur' },
  ],
  name: [
    { required: true, message: '请输入姓名', trigger: 'blur' },
    { min: 2, max: 20, message: '姓名长度在2到20个字符', trigger: 'blur' },
  ],
  gender: [{ required: true, message: '请选择性别', trigger: 'change' }],
  birth_date: [{ required: true, message: '请选择出生日期', trigger: 'change' }],
  class_no: [{ required: true, message: '请输入班级编号', trigger: 'blur' }],
  telephone: [
    { required: true, message: '请输入手机号码', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号码', trigger: 'blur' },
  ],
  in_date: [{ required: true, message: '请选择入学时间', trigger: 'change' }],
  address: [
    { required: true, message: '请输入地址', trigger: 'blur' },
    { min: 5, message: '地址至少5个字符', trigger: 'blur' },
  ],
  college: [{ required: true, message: '请选择所属学院', trigger: 'change' }],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' },
  ],
  password_confirm: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    {
      validator: (_rule: unknown, value: string, callback: (e?: Error) => void) => {
        if (value !== form.password) {
          callback(new Error('两次输入密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur',
    },
  ],
  verification_code: [
    { required: true, message: '请输入验证码', trigger: 'blur' },
    { pattern: /^\d{6}$/, message: '验证码必须为6位数字', trigger: 'blur' },
  ],
}

const checkEmail = async () => {
  if (emailCheckTimer) {
    clearTimeout(emailCheckTimer)
  }

  emailCheckTimer = window.setTimeout(async () => {
    if (!form.email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
      isEmailValid.value = false
      return
    }

    try {
      const result = await checkEmailAvailability({ email: form.email })
      isEmailValid.value = result.available
      if (!result.available) {
        ElMessage.warning(result.message)
      }
    } catch (error) {
      console.error('检查邮箱失败:', error)
      isEmailValid.value = false
    }
  }, 500)
}

const checkStudentId = async () => {
  if (studentIdCheckTimer) {
    clearTimeout(studentIdCheckTimer)
  }

  studentIdCheckTimer = window.setTimeout(async () => {
    if (!form.student_id || !/^\d+$/.test(form.student_id)) {
      isStudentIdValid.value = false
      return
    }

    try {
      const result = await checkStudentIdAvailability({ student_id: form.student_id })
      isStudentIdValid.value = result.available
      if (!result.available) {
        ElMessage.warning(result.message)
      }
    } catch (error) {
      console.error('检查学号失败:', error)
      isStudentIdValid.value = false
    }
  }, 500)
}

const sendCode = async () => {
  if (!form.email) {
    ElMessage.warning('请先输入邮箱')
    return
  }

  if (!isEmailValid.value) {
    ElMessage.warning('邮箱不可用，请检查邮箱地址')
    return
  }

  try {
    sendingCode.value = true
    await sendVerificationCode({
      email: form.email,
      purpose: '注册验证',
    })
    ElMessage.success('验证码已发送到您的邮箱')
  } catch (error: unknown) {
    console.error('发送验证码失败:', error)
    const err = error as { response?: { data?: { error?: string } } }
    ElMessage.error(err.response?.data?.error || '发送验证码失败')
  } finally {
    sendingCode.value = false
  }
}

/** 仅校验当前步骤字段，通过后进入下一步 */
const nextStep = async () => {
  if (!formRef.value) return
  const fields = STEP_FIELDS[registerStep.value]
  try {
    await formRef.value.validateField(fields)
    registerStep.value += 1
  } catch {
    // Element Plus 已在表单项上展示错误，无需额外提示
  }
}

const prevStep = () => {
  if (registerStep.value > 0) {
    registerStep.value -= 1
  }
}

/** 最后一步：全表校验 + 远端注册（逻辑与改版前一致） */
const onRegisterClick = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()

    if (!isEmailValid.value) {
      ElMessage.warning('邮箱不可用，请检查邮箱地址')
      return
    }

    if (!isStudentIdValid.value) {
      ElMessage.warning('学号不可用，请检查学号')
      return
    }

    loading.value = true

    const response = await studentRegister(form)

    ElMessage.success('注册成功！')

    await ElMessageBox.alert(
      `注册成功！\n学号：${response.student_id}\n姓名：${response.name}\n\n请使用学号登录系统。`,
      '注册成功',
      {
        confirmButtonText: '去登录',
        type: 'success',
      }
    )

    router.push('/login')
  } catch (error: unknown) {
    console.error('注册失败:', error)
    const err = error as { response?: { data?: { error?: string } } }
    ElMessage.error(err.response?.data?.error || '注册失败，请检查输入信息')
  } finally {
    loading.value = false
  }
}

const goToLogin = () => {
  router.push('/login')
}

const loadColleges = async () => {
  try {
    collegesLoading.value = true

    const cachedColleges = localStorage.getItem(COLLEGES_CACHE_KEY)
    const cacheExpiry = localStorage.getItem(COLLEGES_CACHE_EXPIRY)

    if (cachedColleges && cacheExpiry) {
      const now = Date.now()
      const expiryTime = parseInt(cacheExpiry, 10)

      if (now < expiryTime) {
        colleges.value = JSON.parse(cachedColleges) as College[]
        collegesLoading.value = false
        return
      }
    }

    const fetchedColleges = await getColleges()
    colleges.value = fetchedColleges

    const newExpiryTime = Date.now() + CACHE_DURATION
    localStorage.setItem(COLLEGES_CACHE_KEY, JSON.stringify(fetchedColleges))
    localStorage.setItem(COLLEGES_CACHE_EXPIRY, newExpiryTime.toString())
  } catch (error) {
    console.error('获取学院列表失败:', error)

    const cachedColleges = localStorage.getItem(COLLEGES_CACHE_KEY)
    if (cachedColleges) {
      console.log('使用过期缓存数据')
      colleges.value = JSON.parse(cachedColleges) as College[]
    } else {
      ElMessage.error('获取学院列表失败')
    }
  } finally {
    collegesLoading.value = false
  }
}

onMounted(() => {
  loadColleges()
})
</script>

<style scoped>
.register-page {
  width: 100%;
}

.register-page__head {
  text-align: center;
  margin-bottom: 16px;
}

.register-page__title {
  margin: 0 0 6px;
  font-size: 22px;
  font-weight: 600;
  color: #0f172a;
}

.register-page__sub {
  margin: 0;
  font-size: 13px;
  color: var(--auth-text-muted);
  line-height: 1.5;
}

.register-page__hint {
  margin-bottom: 20px;
}

.register-page__steps {
  margin-bottom: 22px;
}

.register-page__form :deep(.el-form-item) {
  margin-bottom: 18px;
}

/* 多行地址单独一行，避免与双列表单栅格混在一起 */
.register-page__item--block {
  display: block;
}

.register-page__step-body {
  min-height: 120px;
}

.register-page__step-body :deep(.el-input),
.register-page__step-body :deep(.el-select),
.register-page__step-body :deep(.el-date-editor) {
  width: 100%;
}

.form-hint {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  line-height: 1.4;
}

/* 验证码与发送按钮同一行：大屏横排，小屏自动折行 */
.register-page__code-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
  width: 100%;
}

.register-page__code-input {
  flex: 1 1 200px;
  min-width: 0;
}

.register-page__send-code {
  flex: 0 0 auto;
  min-width: 112px;
}

.register-page__nav {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid #e2e8f0;
}

.register-page__nav-spacer {
  flex: 1;
}

.register-page__footer {
  text-align: center;
  margin-top: 16px;
}

@media (max-width: 767px) {
  .register-page__steps :deep(.el-step__title) {
    font-size: 12px;
  }
}
</style>
