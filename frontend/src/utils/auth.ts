// Token管理工具类
export class TokenManager {
  private static readonly TOKEN_KEY = 'token'
  private static readonly USER_KEY = 'user'

  /**
   * 登录态失效（如 401）后挂起：后续需认证的请求在 axios 层直接拒绝，避免并发一堆失败提示。
   * 登录成功或用户主动登出后应解除。
   */
  private static apiSuspendedAfterAuthFailure = false

  /** 是否已因会话失效挂起 API（除白名单外不再发出请求） */
  static isApiSuspended(): boolean {
    return this.apiSuspendedAfterAuthFailure
  }

  /** 401 等导致会话作废时调用：先于 clearAuth，阻止后续请求发出 */
  static suspendApiAfterAuthFailure(): void {
    this.apiSuspendedAfterAuthFailure = true
  }

  /** 登录成功或主动登出后恢复，允许正常请求 */
  static releaseApiSuspension(): void {
    this.apiSuspendedAfterAuthFailure = false
  }

  // 保存Token
  static setToken(token: string): void {
    this.releaseApiSuspension()
    localStorage.setItem(this.TOKEN_KEY, token)
  }

  // 获取Token
  static getToken(): string | null {
    return localStorage.getItem(this.TOKEN_KEY)
  }

  // 清除Token
  static clearToken(): void {
    localStorage.removeItem(this.TOKEN_KEY)
    localStorage.removeItem(this.USER_KEY)
  }

  // 检查Token是否存在
  static hasToken(): boolean {
    return !!this.getToken()
  }

  // 保存用户信息
  static setUser(user: any): void {
    localStorage.setItem(this.USER_KEY, JSON.stringify(user))
  }

  // 获取用户信息
  static getUser(): any | null {
    const userStr = localStorage.getItem(this.USER_KEY)
    return userStr ? JSON.parse(userStr) : null
  }

  // 清除所有认证信息（不解除 api 挂起：会话过期场景需保持挂起到重新登录）
  static clearAuth(): void {
    this.clearToken()
  }

  /** 用户主动登出：清认证并解除挂起，便于在未登录页继续调用注册/学院等接口 */
  static clearAuthAndReleaseSuspension(): void {
    this.clearToken()
    this.releaseApiSuspension()
  }

  // 检查认证状态
  static isAuthenticated(): boolean {
    return this.hasToken() && !!this.getUser()
  }

  // 检查用户是否被冻结或禁止登录
  static isUserFrozenOrBanned(user: any): boolean {
    if (!user) return false

    // 使用新的状态字段
    return user.status === 'frozen' || user.status === 'banned'
  }

  // 检查用户是否被禁止登录
  static isUserBanned(user: any): boolean {
    if (!user) return false

    // 使用新的状态字段
    return user.status === 'banned'
  }

  // 检查用户是否被冻结
  static isUserFrozen(user: any): boolean {
    if (!user) return false

    // 使用新的状态字段
    return user.status === 'frozen'
  }
}
