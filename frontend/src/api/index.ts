import axios, { AxiosError } from 'axios'
import { ElMessage } from 'element-plus'
import { TokenManager } from '../utils/auth'

// 全局路由跳转函数
let globalRouter: any = null

export const setGlobalRouter = (router: any) => {
  globalRouter = router
}

/** 会话失效后仍允许请求的接口（登录、注册、验证码、学院列表等），避免挂起后无法重新登录或注册 */
function isPublicPathWhenSessionSuspended(url: string): boolean {
  const path = url.split('?')[0]
  if (path.startsWith('/auth/')) return true
  if (path.includes('/users/login')) return true
  return false
}

function redirectToLoginIfNeeded() {
  if (window.location.pathname === '/login' || window.location.pathname === '/register') return
  if (globalRouter) {
    globalRouter.push('/login')
  } else {
    window.location.href = '/login'
  }
}

// 创建axios实例
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器：附加 Token；若已因 401 挂起会话，则不再发出需认证的请求（减少连环报错）
api.interceptors.request.use(
  config => {
    if (TokenManager.isApiSuspended()) {
      const url = config.url || ''
      if (!isPublicPathWhenSessionSuspended(url)) {
        const aborted = new AxiosError('登录已失效', 'ERR_SESSION_EXPIRED', config)
        ;(aborted as AxiosError & { isSessionExpired?: boolean }).isSessionExpired = true
        return Promise.reject(aborted)
      }
    }
    const token = TokenManager.getToken()
    if (token) {
      config.headers.Authorization = `Token ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  },
)

// 响应拦截器 - 处理错误
api.interceptors.response.use(
  response => {
    return response
  },
  error => {
    if (error.response?.status === 401) {
      const url = error.config?.url || ''
      const isLoginRequest = url.includes('/users/login')
      // 登录页输错密码等：不挂起全局会话，由登录表单自行提示
      if (!isLoginRequest) {
        if (!TokenManager.isApiSuspended()) {
          TokenManager.suspendApiAfterAuthFailure()
          TokenManager.clearAuth()
          ElMessage.warning('登录已过期，请重新登录')
          redirectToLoginIfNeeded()
        }
      }
    } else if (error.response?.status === 403) {
      const errorMessage = error.response?.data?.error || '权限不足'
      if (errorMessage.includes('禁止登录')) {
        if (!TokenManager.isApiSuspended()) {
          TokenManager.suspendApiAfterAuthFailure()
          TokenManager.clearAuth()
          ElMessage.warning(errorMessage)
          redirectToLoginIfNeeded()
        }
      }
    }
    return Promise.reject(error)
  },
)

export default api
