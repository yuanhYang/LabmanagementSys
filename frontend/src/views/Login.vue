<template>
  <!-- 分栏认证壳：左品牌 + 右表单，动效与令牌见 auth-tokens.css -->
  <AuthLayout :narrow-card="true">
    <div class="login-page">
      <header class="login-page__head">
        <h2 class="login-page__title">欢迎登录</h2>
        <p class="login-page__sub">请使用学号或工号登录系统</p>
      </header>

      <el-alert
        v-if="isMockMode"
        type="info"
        :closable="false"
        show-icon
        class="login-page__mock"
        title="Mock 模式已启用（无需后端）"
        description="演示账号：admin/admin123，教师：t001/123456，学生：20240001/123456"
      />

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        class="login-page__form"
        label-position="top"
        @submit.prevent="handleSubmit"
      >
        <el-form-item label="学号 / 工号" prop="username">
          <el-input v-model="form.username" placeholder="请输入学号/工号" size="large" clearable>
            <template #prefix>
              <el-icon class="login-page__input-icon"><User /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item label="密码" prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            size="large"
            show-password
            @keyup.enter="handleSubmit"
          >
            <template #prefix>
              <el-icon class="login-page__input-icon"><Lock /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item class="login-page__submit-wrap">
          <el-button type="primary" size="large" class="login-page__submit" :loading="loading" @click="handleSubmit">
            登录
          </el-button>
        </el-form-item>

        <div class="login-page__links">
          <el-link type="primary" :underline="false" @click="goToRegister">没有账号？立即注册</el-link>
        </div>
      </el-form>
    </div>
  </AuthLayout>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import AuthLayout from '../layouts/AuthLayout.vue'
import { login } from '../api/auth'
import { TokenManager } from '../utils/auth'

const router = useRouter()

const formRef = ref()
const loading = ref(false)

/** 与 VITE_USE_MOCK 一致：开启时走后端 Mock，无需真实服务 */
const isMockMode = (import.meta.env.VITE_USE_MOCK ?? 'false').toString() === 'true'

const form = reactive({
  username: '',
  password: '',
})

const rules = {
  username: [{ required: true, message: '请输入学号/工号', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' },
  ],
}

const handleSubmit = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
    loading.value = true

    const response = await login({
      username: form.username,
      password: form.password,
    })

    TokenManager.setToken(response.token)
    TokenManager.setUser(response.user)

    ElMessage.success('登录成功')
    router.push('/management')
  } catch (error) {
    console.error('登录失败:', error)
    ElMessage.error('学号/工号或密码错误')
  } finally {
    loading.value = false
  }
}

const goToRegister = () => {
  router.push('/register')
}
</script>

<style scoped>
.login-page {
  width: 100%;
}

.login-page__head {
  text-align: center;
  margin-bottom: 24px;
}

.login-page__title {
  margin: 0 0 8px;
  font-size: 22px;
  font-weight: 600;
  color: #0f172a;
  letter-spacing: 0.02em;
}

.login-page__sub {
  margin: 0;
  font-size: 14px;
  color: var(--auth-text-muted);
  line-height: 1.5;
}

.login-page__mock {
  margin-bottom: 18px;
}

.login-page__form :deep(.el-form-item__label) {
  font-weight: 500;
  color: #334155;
}

.login-page__input-icon {
  color: #94a3b8;
  font-size: 18px;
}

.login-page__submit-wrap {
  margin-bottom: 12px;
  margin-top: 8px;
}

.login-page__submit {
  width: 100%;
  height: 46px;
  font-size: 16px;
  font-weight: 500;
  border-radius: var(--auth-radius-lg);
  transition: transform var(--auth-transition), box-shadow var(--auth-transition);
}

.login-page__submit:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 8px 20px rgba(64, 158, 255, 0.35);
}

.login-page__links {
  text-align: center;
  padding-top: 4px;
}
</style>
