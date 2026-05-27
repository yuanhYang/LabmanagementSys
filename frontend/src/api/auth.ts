import api from './index'

// 用户登录
export interface LoginRequest {
  username: string
  password: string
}

export interface LoginResponse {
  token: string
  user: User
}

export interface User {
  id: number
  user_id: string
  username: string
  name: string
  email: string
  domain_id: number
  is_active: boolean
  is_staff: boolean
  is_superuser: boolean
  status: 'normal' | 'frozen' | 'banned' // 用户状态
  user_type: 'admin' | 'student' | 'teacher' // 用户类型
  roles: Role[]
  permissions: Permission[]
  created_at: string
  updated_at: string
}

export interface Role {
  role_id: number
  name: string
  description: string
}

export interface Permission {
  perm_id: number
  resource: string
  action: string
  description: string
}

export interface UpdateUserRequest {
  name?: string
  email?: string
}

export interface ChangePasswordRequest {
  current_password: string
  new_password: string
}

export interface ImpersonateRequest {
  user_id?: string
  username?: string
}

export interface ImpersonateResponse {
  token: string
  user: User
  message?: string
}

// 登录API
export const login = (data: LoginRequest): Promise<LoginResponse> => {
  return api.post('/users/login/', data).then(res => res.data)
}

// 登出API
export const logout = (): Promise<void> => {
  return api.post('/users/logout/').then(res => res.data)
}

// 获取用户列表（用于搜索）
export const getUsers = (params?: { search?: string }): Promise<{ results: User[] }> => {
  return api.get('/users/', { params }).then(res => res.data)
}

// 获取当前用户信息
export const getCurrentUser = (): Promise<User> => {
  return api.get('/users/me/').then(res => res.data)
}

// 更新用户信息
export const updateUser = (data: UpdateUserRequest): Promise<User> => {
  return api.put('/users/me/', data).then(res => res.data)
}

// 修改密码
export const changePassword = (data: ChangePasswordRequest): Promise<void> => {
  return api.post('/users/change_password/', data).then(res => res.data)
}

// 管理员调试：切换用户（模拟登录）
export const impersonateUser = (data: ImpersonateRequest): Promise<ImpersonateResponse> => {
  return api.post('/users/impersonate/', data).then(res => res.data)
}

// 注册相关接口
export interface College {
  id: number
  college_id: string
  name: string
  description?: string
  dean?: string
  contact_phone?: string
  contact_email?: string
  address?: string
}

export interface StudentRegistrationRequest {
  student_id: string
  name: string
  gender: 'M' | 'F'
  birth_date: string
  class_no: string
  telephone: string
  in_date: string
  address: string
  college: number
  email: string
  password: string
  password_confirm: string
  verification_code: string
}

export interface VerificationCodeRequest {
  email: string
  purpose?: string
}

export interface VerificationCodeVerifyRequest {
  email: string
  code: string
}

export interface CheckAvailabilityRequest {
  email?: string
  student_id?: string
}

// 发送验证码
export const sendVerificationCode = (
  data: VerificationCodeRequest
): Promise<{ message: string; email: string }> => {
  return api.post('/auth/send-verification-code/', data).then(res => res.data)
}

// 验证验证码
export const verifyCode = (
  data: VerificationCodeVerifyRequest
): Promise<{ message: string; verified: boolean }> => {
  return api.post('/auth/verify-code/', data).then(res => res.data)
}

// 学生注册
export const studentRegister = (
  data: StudentRegistrationRequest
): Promise<{ message: string; student_id: string; name: string }> => {
  return api.post('/auth/register/', data).then(res => res.data)
}

// 获取学院列表
export const getColleges = (): Promise<College[]> => {
  return api.get('/auth/colleges/').then(res => res.data)
}

// 检查邮箱是否可用
export const checkEmailAvailability = (
  data: CheckAvailabilityRequest
): Promise<{ email: string; available: boolean; message: string }> => {
  return api.post('/auth/check-email/', data).then(res => res.data)
}

// 检查学号是否可用
export const checkStudentIdAvailability = (
  data: CheckAvailabilityRequest
): Promise<{ student_id: string; available: boolean; message: string }> => {
  return api.post('/auth/check-student-id/', data).then(res => res.data)
}
