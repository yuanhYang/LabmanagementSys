import api from './index'

// 设备相关接口
export interface Device {
  device_id: number
  name: string
  model: string
  purchase_date: string
  status: 'available' | 'borrowed' | 'maintenance' | 'damaged' | 'retired'
  status_display: string
  lab: number
  lab_name: string
  lab_location: string
  current_borrower?: number
  current_borrow_date?: string
  current_expected_return_date?: string
  description: string
  borrow_count: number
  current_borrower_info?: {
    student_name: string
    student_id: string
    student_class: string
    borrow_date: string
    expected_return_date: string
  }
  maintenance_count: number
  last_maintenance?: {
    date: string
    content: string
    personnel: string
  }
  created_at: string
  updated_at: string
}

export interface CreateDeviceRequest {
  name: string
  model: string
  purchase_date: string
  lab: number
  description?: string
}

export interface UpdateDeviceRequest {
  name?: string
  model?: string
  purchase_date?: string
  status?: string
  lab?: number
  description?: string
}

// 设备API
export const getDevices = (params?: {
  page?: number
  page_size?: number
  search?: string
  status?: string
  lab?: number
}): Promise<{
  count: number
  next: string | null
  previous: string | null
  results: Device[]
}> => {
  return api.get('/devices/', { params }).then(res => res.data)
}

export const getDevice = (id: number): Promise<Device> => {
  return api.get(`/devices/${id}/`).then(res => res.data)
}

export const createDevice = (data: CreateDeviceRequest): Promise<Device> => {
  return api.post('/devices/', data).then(res => res.data)
}

export const updateDevice = (id: number, data: UpdateDeviceRequest): Promise<Device> => {
  return api.put(`/devices/${id}/`, data).then(res => res.data)
}

export const deleteDevice = (id: number): Promise<void> => {
  return api.delete(`/devices/${id}/`).then(res => res.data)
}

export const getDeviceBorrowHistory = (id: number): Promise<any[]> => {
  return api.get(`/devices/${id}/borrow_history/`).then(res => res.data)
}

export const getDeviceMaintenanceHistory = (id: number): Promise<any[]> => {
  return api.get(`/devices/${id}/maintenance_history/`).then(res => res.data)
}

export const getDeviceDetailInfo = (
  id: number
): Promise<{
  device: Device
  current_borrow: any | null
  borrow_history: any[]
  maintenance_history: any[]
  statistics: {
    total_borrows: number
    current_borrows: number
    returned_borrows: number
    overdue_borrows: number
    maintenance_count: number
  }
}> => {
  return api.get(`/devices/${id}/detail_info/`).then(res => res.data)
}
