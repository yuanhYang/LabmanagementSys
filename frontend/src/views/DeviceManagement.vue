<template>
  <div class="device-management">
    <el-container direction="horizontal" class="full-container">
      <!-- 侧边栏 -->
      <el-aside :width="sidebarWidth" class="sidebar" :class="{ 'sidebar-collapsed': isCollapsed }">
        <div class="sidebar-toggle" @click="toggleSidebar">
          <el-icon>
            <Expand v-if="isCollapsed" />
            <Fold v-else />
          </el-icon>
        </div>
        <el-menu
          :default-active="activeMenu"
          class="sidebar-menu"
          @select="handleMenuSelect"
          :collapse="isCollapsed"
        >
          <el-menu-item index="dashboard">
            <el-icon><DataAnalysis /></el-icon>
            <span>仪表板</span>
          </el-menu-item>
          <el-menu-item index="devices">
            <el-icon><Monitor /></el-icon>
            <span>{{ isStudent ? '设备借用' : '设备管理' }}</span>
          </el-menu-item>
          <el-menu-item index="students">
            <el-icon><UserIcon /></el-icon>
            <span>{{ isStudent ? '学生信息' : '学生管理' }}</span>
          </el-menu-item>
          <el-menu-item index="teachers" v-if="isAdmin">
            <el-icon><Avatar /></el-icon>
            <span>教师管理</span>
          </el-menu-item>
          <el-menu-item index="colleges" v-if="isAdmin">
            <el-icon><OfficeBuilding /></el-icon>
            <span>学院管理</span>
          </el-menu-item>
          <el-menu-item index="labs">
            <el-icon><OfficeBuilding /></el-icon>
            <span>实验室管理</span>
          </el-menu-item>
          <el-menu-item index="borrow">
            <el-icon><Document /></el-icon>
            <span>借用记录</span>
          </el-menu-item>
        </el-menu>
      </el-aside>

      <!-- 移动端遮罩层 -->
      <div v-if="!isCollapsed && isMobile" class="sidebar-mask" @click="handleMaskClick"></div>

      <!-- 主内容区 -->
      <el-container direction="vertical" class="main-container">
        <!-- 顶部导航栏 -->
        <el-header class="header">
          <div class="header-left">
            <el-button v-if="isMobile" type="primary" text class="mobile-menu-btn" @click="toggleSidebar">
              <el-icon><Menu /></el-icon>
            </el-button>
            <h2>实验室设备管理系统</h2>
          </div>
          <div class="header-right">
            <el-dropdown trigger="click" @command="handleUserCommand">
              <span class="user-info">
                <el-icon><UserIcon /></el-icon>
                <span class="user-name">{{ currentUser?.name || '用户' }}</span>
                <el-tag
                  v-if="currentUser"
                  :type="getStatusTagType(currentUser.status)"
                  size="small"
                  class="status-tag"
                >
                  {{ getStatusDisplay(currentUser.status) }}
                </el-tag>
                <el-icon><ArrowDown /></el-icon>
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item
                    v-if="isAdmin && debugImpersonateEnabled"
                    command="switch_user"
                  >
                    切换用户(调试)
                  </el-dropdown-item>
                  <el-dropdown-item command="profile">个人信息</el-dropdown-item>
                  <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </el-header>

        <!-- 内容区域 -->
        <el-main class="content-main">
          <div class="content">
            <!-- mode=out-in：先淡出再淡入，避免两页叠影；与 auth-tokens 中 .mgmt-view-* 配套 -->
            <Transition name="mgmt-view" mode="out-in">
              <div :key="activeMenu" class="content__pane">
                <Dashboard v-if="activeMenu === 'dashboard'" @navigate="handleNavigate" />
                <DeviceList v-if="activeMenu === 'devices'" />
                <StudentList v-if="activeMenu === 'students'" />
                <TeacherList v-if="activeMenu === 'teachers'" />
                <CollegeList v-if="activeMenu === 'colleges'" />
                <LabList v-if="activeMenu === 'labs'" />
                <BorrowRecordList v-if="activeMenu === 'borrow'" />
              </div>
            </Transition>
          </div>
        </el-main>
      </el-container>
    </el-container>

    <!-- 个人信息对话框 -->
    <UserProfileDialog
      :visible="profileDialogVisible"
      @success="handleProfileSuccess"
      @update:visible="profileDialogVisible = $event"
    />

    <el-dialog v-model="switchUserDialogVisible" title="切换用户(调试)" :width="isMobile ? '92%' : '420px'">
      <el-form label-width="90px">
        <el-form-item label="用户ID">
          <el-input
            v-model="switchUserId"
            placeholder="例如：admin001 / student001 / teacher001"
            clearable
            @keyup.enter="handleConfirmSwitchUser"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="switchUserDialogVisible = false">取消</el-button>
          <el-button type="primary" :loading="switchUserLoading" @click="handleConfirmSwitchUser">
            切换
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>

  <ChatBox />
