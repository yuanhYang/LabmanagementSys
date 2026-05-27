import { createRouter, createWebHistory } from 'vue-router'
import DeviceManagement from '../views/DeviceManagement.vue'
import Login from '../views/Login.vue'
import Register from '../views/Register.vue'
import { TokenManager } from '../utils/auth'

const routes = [
  {
    path: '/',
    redirect: '/login',
  },
  {
    path: '/login',
    name: 'Login',
    component: Login,
    meta: { transition: 'auth' },
  },
  {
    path: '/register',
    name: 'Register',
    component: Register,
    meta: { transition: 'auth' },
  },
  /**
   * 管理端只保留带 tab 的一条路由，避免 /management 与 /management/:tab 两条记录
   * 导致切换菜单时组件被销毁重建，activeMenu 会先回到默认 dashboard 再同步 URL（闪一下仪表板）。
   */
  {
    path: '/management',
    redirect: '/management/dashboard',
  },
  {
    path: '/management/:tab',
    name: 'DeviceManagement',
    component: DeviceManagement,
    meta: { requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫
router.beforeEach((to, _from, next) => {
  const authed = TokenManager.isAuthenticated()

  if (to.meta.requiresAuth && !authed) {
    // 需要认证但未登录，跳转到登录页
    next('/login')
  } else if ((to.path === '/login' || to.path === '/register' || to.path === '/') && authed) {
    // 已登录仍访问认证页时进入管理端
    next('/management')
  } else {
    next()
  }
})

export default router
