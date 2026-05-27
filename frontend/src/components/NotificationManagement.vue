<template>
  <div class="notification-management">
    <!-- 搜索和操作区域 -->
    <el-card class="search-card">
      <el-form :model="searchForm" inline>
        <el-form-item label="通知类型">
          <el-select v-model="searchForm.notification_type" placeholder="选择通知类型" clearable>
            <el-option label="全部" value="" />
            <el-option label="系统通知" value="system" />
            <el-option label="提醒通知" value="reminder" />
            <el-option label="公告通知" value="announcement" />
            <el-option label="维护通知" value="maintenance" />
          </el-select>
        </el-form-item>
        <el-form-item label="通知范围">
          <el-select v-model="searchForm.scope" placeholder="选择通知范围" clearable>
            <el-option label="全部" value="" />
            <el-option label="全站通知" value="all" />
            <el-option label="学生通知" value="students" />
            <el-option label="教师通知" value="teachers" />
            <el-option label="管理员通知" value="admins" />
          </el-select>
        </el-form-item>
        <el-form-item label="通知状态">
          <el-select v-model="searchForm.status" placeholder="选择通知状态" clearable>
            <el-option label="全部" value="" />
            <el-option label="草稿" value="draft" />
            <el-option label="已发布" value="published" />
            <el-option label="已归档" value="archived" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input
            v-model="searchForm.keyword"
            placeholder="搜索标题或内容"
            clearable
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
          <el-button type="success" @click="handleCreate">
            <el-icon><Plus /></el-icon>
            发布通知
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 通知列表 -->
    <el-card class="list-card">
      <template #header>
        <div class="card-header">
          <span>通知列表</span>
          <div class="header-actions">
            <el-button type="text" @click="markAllAsRead" :disabled="!hasUnreadNotifications">
              <el-icon><Check /></el-icon>
              全部标记为已读
            </el-button>
            <el-button type="text" @click="refreshNotifications">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="notificationList"
        stripe
        @row-click="handleRowClick"
        class="notification-table"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)" size="small">
              {{ row.status_display }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="getNotificationTypeTagType(row.notification_type)" size="small">
              {{ row.notification_type_display }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="范围" width="100">
          <template #default="{ row }">
            <el-tag :type="getScopeTagType(row.scope)" size="small">
              {{ row.scope_display }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="标题" prop="title" min-width="200" show-overflow-tooltip />
        <el-table-column label="发送者" prop="sender_name" width="120" />
        <el-table-column label="发布时间" width="160">
          <template #default="{ row }">
            {{ row.published_at ? formatDateTime(row.published_at) : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="过期时间" width="160">
          <template #default="{ row }">
            {{ row.expires_at ? formatDateTime(row.expires_at) : '永不过期' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button-group>
              <el-button size="small" @click.stop="handleView(row)">
                <el-icon><View /></el-icon>
                查看
              </el-button>
              <el-button
                v-if="row.status === 'draft'"
                size="small"
                type="primary"
                @click.stop="handlePublish(row)"
              >
                <el-icon><Upload /></el-icon>
                发布
              </el-button>
              <el-button
                v-if="row.status === 'published'"
                size="small"
                type="warning"
                @click.stop="handleArchive(row)"
              >
                <el-icon><Folder /></el-icon>
                归档
              </el-button>
              <el-button size="small" type="danger" @click.stop="handleDelete(row)">
                <el-icon><Delete /></el-icon>
                删除
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 通知详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      :title="`通知详情 - ${currentNotification?.title}`"
      width="600px"
      @close="handleCloseDetail"
    >
      <div v-if="currentNotification" class="notification-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="发送者">
            {{ currentNotification.sender_name }}
          </el-descriptions-item>
          <el-descriptions-item label="通知类型">
            <el-tag :type="getNotificationTypeTagType(currentNotification.notification_type)">
              {{ currentNotification.notification_type_display }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="通知范围">
            <el-tag :type="getScopeTagType(currentNotification.scope)">
              {{ currentNotification.scope_display }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="通知状态">
            <el-tag :type="getStatusTagType(currentNotification.status)">
              {{ currentNotification.status_display }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="发布时间">
            {{
              currentNotification.published_at
                ? formatDateTime(currentNotification.published_at)
                : '-'
            }}
          </el-descriptions-item>
          <el-descriptions-item label="过期时间">
            {{
              currentNotification.expires_at
                ? formatDateTime(currentNotification.expires_at)
                : '永不过期'
            }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatDateTime(currentNotification.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="更新时间">
            {{ formatDateTime(currentNotification.updated_at) }}
          </el-descriptions-item>
        </el-descriptions>

        <div class="notification-content">
          <h4>通知内容</h4>
          <div class="content-text">{{ currentNotification.content }}</div>
        </div>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="handleCloseDetail">关闭</el-button>
          <el-button
            v-if="currentNotification?.status === 'draft'"
            type="primary"
            @click="handlePublish(currentNotification)"
          >
            发布通知
          </el-button>
          <el-button
            v-if="currentNotification?.status === 'published'"
            type="warning"
            @click="handleArchive(currentNotification)"
          >
            归档
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 创建/编辑通知对话框 -->
    <el-dialog
      v-model="editDialogVisible"
      :title="editMode === 'create' ? '发布通知' : '编辑通知'"
      width="600px"
      @close="handleCloseEdit"
    >
      <el-form ref="editFormRef" :model="editForm" :rules="editRules" label-width="100px" size="large">
        <el-form-item label="通知类型" prop="notification_type">
          <el-select v-model="editForm.notification_type" placeholder="选择通知类型">
            <el-option label="系统通知" value="system" />
            <el-option label="提醒通知" value="reminder" />
            <el-option label="公告通知" value="announcement" />
            <el-option label="维护通知" value="maintenance" />
          </el-select>
        </el-form-item>
        <el-form-item label="通知范围" prop="scope">
          <el-select v-model="editForm.scope" placeholder="选择通知范围">
            <el-option label="全站通知" value="all" />
            <el-option label="学生通知" value="students" />
            <el-option label="教师通知" value="teachers" />
            <el-option label="管理员通知" value="admins" />
          </el-select>
        </el-form-item>
        <el-form-item label="通知标题" prop="title">
          <el-input v-model="editForm.title" placeholder="输入通知标题" />
        </el-form-item>
        <el-form-item label="通知内容" prop="content">
          <el-input
            v-model="editForm.content"
            type="textarea"
            :rows="8"
            placeholder="输入通知内容"
            size="default"
          />
        </el-form-item>
        <el-form-item label="过期时间">
          <el-date-picker
            v-model="editForm.expires_at"
            type="datetime"
            placeholder="选择过期时间（可选）"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DD HH:mm:ss"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="handleCloseEdit">取消</el-button>
          <el-button type="primary" @click="handleSaveNotification" :loading="saving">
            {{ editMode === 'create' ? '发布' : '保存' }}
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus, Check, View, Upload, Folder, Delete } from '@element-plus/icons-vue'
import {
  getNotifications,
  deleteNotification,
  markNotificationAsRead,
  archiveNotification,
  createNotification,
  updateNotification,
  publishNotification,
  markAllNotificationsAsRead,
} from '../api/notifications'
import type { Notification } from '../api/notifications'

// 响应式数据
const loading = ref(false)
const notificationList = ref<Notification[]>([])
const currentNotification = ref<Notification | null>(null)
const detailDialogVisible = ref(false)
const editDialogVisible = ref(false)
const editMode = ref<'create' | 'edit'>('create')
const saving = ref(false)

// 搜索表单
const searchForm = reactive({
  notification_type: '',
  scope: '',
  status: '',
  keyword: '',
})

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
})

// 编辑表单
const editForm = reactive({
  notification_type: 'system',
  scope: 'all',
  title: '',
  content: '',
  expires_at: '',
})

const editFormRef = ref()

// 表单验证规则
const editRules = {
  notification_type: [{ required: true, message: '请选择通知类型', trigger: 'change' }],
  scope: [{ required: true, message: '请选择通知范围', trigger: 'change' }],
  title: [{ required: true, message: '请输入通知标题', trigger: 'blur' }],
  content: [{ required: true, message: '请输入通知内容', trigger: 'blur' }],
}

// 计算属性
const hasUnreadNotifications = computed(() => {
  return notificationList.value.some(notification => !notification.is_read)
})

// 获取通知列表
const fetchNotifications = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      notification_type: searchForm.notification_type || undefined,
      scope: searchForm.scope || undefined,
      status: searchForm.status || undefined,
      search: searchForm.keyword || undefined,
    }

    const response = await getNotifications(params)
    notificationList.value = response.results
    pagination.total = response.count
  } catch (error) {
    console.error('获取通知列表失败:', error)
    ElMessage.error('获取通知列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchNotifications()
}

// 重置
const handleReset = () => {
  searchForm.notification_type = ''
  searchForm.scope = ''
  searchForm.status = ''
  searchForm.keyword = ''
  pagination.page = 1
  fetchNotifications()
}

// 刷新
const refreshNotifications = () => {
  fetchNotifications()
}

// 分页处理
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchNotifications()
}

const handleCurrentChange = (page: number) => {
  pagination.page = page
  fetchNotifications()
}

// 行点击
const handleRowClick = (row: Notification) => {
  handleView(row)
}

// 查看通知
const handleView = (notification: Notification) => {
  currentNotification.value = notification
  detailDialogVisible.value = true

  // 如果是未读通知，自动标记为已读
  if (!notification.is_read) {
    handleMarkAsRead(notification)
  }
}

// 标记为已读
const handleMarkAsRead = async (notification: Notification) => {
  try {
    await markNotificationAsRead(notification.notification_id)
    notification.is_read = true
    ElMessage.success('通知已标记为已读')
  } catch (error) {
    console.error('标记通知为已读失败:', error)
    ElMessage.error('操作失败')
  }
}

// 发布通知
const handlePublish = async (notification: Notification) => {
  try {
    await ElMessageBox.confirm('确定要发布这条通知吗？', '确认发布', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await publishNotification(notification.notification_id)
    notification.status = 'published'
    notification.status_display = '已发布'
    notification.published_at = new Date().toISOString()
    ElMessage.success('通知已发布')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('发布通知失败:', error)
      ElMessage.error('操作失败')
    }
  }
}

// 归档通知
const handleArchive = async (notification: Notification) => {
  try {
    await ElMessageBox.confirm('确定要归档这条通知吗？', '确认归档', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await archiveNotification(notification.notification_id)
    notification.status = 'archived'
    notification.status_display = '已归档'
    ElMessage.success('通知已归档')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('归档通知失败:', error)
      ElMessage.error('操作失败')
    }
  }
}

// 删除通知
const handleDelete = async (notification: Notification) => {
  try {
    await ElMessageBox.confirm('确定要删除这条通知吗？删除后无法恢复。', '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await deleteNotification(notification.notification_id)
    ElMessage.success('通知已删除')
    fetchNotifications()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除通知失败:', error)
      ElMessage.error('操作失败')
    }
  }
}

// 全部标记为已读
const markAllAsRead = async () => {
  try {
    await markAllNotificationsAsRead()
    notificationList.value.forEach(notification => {
      notification.is_read = true
    })
    ElMessage.success('所有通知已标记为已读')
  } catch (error) {
    console.error('批量标记为已读失败:', error)
    ElMessage.error('操作失败')
  }
}

// 创建通知
const handleCreate = () => {
  editMode.value = 'create'
  editForm.notification_type = 'system'
  editForm.scope = 'all'
  editForm.title = ''
  editForm.content = ''
  editForm.expires_at = ''
  editDialogVisible.value = true
}

// 保存通知
const handleSaveNotification = async () => {
  if (!editFormRef.value) return

  try {
    await editFormRef.value.validate()
    saving.value = true

    if (editMode.value === 'create') {
      await createNotification({
        notification_type: editForm.notification_type as any,
        scope: editForm.scope as any,
        title: editForm.title,
        content: editForm.content,
        expires_at: editForm.expires_at || undefined,
      })
      ElMessage.success('通知创建成功')
    } else {
      await updateNotification(currentNotification.value!.notification_id, {
        notification_type: editForm.notification_type as any,
        scope: editForm.scope as any,
        title: editForm.title,
        content: editForm.content,
        expires_at: editForm.expires_at || undefined,
      })
      ElMessage.success('通知更新成功')
    }

    handleCloseEdit()
    fetchNotifications()
  } catch (error) {
    console.error('保存通知失败:', error)
    ElMessage.error('保存通知失败')
  } finally {
    saving.value = false
  }
}

// 关闭详情对话框
const handleCloseDetail = () => {
  detailDialogVisible.value = false
  currentNotification.value = null
}

// 关闭编辑对话框
const handleCloseEdit = () => {
  editDialogVisible.value = false
  editForm.notification_type = 'system'
  editForm.scope = 'all'
  editForm.title = ''
  editForm.content = ''
  editForm.expires_at = ''
}

// 获取状态标签类型
const getStatusTagType = (status: string) => {
  const typeMap: Record<string, string> = {
    draft: 'info',
    published: 'success',
    archived: 'warning',
  }
  return typeMap[status] || 'info'
}

// 获取通知类型标签类型
const getNotificationTypeTagType = (type: string) => {
  const typeMap: Record<string, string> = {
    system: 'primary',
    reminder: 'warning',
    announcement: 'success',
    maintenance: 'danger',
  }
  return typeMap[type] || 'info'
}

// 获取范围标签类型
const getScopeTagType = (scope: string) => {
  const typeMap: Record<string, string> = {
    all: 'primary',
    students: 'success',
    teachers: 'warning',
    admins: 'danger',
  }
  return typeMap[scope] || 'info'
}

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

// 初始化
onMounted(() => {
  fetchNotifications()
})
</script>

<style scoped>
.notification-management {
  padding: 0;
  height: 100%;
  width: 100%;
  overflow-y: auto;
}

.search-card,
.list-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.notification-table {
  cursor: pointer;
}

.pagination-container {
  margin-top: 20px;
  text-align: right;
}

.notification-detail {
  max-height: 500px;
  overflow-y: auto;
}

.notification-content {
  margin-top: 20px;
}

.notification-content h4 {
  margin-bottom: 10px;
  color: #303133;
}

.content-text {
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 4px;
  line-height: 1.6;
  white-space: pre-wrap;
}

.dialog-footer {
  text-align: right;
}
</style>