</template>

<script setup lang="ts">
import { ref, onMounted, computed, onUnmounted, defineAsyncComponent, watch, Transition } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  DataAnalysis,
  Monitor,
  User as UserIcon,
  Avatar,
  OfficeBuilding,
  Document,
  ArrowDown,
  Expand,
  Fold,
  Menu,
} from '@element-plus/icons-vue'
// 动态导入组件以避免TypeScript错误
const Dashboard = defineAsyncComponent(() => import('../components/Dashboard.vue'))
const DeviceList = defineAsyncComponent(() => import('../components/DeviceList.vue'))
const StudentList = defineAsyncComponent(() => import('../components/StudentList.vue'))
const TeacherList = defineAsyncComponent(() => import('../components/TeacherList.vue'))
const CollegeList = defineAsyncComponent(() => import('../components/CollegeList.vue'))
const LabList = defineAsyncComponent(() => import('../components/LabList.vue'))
const BorrowRecordList = defineAsyncComponent(() => import('../components/BorrowRecordList.vue'))
const UserProfileDialog = defineAsyncComponent(() => import('../components/UserProfileDialog.vue'))
const ChatBox = defineAsyncComponent(() => import('../components/ChatBox.vue'))
import { getCurrentUser, logout, impersonateUser } from '../api/auth'
import { TokenManager } from '../utils/auth'
import type { User } from '../api/auth'

const route = useRoute()
const router = useRouter()

/** 与路由、侧边栏一致的 tab 白名单（避免非法 param 导致空白页） */
const VALID_TABS = [
  'dashboard',
  'devices',
  'students',
  'teachers',
  'colleges',
  'labs',
  'borrow',
] as const

type MenuTab = (typeof VALID_TABS)[number]

/** 将 URL 中的 tab 规范为合法值；非法时回退仪表板 */
const normalizeTab = (tab: unknown): MenuTab => {
  const t = typeof tab === 'string' ? tab : ''
  return (VALID_TABS as readonly string[]).includes(t) ? (t as MenuTab) : 'dashboard'
}

/**
 * 初始值必须与当前 URL 同步：若仍用默认 dashboard，在「两条 /management 路由」场景下
 * 会闪一帧仪表板（组件重建时）。现路由已合并为单记录 + redirect，此处仍同步以防万一。
 */
const activeMenu = ref<MenuTab>(normalizeTab(route.params.tab))
const currentUser = ref<User | null>(null)
const isCollapsed = ref(false)
const isMobile = ref(false)
const profileDialogVisible = ref(false)
const switchUserDialogVisible = ref(false)
const switchUserId = ref('')
const switchUserLoading = ref(false)

// 响应式侧边栏宽度
const sidebarWidth = computed(() => (isCollapsed.value ? '64px' : '250px'))

// 权限计算
const isAdmin = computed(() => {
  return currentUser.value?.roles?.some(role => 
    role.name === '管理员' || role.name === '超级管理员' || currentUser.value?.is_superuser
  ) || false
})

