import api from './index'

// 实验室相关接口
export interface Lab {
  lab_id: number
  name: string
  location: string
  principal: string
  principal_teacher_id?: number | null
  principal_teacher_no?: string | null
  description: string
  college: number
  college_name: string
  device_count: number
  available_devices: number
  borrowed_devices: number
  maintenance_devices: number
  created_at: string
  updated_at: string
}

export interface CreateLabRequest {
  name: string
  location: string
  principal: string
  college: number
  description?: string
}

export interface UpdateLabRequest {
  name?: string
  location?: string
  principal?: string
  college?: number
  description?: string
}

// 实验室API
export const getLabs = (params?: {
  page?: number
  page_size?: number
  search?: string
}): Promise<{
  count: number
  next: string | null
  previous: string | null
  results: Lab[]
}> => {
  return api.get('/labs/', { params }).then(res => res.data)
}

export const getLab = (id: number): Promise<Lab> => {
  return api.get(`/labs/${id}/`).then(res => res.data)
}

export const createLab = (data: CreateLabRequest): Promise<Lab> => {
  return api.post('/labs/', data).then(res => res.data)
}

export const updateLab = (id: number, data: UpdateLabRequest): Promise<Lab> => {
  return api.put(`/labs/${id}/`, data).then(res => res.data)
}

export const deleteLab = (id: number): Promise<void> => {
  return api.delete(`/labs/${id}/`).then(res => res.data)
}

export const getLabDevices = (id: number): Promise<any[]> => {
  return api.get(`/labs/${id}/devices/`).then(res => res.data)
}

export const setLabPrincipalTeacher = (id: number, teacher_id: number): Promise<Lab> => {
  return api.post(`/labs/${id}/set_principal_teacher/`, { teacher_id }).then(res => res.data)
}
