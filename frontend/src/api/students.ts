import api from './index'

// 学生相关接口
export interface Student {
  id: number
  student_id: string
  name: string
  gender: 'M' | 'F'
  gender_display: string
  birth_date: string
  class_no: string
  telephone: string
  in_date: string
  address: string
  college: number | null
  college_name: string
  status: 'normal' | 'frozen' | 'banned'
  status_reason?: string
  status_changed_at?: string
  borrow_count: number
  total_borrows: number
  current_borrows: BorrowRecord[]
  overdue_count: number
  // User相关字段
  user_id: string
  username: string
  email: string | null
  is_active: boolean
  last_login: string | null
  user_status: 'normal' | 'frozen' | 'banned'
  user_status_reason?: string
  user_status_changed_at?: string
  created_at: string
  updated_at: string
}

export interface BorrowRecord {
  record_id: number
  device: number
  student: number
  device_name: string
  device_model: string
  device_status: string
  student_name: string
  student_id: string
  student_class: string
  borrow_date: string
  expected_return_date: string
  return_date: string | null
  status: 'borrowed' | 'returned' | 'overdue' | 'lost'
  status_display: string
  notes: string
  is_overdue: boolean
  days_borrowed: number
  created_at: string
  updated_at: string
}

export interface CreateStudentRequest {
  student_id: string
  name: string
  gender: 'M' | 'F'
  birth_date: string
  class_no: string
  telephone: string
  in_date: string
  address: string
  college: number | null
  email: string
}

export interface UpdateStudentRequest {
  student_id?: string
  name?: string
  gender?: 'M' | 'F'
  birth_date?: string
  class_no?: string
  telephone?: string
  in_date?: string
  address?: string
  college?: number | null
  email?: string
}

export interface UpdateStudentStatusRequest {
  is_active: boolean
  status: 'normal' | 'frozen' | 'banned'
  reason?: string
}

// 学生API
export const getStudents = (params?: {
  page?: number
  page_size?: number
  search?: string
  class_no?: string
}): Promise<{
  count: number
  next: string | null
  previous: string | null
  results: Student[]
}> => {
  return api.get('/students/', { params }).then(res => res.data)
}

export const getStudent = (id: number): Promise<Student> => {
  return api.get(`/students/${id}/`).then(res => res.data)
}

export const createStudent = (data: CreateStudentRequest): Promise<Student> => {
  return api.post('/students/', data).then(res => res.data)
}

export const updateStudent = (id: number, data: UpdateStudentRequest): Promise<Student> => {
  return api.put(`/students/${id}/`, data).then(res => res.data)
}

export const deleteStudent = (id: number): Promise<void> => {
  return api.delete(`/students/${id}/`).then(res => res.data)
}

export const getStudentBorrowHistory = (id: number): Promise<BorrowRecord[]> => {
  return api.get(`/students/${id}/borrow_history/`).then(res => res.data)
}

// 获取当前学生信息
export const getCurrentStudent = (): Promise<Student> => {
  return api.post('/students/me/', {}).then(res => res.data)
}

// 获取当前学生的借用记录
export const getCurrentStudentBorrows = (): Promise<BorrowRecord[]> => {
  return api.post('/students/me_borrows/', {}).then(res => res.data)
}

// 更新学生状态
export const updateStudentStatus = (
  id: number,
  data: UpdateStudentStatusRequest
): Promise<void> => {
  return api.put(`/students/${id}/status/`, data).then(res => res.data)
}

// 管理员修改学生登录密码（或重置为默认）
export const setStudentLoginPassword = (
  id: number,
  data: { new_password?: string; reset_default?: boolean }
): Promise<{ message: string }> => {
  return api.post(`/students/${id}/set_login_password/`, data).then(res => res.data)
}