/** 学生端侧栏文案与教师/管理员区分（设备借用、学生信息） */
const isStudent = computed(() => {
  const u = currentUser.value
  if (!u) return false
  if (u.user_type === 'student') return true
  return u.roles?.some(r => ['学生', 'student'].includes(r.name)) ?? false
})

const debugImpersonateEnabled = computed(() => {
  return (import.meta.env.VITE_ENABLE_DEBUG_IMPERSONATE ?? 'false').toString() === 'true'
})

// 检测屏幕尺寸
const checkScreenSize = () => {
  const width = window.innerWidth
  isMobile.value = width < 768
  if (width < 768) {
    isCollapsed.value = true
  } else {
    isCollapsed.value = false
  }
}

// 点击遮罩层关闭侧边栏
const handleMaskClick = () => {
  if (isMobile.value) {
    isCollapsed.value = true
  }
}

// 切换侧边栏
const toggleSidebar = () => {
  isCollapsed.value = !isCollapsed.value
}

// 菜单选择处理
const handleMenuSelect = (index: string) => {
  activeMenu.value = normalizeTab(index)
  // 更新URL参数
  router.push({ path: `/management/${activeMenu.value}` })
  // 在移动端选择菜单后自动收起侧边栏
  if (isMobile.value) {
    isCollapsed.value = true
  }
}

// 处理Dashboard导航事件
const handleNavigate = (menu: string) => {
  activeMenu.value = normalizeTab(menu)
  router.push({ path: `/management/${activeMenu.value}` })
  // 在移动端导航后自动收起侧边栏
  if (isMobile.value) {
    isCollapsed.value = true
  }
}

// 获取状态标签类型
const getStatusTagType = (status: string) => {
  switch (status) {
    case 'normal':
      return 'success'
    case 'frozen':
      return 'warning'
    case 'banned':
      return 'danger'
    default:
      return 'info'
  }
}

// 获取状态显示文本
const getStatusDisplay = (status: string) => {
  switch (status) {
    case 'normal':
      return '正常'
    case 'frozen':
      return '冻结'
    case 'banned':
      return '禁止'
    default:
      return '未知'
  }
}

// 用户命令处理
const handleUserCommand = async (command: string) => {
  if (command === 'logout') {
    try {
      await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      })

      await logout()
      TokenManager.clearAuthAndReleaseSuspension()
      ElMessage.success('已退出登录')
      // 使用Vue Router进行跳转，避免页面刷新
      router.push('/login')
    } catch {
      // 用户取消
    }
  } else if (command === 'profile') {
    profileDialogVisible.value = true
  } else if (command === 'switch_user') {
    if (!debugImpersonateEnabled.value) {
      ElMessage.warning('该功能未启用')
      return
    }
    switchUserId.value = ''
    switchUserDialogVisible.value = true
  }
}

const handleConfirmSwitchUser = async () => {
  const targetUserId = switchUserId.value.trim()
  if (!targetUserId) {
    ElMessage.warning('请输入要切换的用户ID')
    return
  }
  switchUserLoading.value = true
  try {
    const res = await impersonateUser({ user_id: targetUserId })
    TokenManager.setToken(res.token)
    TokenManager.setUser(res.user)
    currentUser.value = res.user
    ElMessage.success(`已切换为：${res.user.name || res.user.user_id}`)
    switchUserDialogVisible.value = false
  } catch (error: any) {
    const msg = error?.response?.data?.error || '切换用户失败'
    ElMessage.error(msg)
  } finally {
    switchUserLoading.value = false
  }
}

// 获取当前用户信息
const fetchCurrentUser = async () => {
  try {
    // 先从本地存储获取用户信息
    const localUser = TokenManager.getUser()
    if (localUser) {
      currentUser.value = localUser
    }

    // 然后从服务器获取最新信息
    const user = await getCurrentUser()
    currentUser.value = user
    // 更新本地存储
    TokenManager.setUser(user)
  } catch (error: unknown) {
    const status = (error as { response?: { status?: number } })?.response?.status
    // 401 已由 api 全局拦截器挂起会话、清 Token 并跳转，避免重复提示与重复跳转
    if (status === 401) {
      return
    }
    console.error('获取用户信息失败:', error)
    TokenManager.clearAuth()
    router.push('/login')
  }
}

