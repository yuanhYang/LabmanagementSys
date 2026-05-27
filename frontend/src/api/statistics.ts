import api from './index'

// 统计相关接口
export interface DashboardStats {
  total_students: number
  total_devices: number
  total_labs: number
  borrowed_devices: number
  available_devices: number
  overdue_borrows: number
  maintenance_devices: number
}

export interface DeviceStatusDistribution {
  status: string
  count: number
}

export interface BorrowTrend {
  date: string
  count: number
}

export interface LoginStats {
  date: string
  login_count: number
  unique_users: number
}

// 统计API
export const getDashboardStats = (): Promise<DashboardStats> => {
  return api.get('/statistics/dashboard/').then(res => res.data)
}

export const getDeviceStatusDistribution = (): Promise<DeviceStatusDistribution[]> => {
  return api.get('/statistics/device_status_distribution/').then(res => res.data)
}

export const getBorrowTrends = (): Promise<BorrowTrend[]> => {
  return api.get('/statistics/borrow_trends/').then(res => res.data)
}

export const getBorrowTrendsByDays = (days: number = 30): Promise<BorrowTrend[]> => {
  return api.get('/statistics/borrow_trends/', { params: { days } }).then(res => res.data)
}

export const getLoginStats = (days: number = 7): Promise<LoginStats[]> => {
  return api.get('/statistics/login_stats/', { params: { days } }).then(res => res.data)
}
