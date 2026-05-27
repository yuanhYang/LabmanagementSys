import api from './index'

// 借用记录相关接口
export interface BorrowRecord {
  record_id: number
  device: number
  student: number
  registered_by: number
  device_name: string
  device_model: string
  device_status: string
  student_name: string
  student_id: string
  student_class: string
  registered_by_name: string
  registered_by_id: string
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

export interface CreateBorrowRecordRequest {
  device: number
  student: number
  borrow_date: string
  expected_return_date: string
  notes?: string
}

export interface UpdateBorrowRecordRequest {
  device?: number
  student?: number
  borrow_date?: string
  expected_return_date?: string
  notes?: string
}

export interface ReturnDeviceRequest {
  return_date: string
  notes?: string
}

// 借用记录API
export const getBorrowRecords = (params?: {
  page?: number
  page_size?: number
  search?: string
  status?: string
  device?: number
  student?: number
}): Promise<{
  count: number
  next: string | null
  previous: string | null
  results: BorrowRecord[]
}> => {
  return api.get('/borrow-records/', { params }).then(res => res.data)
}

export const getBorrowRecord = (id: number): Promise<BorrowRecord> => {
  return api.get(`/borrow-records/${id}/`).then(res => res.data)
}

export const deleteBorrowRecord = (id: number): Promise<void> => {
  return api.delete(`/borrow-records/${id}/`).then(res => res.data)
}

export const createBorrowRecord = (data: CreateBorrowRecordRequest): Promise<BorrowRecord> => {
  return api.post('/borrow-records/', data).then(res => res.data)
}

export const updateBorrowRecord = (
  id: number,
  data: UpdateBorrowRecordRequest
): Promise<BorrowRecord> => {
  return api.put(`/borrow-records/${id}/`, data).then(res => res.data)
}

export const returnDevice = (id: number, data: ReturnDeviceRequest): Promise<BorrowRecord> => {
  return api.post(`/borrow-records/${id}/return_device/`, data).then(res => res.data)
}

export const getOverdueRecords = (): Promise<BorrowRecord[]> => {
  return api.get('/borrow-records/overdue/').then(res => res.data)
}