// 个人信息对话框成功回调
const handleProfileSuccess = async () => {
  // 重新获取用户信息
  await fetchCurrentUser()
  ElMessage.success('个人信息更新成功')
}

/**
 * 浏览器前进/后退或直接改 URL 时同步侧边栏高亮与内容区。
 * immediate：首屏即与 route 一致，避免依赖 onMounted 晚一拍。
 */
watch(
  () => route.params.tab,
  newTab => {
    activeMenu.value = normalizeTab(newTab)
  },
  { immediate: true },
)

onMounted(() => {
  fetchCurrentUser()
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})
</script>

<style scoped>
.device-management {
  min-height: 100vh;
  width: 100%;
  background-color: #f5f5f5;
  overflow-x: hidden;
  overflow-y: auto;
  margin: 0;
  padding: 0;
  position: relative;
  z-index: 1;
}

.full-container {
  min-height: 100vh !important;
  width: 100% !important;
  margin: 0;
  padding: 0;
}

.main-container {
  min-height: 100vh !important;
  flex: 1;
  overflow: hidden;
}

.sidebar {
  background-color: #304156;
  box-shadow: 2px 0 6px rgba(0, 21, 41, 0.35);
  transition: width 0.3s ease;
  position: relative;
  height: 100vh !important;
  overflow-y: auto;
  flex-shrink: 0;
}

.sidebar-collapsed {
  width: 64px !important;
}

.sidebar-collapsed .sidebar-menu .el-menu-item span {
  display: none;
}

.sidebar-collapsed .sidebar-toggle {
  right: 18px;
}

