import api from './index'

// 借用请求类型定义
export interface BorrowRequest {
  request_id: number
  student: number
  student_name: string
  student_id: string
  student_class?: string
  student_phone?: string
  device: number
  device_id?: number
  device_name: string
  device_model: string
  device_lab?: string
  device_status?: string
  device_status_display?: string
  teacher?: number
  teacher_name?: string
  request_date: string
  expected_borrow_date: string
  expected_return_date: string
  purpose: string
  status: 'pending' | 'approved' | 'rejected' | 'cancelled'
  status_display: string
  teacher_response?: string
  response_date?: string
  borrow_time_tag?: string
  created_at: string
  updated_at: string
}

export interface CreateBorrowRequestRequest {
  device: number
  teacher: number
  expected_borrow_date: string
  expected_return_date: string
  purpose: string
  send_email_notification?: boolean
}

// 当发送邮件时的响应类型
export interface BorrowRequestEmailResponse {
  success: boolean
  message: string
  email_sent: boolean
  email_sent_at: string | null
  request_id: number
  device_name: string
  teacher_name: string | null
  student_name: string
}

export interface UpdateBorrowRequestRequest {
  expected_borrow_date?: string
  expected_return_date?: string
  purpose?: string
}

export interface ApproveBorrowRequestRequest {
  response?: string
  send_email_notification?: boolean
}

export interface RejectBorrowRequestRequest {
  reject_reason?: string
  send_email_notification?: boolean
}

// 获取借用请求列表
export const getBorrowRequests = (params?: {
  status?: string
  student?: number
  teacher?: number
  device?: number
  search?: string
  page?: number
  page_size?: number
}): Promise<{ results: BorrowRequest[]; count: number }> => {
  return api.get('/borrow-requests/', { params }).then(res => res.data)
}

// 获取借用请求详情
export const getBorrowRequest = (id: number): Promise<BorrowRequest> => {
  return api.get(`/borrow-requests/${id}/`).then(res => res.data)
}

// 创建借用请求
export const createBorrowRequest = (data: CreateBorrowRequestRequest): Promise<BorrowRequest | BorrowRequestEmailResponse> => {
  return api.post('/borrow-requests/', data).then(res => res.data)
}

// 更新借用请求
export const updateBorrowRequest = (
  id: number,
  data: UpdateBorrowRequestRequest
): Promise<BorrowRequest> => {
  return api.put(`/borrow-requests/${id}/`, data).then(res => res.data)
}

// 删除借用请求
export const deleteBorrowRequest = (id: number): Promise<void> => {
  return api.delete(`/borrow-requests/${id}/`).then(res => res.data)
}

// 批准借用请求
export const approveBorrowRequest = (
  id: number,
  data: ApproveBorrowRequestRequest
): Promise<BorrowRequest> => {
  return api.post(`/borrow-requests/${id}/approve/`, data).then(res => res.data)
}

// 拒绝借用请求
export const rejectBorrowRequest = (
  id: number,
  data: RejectBorrowRequestRequest
): Promise<BorrowRequest> => {
  return api.post(`/borrow-requests/${id}/reject/`, data).then(res => res.data)
}

// 取消借用请求
export const cancelBorrowRequest = (id: number): Promise<BorrowRequest> => {
  return api.post(`/borrow-requests/${id}/cancel/`).then(res => res.data)
}

// 获取设备相关的教师列表
export const getDeviceTeachers = (deviceId: number): Promise<any[]> => {
  return api.get(`/devices/${deviceId}/teachers/`).then(res => res.data)
}
