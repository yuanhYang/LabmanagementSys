import api from './index'

// 统一消息类型定义（包含通知和站内信）
export interface Message {
  message_id: number
  sender: number
  sender_name: string
  recipient?: number
  recipient_name: string
  subject: string
  content: string
  message_type:
  | 'borrow_request'
  | 'system_notice'
  | 'personal'
  | 'reminder'
  | 'announcement'
  | 'maintenance'
  message_type_display: string
  scope: 'all' | 'students' | 'teachers' | 'admins' | 'individual'
  scope_display: string
  status: 'unread' | 'read' | 'archived' | 'draft' | 'published'
  status_display: string
  borrow_request?: number
  published_at?: string
  expires_at?: string
  email_sent: boolean
  email_sent_at?: string
  is_read: boolean
  created_at: string
  updated_at: string
}

export interface CreateMessageRequest {
  recipient?: number
  subject: string
  content: string
  message_type?:
  | 'borrow_request'
  | 'system_notice'
  | 'personal'
  | 'reminder'
  | 'announcement'
  | 'maintenance'
  scope?: 'all' | 'students' | 'teachers' | 'admins' | 'individual'
  borrow_request?: number
  expires_at?: string
  send_email?: boolean
  email_recipients?: string
}

// 当发送邮件时的响应类型
export interface MessageEmailResponse {
  success: boolean
  message: string
  email_sent: boolean
  email_sent_at: string | null
  message_id: number
  subject: string
  recipient: number | null
  recipient_name: string | null
}

export interface UpdateMessageRequest {
  subject?: string
  content?: string
  message_type?:
  | 'borrow_request'
  | 'system_notice'
  | 'personal'
  | 'reminder'
  | 'announcement'
  | 'maintenance'
  scope?: 'all' | 'students' | 'teachers' | 'admins' | 'individual'
  status?: 'unread' | 'read' | 'archived' | 'draft' | 'published'
  expires_at?: string
}

// 获取消息列表
export const getMessages = (params?: {
  message_type?: string
  scope?: string
  sent?: string
  status?: string
  page?: number
  page_size?: number
  search?: string
  exclude_message_type?: string
}): Promise<{ results: Message[]; count: number }> => {
  return api.get('/messages/', { params }).then(res => res.data)
}

// 消息流（用于仪表盘/按周月筛选等）
export const getMessageFeed = (params?: {
  period?: 'week' | 'month' | 'all'
  include_unread?: boolean
  search?: string
  read_status?: 'unread' | 'read'
  page?: number
  page_size?: number
  start?: string
  end?: string
  scope?: string
  sent?: string
  exclude_message_type?: string
}): Promise<{ results: Message[]; count: number; next?: string | null; previous?: string | null }> => {
  return api.get('/messages/feed/', { params }).then(res => res.data)
}

// 获取消息详情
export const getMessage = (id: number): Promise<Message> => {
  return api.get(`/messages/${id}/`).then(res => res.data)
}

// 创建消息
export const createMessage = (data: CreateMessageRequest): Promise<Message | MessageEmailResponse> => {
  return api.post('/messages/', data).then(res => res.data)
}

// 更新消息
export const updateMessage = (id: number, data: UpdateMessageRequest): Promise<Message> => {
  return api.put(`/messages/${id}/`, data).then(res => res.data)
}

// 删除消息
export const deleteMessage = (id: number): Promise<void> => {
  return api.delete(`/messages/${id}/`).then(res => res.data)
}

// 获取未读消息数量
export const getUnreadMessageCount = (): Promise<{ unread_count: number }> => {
  return api.get('/messages/unread_count/').then(res => res.data)
}

// 群发/范围通知：每人已读明细（发送者或管理员可查）
export interface MessageReadReceipt {
  user_id: number
  user_name: string
  read_at: string
}

export interface MessageReadReceiptsResponse {
  message_id: number
  scope: string
  audience_expected: number | null
  read_count: number
  unread_estimate?: number
  reads_truncated: boolean
  reads: MessageReadReceipt[]
}

export const getMessageReadReceipts = (
  id: number,
  params?: { limit?: number }
): Promise<MessageReadReceiptsResponse> => {
  return api.get(`/messages/${id}/read_receipts/`, { params }).then(res => res.data)
}

// 标记消息为已读
export const markMessageAsRead = (id: number): Promise<{ message: string }> => {
  return api.post(`/messages/${id}/mark_read/`).then(res => res.data)
}

// 归档消息
export const archiveMessage = (id: number): Promise<{ message: string }> => {
  return api.post(`/messages/${id}/archive/`).then(res => res.data)
}

// 标记所有消息为已读
export const markAllMessagesAsRead = (): Promise<{ message: string }> => {
  return api.post('/messages/mark_all_read/').then(res => res.data)
}

// 发布消息（用于通知类消息）
export const publishMessage = (id: number): Promise<Message> => {
  return api.post(`/messages/${id}/publish/`).then(res => res.data)
}

// 撤回消息
export const recallMessage = (id: number): Promise<void> => {
  return api.post(`/messages/${id}/recall/`).then(res => res.data)
}

// 发送借用请求消息
export const sendBorrowRequestMessage = (data: {
  recipient: number
  device: number
  expected_borrow_date: string
  expected_return_date: string
  purpose: string
}): Promise<Message> => {
  return api
    .post('/messages/', {
      recipient: data.recipient,
      subject: `设备借用请求`,
      content: `学生请求借用设备，借用日期：${data.expected_borrow_date}，归还日期：${data.expected_return_date}，用途：${data.purpose}`,
      message_type: 'borrow_request',
      scope: 'individual',
    })
    .then(res => res.data)
}