.sidebar-toggle {
  position: absolute;
  top: 15px;
  right: 15px;
  z-index: 1000;
  background-color: #409eff;
  color: white;
  border-radius: 6px;
  padding: 6px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  transition: all 0.3s ease;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.sidebar-toggle:hover {
  background-color: #66b1ff;
  transform: scale(1.1);
}

.sidebar-menu {
  border: none;
  background-color: #304156;
  padding-top: 60px;
  height: 100%;
}

.sidebar-menu .el-menu-item {
  color: #bfcbd9;
  background-color: #304156;
  /* 与全局 auth-tokens 中的 --auth-transition 对齐，hover/active 更顺滑 */
  transition:
    background-color var(--auth-transition),
    color var(--auth-transition),
    transform var(--auth-transition),
    box-shadow var(--auth-transition);
  margin: 2px 8px;
  border-radius: 6px;
  height: 50px;
  line-height: 50px;
  display: flex;
  align-items: center;
  justify-content: flex-start;
}

.sidebar-collapsed .sidebar-menu .el-menu-item {
  justify-content: center;
  margin: 2px 4px;
}

.sidebar-menu .el-menu-item:hover {
  background-color: #263445;
  color: #fff;
  transform: translateX(4px);
}

.sidebar-menu .el-menu-item.is-active {
  background-color: #409eff;
  color: #fff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.3);
}

.content-main {
  padding: 0 !important;
  background-color: #f5f5f5;
  height: 100% !important;
  overflow: hidden;
  flex: 1;
}

.header {
  background-color: #fff;
  border-bottom: 1px solid #e8eaed;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 25px;
  box-shadow: var(--auth-shadow-soft);
  min-height: 65px;
  flex-shrink: 0;
  width: 100%;
}

.header-left h2 {
  margin: 0;
  color: #303133;
  font-size: 22px;
  font-weight: 600;
  letter-spacing: 0.5px;
}

.mobile-menu-btn {
  margin-right: 8px;
}

.header-right {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  cursor: pointer;
  gap: 6px;
  padding: 8px 12px;
  border-radius: 999px;
  transition: all 0.3s ease;
  background-color: #ffffff;
  border: 1px solid #e5e7eb;
}

.user-info:hover {
  background-color: #f8fafc;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
}

.user-info .el-icon {
  margin: 0;
  font-size: 16px;
}

.user-name {
  margin: 0;
  font-weight: 500;
  color: #495057;
}

.status-tag {
  margin: 0;
  font-size: 12px;
}

@media (hover: none) {
  .user-info:hover {
    box-shadow: none;
  }
}

.content {
  padding: 0;
  height: 100%;
  overflow-y: auto;
  background-color: #f5f5f5;
  width: 100%;
}

/* 子页面容器：过渡由全局 .mgmt-view-* 控制，不再用 key + keyframes 整页闪动 */
.content__pane {
  min-height: 100%;
  width: 100%;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .device-management {
    min-height: 100vh;
    width: 100%;
    position: relative;
  }

  .full-container {
    min-height: 100vh !important;
    width: 100% !important;
  }

  .main-container {
    min-height: 100vh !important;
    width: 100% !important;
  }

  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    height: 100vh !important;
    width: 280px !important;
    z-index: 1000;
    transform: translateX(-100%);
    transition: transform 0.3s ease;
    box-shadow: 2px 0 8px rgba(0, 0, 0, 0.3);
  }

  .sidebar:not(.sidebar-collapsed) {
    transform: translateX(0);
  }

  .sidebar-collapsed {
    width: 0 !important;
    transform: translateX(-100%);
    overflow: hidden;
  }

  .content-main {
    width: 100% !important;
    margin-left: 0 !important;
  }

  .header {
    padding: 0 12px;
    min-height: 60px;
    width: 100%;
    position: relative;
    z-index: 999;
    flex-wrap: nowrap;
  }

  .header-left {
    display: flex;
    align-items: center;
    min-width: 0;
    flex: 1;
  }

  .header-right {
    flex-shrink: 0;
    margin-left: auto;
  }

  .header-left h2 {
    font-size: 18px;
    max-width: calc(100vw - 210px);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .user-name {
    display: inline-block;
    max-width: 96px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .user-info {
    padding: 6px 10px;
    gap: 6px;
  }

  .status-tag {
    font-size: 11px;
  }

  .content {
    padding: 0;
    width: 100%;
  }

  .sidebar-toggle {
    top: 12px;
    right: 12px;
    width: 24px;
    height: 24px;
    z-index: 1001;
  }

  /* 遮罩层样式 */
  .sidebar-mask {
    position: fixed;
    top: 0;
    left: 0;
    width: 100vw;
    height: 100vh;
    background-color: rgba(0, 0, 0, 0.5);
    z-index: 999;
  }
}

@media (max-width: 480px) {
  .header {
    padding: 0 10px;
    min-height: 55px;
  }

  .header-left h2 {
    font-size: 16px;
    max-width: calc(100vw - 190px);
  }

  .user-info {
    max-width: 100%;
  }

  .content {
    padding: 0;
  }

  .sidebar {
    width: 260px !important;
  }

  .sidebar-menu .el-menu-item {
    height: 45px;
    line-height: 45px;
    margin: 1px 6px;
  }
}

/* 平板设备 */
@media (min-width: 769px) and (max-width: 1024px) {
  .sidebar {
    width: 220px !important;
  }

  .content {
    padding: 0;
  }

  .header-left h2 {
    font-size: 20px;
  }
}

/* 大屏幕优化 */
@media (min-width: 1440px) {
  .content {
    padding: 0;
  }

  .header {
    padding: 0 30px;
    min-height: 70px;
  }

  .header-left h2 {
    font-size: 24px;
  }

  .sidebar-menu .el-menu-item {
    height: 55px;
    line-height: 55px;
    margin: 3px 10px;
  }
}

/* 超宽屏幕 */
@media (min-width: 1920px) {
  .content {
    padding: 0;
  }

  .header {
    padding: 0 40px;
    min-height: 75px;
  }

  .header-left h2 {
    font-size: 26px;
  }
}
</style>
