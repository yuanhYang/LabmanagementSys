import api from './index'

// 通知类型定义
export interface Notification {
  notification_id: number
  sender: number
  sender_name: string
  title: string
  content: string
  notification_type: 'system' | 'reminder' | 'announcement' | 'maintenance'
  notification_type_display: string
  scope: 'all' | 'students' | 'teachers' | 'admins'
  scope_display: string
  status: 'draft' | 'published' | 'archived'
  status_display: string
  published_at?: string
  expires_at?: string
  email_sent: boolean
  email_sent_at?: string
  is_read: boolean
  created_at: string
  updated_at: string
}

export interface CreateNotificationRequest {
  title: string
  content: string
  notification_type?: 'system' | 'reminder' | 'announcement' | 'maintenance'
  scope?: 'all' | 'students' | 'teachers' | 'admins'
  expires_at?: string
}

export interface UpdateNotificationRequest {
  title?: string
  content?: string
  notification_type?: 'system' | 'reminder' | 'announcement' | 'maintenance'
  scope?: 'all' | 'students' | 'teachers' | 'admins'
  status?: 'draft' | 'published' | 'archived'
  expires_at?: string
}

// 获取通知列表
export const getNotifications = (params?: {
  notification_type?: string
  scope?: string
  status?: string
  page?: number
  page_size?: number
}): Promise<{ results: Notification[]; count: number }> => {
  return api.get('/notifications/', { params }).then(res => res.data)
}

// 获取通知详情
export const getNotification = (id: number): Promise<Notification> => {
  return api.get(`/notifications/${id}/`).then(res => res.data)
}

// 创建通知
export const createNotification = (data: CreateNotificationRequest): Promise<Notification> => {
  return api.post('/notifications/', data).then(res => res.data)
}

// 更新通知
export const updateNotification = (
  id: number,
  data: UpdateNotificationRequest
): Promise<Notification> => {
  return api.put(`/notifications/${id}/`, data).then(res => res.data)
}

// 删除通知
export const deleteNotification = (id: number): Promise<void> => {
  return api.delete(`/notifications/${id}/`).then(res => res.data)
}

// 获取未读通知数量
export const getUnreadNotificationCount = (): Promise<{ unread_count: number }> => {
  return api.get('/notifications/unread_count/').then(res => res.data)
}

// 标记通知为已读
export const markNotificationAsRead = (id: number): Promise<{ message: string }> => {
  return api.post(`/notifications/${id}/mark_read/`).then(res => res.data)
}

// 标记所有通知为已读
export const markAllNotificationsAsRead = (): Promise<{ message: string }> => {
  return api.post('/notifications/mark_all_read/').then(res => res.data)
}

// 发布通知
export const publishNotification = (id: number): Promise<Notification> => {
  return api.post(`/notifications/${id}/publish/`).then(res => res.data)
}

// 归档通知
export const archiveNotification = (id: number): Promise<Notification> => {
  return api.post(`/notifications/${id}/archive/`).then(res => res.data)
}
