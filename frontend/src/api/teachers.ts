import api from './index'

// 教师接口
export interface Teacher {
  id: number
  teacher_id: string
  user_id: string
  username: string
  name: string
  email: string
  gender?: string
  birth_date?: string
  position?: string
  telephone?: string
  hire_date?: string
  address?: string
  college?: number
  college_name?: string
  lab?: number | null
  lab_name?: string
  is_active: boolean
  is_admin?: boolean
  last_login: string | null
  created_at: string
  updated_at: string
  approved_borrows?: number
  pending_borrows?: number
  active_days?: number
  processing_efficiency?: number
  roles: Role[]
}

export interface Role {
  role_id: number
  name: string
  description: string
}

export interface TeacherListResponse {
  count: number
  next: string | null
  previous: string | null
  results: Teacher[]
}

export interface TeacherBorrowRecord {
  record_id: number
  student_name: string
  student_id: string
  device_name: string
  device_id: number
  borrow_date: string
  expected_return_date: string
  return_date: string | null
  status: string
  status_display: string
  notes: string | null
  created_at: string
}

export interface TeacherBorrowsResponse {
  count: number
  next: string | null
  previous: string | null
  results: TeacherBorrowRecord[]
}

export interface UpdateTeacherStatusRequest {
  is_active: boolean
  status: 'normal' | 'frozen' | 'banned'
  reason?: string
}

// 获取教师列表
export const getTeachers = (params?: {
  page?: number
  page_size?: number
  search?: string
  status?: string
}): Promise<TeacherListResponse> => {
  return api.get('/teachers/', { params }).then(res => res.data)
}

// 获取教师详情
export const getTeacherDetail = (id: number): Promise<Teacher> => {
  return api.get(`/teachers/${id}/`).then(res => res.data)
}

// 获取教师批准记录
export const getTeacherBorrows = (
  teacherId: number,
  params?: {
    page?: number
    page_size?: number
    status?: string
  }
): Promise<TeacherBorrowsResponse> => {
  return api.get(`/teachers/${teacherId}/borrows/`, { params }).then(res => res.data)
}

// 更新教师状态
export const updateTeacherStatus = (
  id: number,
  data: UpdateTeacherStatusRequest
): Promise<void> => {
  return api.put(`/teachers/${id}/status/`, data).then(res => res.data)
}

// 更新教师信息
export const updateTeacher = (id: number, data: Partial<Teacher>): Promise<Teacher> => {
  return api.put(`/teachers/${id}/`, data).then(res => res.data)
}

// 创建教师
export const createTeacher = (data: Partial<Teacher>): Promise<Teacher> => {
  return api.post('/teachers/', data).then(res => res.data)
}

// 获取教师统计信息
export const getTeacherStats = (
  teacherId: number
): Promise<{
  total_approved: number
  total_pending: number
  recent_activity: number
  approval_rate: number
}> => {
  return api.get(`/teachers/${teacherId}/stats/`).then(res => res.data)
}

export const setTeacherAdmin = (teacherId: number, is_admin: boolean): Promise<void> => {
  return api.post(`/teachers/${teacherId}/set_admin/`, { is_admin }).then(res => res.data)
}

// 管理员修改教师登录密码（或重置为默认）
export const setTeacherLoginPassword = (
  id: number,
  data: { new_password?: string; reset_default?: boolean }
): Promise<{ message: string }> => {
  return api.post(`/teachers/${id}/set_login_password/`, data).then(res => res.data)
}
