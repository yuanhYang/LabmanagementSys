import api from './index'

export interface College {
  id: number
  college_id: string
  name: string
  description?: string
  dean?: string
  contact_phone?: string
  contact_email?: string
  address?: string
  student_count?: number
  teacher_count?: number
  lab_count?: number
  device_count?: number
  created_at: string
  updated_at: string
}

export interface CollegeListResponse {
  count: number
  next: string | null
  previous: string | null
  results: College[]
}

export interface CollegeListParams {
  page?: number
  page_size?: number
  search?: string
}

export interface CreateCollegeRequest {
  college_id: string
  name: string
  description?: string
  dean?: string
  contact_phone?: string
  contact_email?: string
  address?: string
}

export interface UpdateCollegeRequest {
  name: string
  description?: string
  dean?: string
  contact_phone?: string
  contact_email?: string
  address?: string
}

export interface CollegeBulkAssignRequest {
  entity_type: 'student' | 'teacher'
  identifiers: string | string[]
}

export interface CollegeBulkAssignResponse {
  success: boolean
  entity_type: 'student' | 'teacher'
  college_id: string
  input_count: number
  success_count: number
  missing_count: number
  missing: string[]
}

// 获取学院列表
export const getColleges = (params?: CollegeListParams): Promise<CollegeListResponse> => {
  return api.get('/colleges/', { params }).then(res => res.data)
}

// 获取学院详情
export const getCollege = (collegeId: string): Promise<College> => {
  return api.get(`/colleges/${collegeId}/`).then(res => res.data)
}

// 创建学院
export const createCollege = (data: CreateCollegeRequest): Promise<College> => {
  return api.post('/colleges/', data).then(res => res.data)
}

// 更新学院
export const updateCollege = (collegeId: string, data: UpdateCollegeRequest): Promise<College> => {
  return api.put(`/colleges/${collegeId}/`, data).then(res => res.data)
}

// 删除学院
export const deleteCollege = (collegeId: string): Promise<void> => {
  return api.delete(`/colleges/${collegeId}/`).then(res => res.data)
}

// 批量导入成员到学院
export const bulkAssignCollegeMembers = (
  collegeId: string | number,
  data: CollegeBulkAssignRequest
): Promise<CollegeBulkAssignResponse> => {
  return api.post(`/colleges/${collegeId}/bulk_assign/`, data).then(res => res.data)
}
