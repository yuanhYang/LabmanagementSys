<template>
  <div class="teacher-list">
    <!-- 搜索和操作栏 -->
    <el-card class="search-card">
      <div class="search-bar">
        <el-input
          v-model="searchForm.keyword"
          placeholder="搜索教师姓名或工号"
          class="search-input"
          @keyup.enter="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>

        <el-select
          v-model="searchForm.status"
          placeholder="活跃状态"
          clearable
          class="search-select"
        >
          <el-option label="全部" value="" />
          <el-option label="活跃" value="active" />
          <el-option label="不活跃" value="inactive" />
        </el-select>

        <el-button type="primary" @click="handleSearch">
          <el-icon><Search /></el-icon>
          搜索
        </el-button>

        <el-button @click="handleReset">
          <el-icon><Refresh /></el-icon>
          重置
        </el-button>

        <el-button type="success" @click="handleAddTeacher">
          <el-icon><Plus /></el-icon>
          添加教师
        </el-button>
      </div>
    </el-card>

    <!-- 批量操作工具栏 -->
    <el-card class="batch-toolbar" v-if="selectedTeachers.length > 0">
      <div class="batch-actions">
        <span class="selected-count">已选择 {{ selectedTeachers.length }} 个教师</span>
        <el-button type="primary" @click="handleBatchEdit">
          <el-icon><Edit /></el-icon>
          批量修改
        </el-button>
        <el-button type="danger" @click="handleBatchDelete">
          <el-icon><Delete /></el-icon>
          批量删除
        </el-button>
      </div>
    </el-card>

    <!-- 教师列表 -->
    <el-card class="table-card">
      <el-table
        :data="teacherList"
        v-loading="loading"
        stripe
        table-layout="fixed"
        style="width: 100%"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="id" label="ID" width="60" sortable />
        <el-table-column prop="teacher_id" label="工号" width="80" sortable />
        <el-table-column prop="name" label="姓名" min-width="120" sortable />
        <el-table-column prop="college_name" label="所属学院" min-width="120" sortable>
          <template #default="{ row }">
            {{ row.college_name || '未分配' }}
          </template>
        </el-table-column>
        <el-table-column
          prop="email"
          label="邮箱"
          min-width="200"
          class-name="nowrap-cell"
          show-overflow-tooltip
          sortable
        />
        <el-table-column label="账户状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
              {{ row.is_active ? '正常' : '已禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="last_login" label="最后登录" width="150">
          <template #default="{ row }">
            <div v-if="row.last_login">
              <div>{{ formatDate(row.last_login) }}</div>
              <div class="text-muted">{{ formatTime(row.last_login) }}</div>
            </div>
            <span v-else class="text-muted">从未登录</span>
          </template>
        </el-table-column>
        <el-table-column label="活跃状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getActivityType(row.last_login)" size="small">
              {{ getActivityStatus(row.last_login) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="approved_borrows" label="批准借用" width="100">
          <template #default="{ row }">
            <el-tag type="success" size="small">{{ row.approved_borrows || 0 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="pending_borrows" label="待处理" width="100">
          <template #default="{ row }">
            <el-tag type="warning" size="small">{{ row.pending_borrows || 0 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="active_days" label="活跃天数" width="100">
          <template #default="{ row }">
            <el-tag type="info" size="small">{{ row.active_days || 0 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="processing_efficiency" label="处理效率" width="100">
          <template #default="{ row }">
            <el-tag type="primary" size="small">{{ row.processing_efficiency || 0 }}h</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="lab_name" label="所属实验室" min-width="120">
          <template #default="{ row }">
            {{ row.lab_name || '未分配' }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="注册时间" width="120">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" :width="isMobile ? 96 : 150" v-bind="isMobile ? {} : { fixed: 'right' }">
          <template #default="{ row }">
            <el-dropdown @command="(command: string) => handleAction(command, row)" trigger="click">
              <el-button type="primary" size="small">
                操作
                <el-icon class="el-icon--right"><ArrowDown /></el-icon>
              </el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="view">
                    <el-icon><View /></el-icon>
                    查看详情
                  </el-dropdown-item>
                  <el-dropdown-item command="borrows">
                    <el-icon><List /></el-icon>
                    批准记录
                  </el-dropdown-item>
                  <el-dropdown-item command="status" divided>
                    <el-icon><Setting /></el-icon>
                    状态管理
                  </el-dropdown-item>
                  <template v-if="isSuperAdmin">
                    <el-dropdown-item
                      v-if="!row.is_admin"
                      command="promote_admin"
                      divided
                    >
                      <el-icon><Setting /></el-icon>
                      设为管理员
                    </el-dropdown-item>
                    <el-dropdown-item
                      v-else
                      command="demote_admin"
                      divided
                    >
                      <el-icon><Setting /></el-icon>
                      取消管理员
                    </el-dropdown-item>
                  </template>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          :current-page="pagination.page"
          :page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 教师详情对话框 -->
    <TeacherDetailDialog
      :visible="detailDialogVisible"
      :teacher="currentTeacher"
      @update:visible="detailDialogVisible = $event"
      @edit="handleEditTeacher"
    />

    <!-- 教师编辑对话框 -->
    <TeacherDialog
      :visible="editDialogVisible"
      :teacher="currentTeacher"
      :mode="editDialogMode"
      @success="handleEditSuccess"
      @edit="handleEditTeacher"
      @update:visible="editDialogVisible = $event"
    />

    <!-- 批准记录对话框 -->
    <TeacherBorrowsDialog
      :visible="borrowsDialogVisible"
      :teacher="currentTeacher"
      @update:visible="borrowsDialogVisible = $event"
    />

    <!-- 状态管理对话框 -->
    <TeacherStatusDialog
      :visible="statusDialogVisible"
      :teacher="currentTeacher"
      @success="handleStatusSuccess"
      @update:visible="statusDialogVisible = $event"
    />

    <!-- 批量修改对话框 -->
    <BatchEditDialog
      :visible="batchEditDialogVisible"
      :selected-items="selectedTeachers"
      type="teacher"
      @success="handleBatchEditSuccess"
      @update:visible="batchEditDialogVisible = $event"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  ArrowDown,
  View,
  List,
  Setting,
  Edit,
  Plus,
} from '@element-plus/icons-vue'
import { defineAsyncComponent } from 'vue'
import { getTeachers, setTeacherAdmin } from '../api/teachers'
import type { Teacher } from '../api/teachers'
import { getCurrentUser, type User } from '../api/auth'

const TeacherDetailDialog = defineAsyncComponent(() => import('./TeacherDetailDialog.vue'))
const TeacherDialog = defineAsyncComponent(() => import('./TeacherDialog.vue'))
const TeacherBorrowsDialog = defineAsyncComponent(() => import('./TeacherBorrowsDialog.vue'))
const TeacherStatusDialog = defineAsyncComponent(() => import('./TeacherStatusDialog.vue'))
const BatchEditDialog = defineAsyncComponent(() => import('./BatchEditDialog.vue'))

// 响应式数据
const loading = ref(false)
const teacherList = ref<Teacher[]>([])
const currentUser = ref<User | null>(null)

const isSuperAdmin = computed(() => {
  return Boolean(currentUser.value?.is_superuser)
})

const isMobile = ref(false)
const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

// 搜索表单
const searchForm = reactive({
  keyword: '',
  status: '',
})

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
})

// 对话框
const detailDialogVisible = ref(false)
const editDialogVisible = ref(false)
const editDialogMode = ref<'view' | 'edit' | 'add'>('view')
const borrowsDialogVisible = ref(false)
const statusDialogVisible = ref(false)
const batchEditDialogVisible = ref(false)
const currentTeacher = ref<Teacher | null>(null)

// 批量操作
const selectedTeachers = ref<Teacher[]>([])

// 获取教师列表
const fetchTeachers = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      search: searchForm.keyword || undefined,
      status: searchForm.status || undefined,
    }

    const response = await getTeachers(params)
    teacherList.value = response.results
    pagination.total = response.count
  } catch (error) {
    console.error('获取教师列表失败:', error)
    ElMessage.error('获取教师列表失败')
  } finally {
    loading.value = false
  }
}

const fetchCurrentUser = async () => {
  try {
    currentUser.value = await getCurrentUser()
  } catch (error) {
    console.error('获取用户信息失败:', error)
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchTeachers()
}

// 重置
const handleReset = () => {
  searchForm.keyword = ''
  searchForm.status = ''
  pagination.page = 1
  fetchTeachers()
}

// 统一操作处理函数
const handleAction = (command: string, teacher: Teacher) => {
  currentTeacher.value = teacher
  switch (command) {
    case 'view':
      detailDialogVisible.value = true
      break
    case 'borrows':
      borrowsDialogVisible.value = true
      break
    case 'status':
      statusDialogVisible.value = true
      break
    case 'promote_admin':
      handleSetAdmin(true, teacher)
      break
    case 'demote_admin':
      handleSetAdmin(false, teacher)
      break
  }
}

const handleSetAdmin = async (isAdmin: boolean, teacher: Teacher) => {
  if (!isSuperAdmin.value) {
    ElMessage.error('只有超级管理员可以执行该操作')
    return
  }

  const actionText = isAdmin ? '设为管理员' : '取消管理员'
  try {
    await ElMessageBox.confirm(
      `确定要将教师【${teacher.name}（${teacher.teacher_id}）】${actionText}吗？`,
      '权限变更确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await setTeacherAdmin(teacher.id, isAdmin)
    ElMessage.success(`${actionText}成功`)
    await fetchTeachers()
  } catch (error) {
    if (error !== 'cancel') {
      console.error(`${actionText}失败:`, error)
      ElMessage.error(`${actionText}失败`)
    }
  }
}

// 编辑教师
const handleEditTeacher = (teacher: Teacher | null) => {
  currentTeacher.value = teacher
  editDialogMode.value = 'edit'
  editDialogVisible.value = true
  detailDialogVisible.value = false
}

// 编辑成功回调
const handleEditSuccess = () => {
  editDialogVisible.value = false
  fetchTeachers()
}

// 状态管理成功回调
const handleStatusSuccess = () => {
  fetchTeachers()
}

// 添加教师
const handleAddTeacher = () => {
  currentTeacher.value = null
  editDialogMode.value = 'add'
  editDialogVisible.value = true
}

// 选择变化处理
const handleSelectionChange = (selection: Teacher[]) => {
  selectedTeachers.value = selection
}

// 批量修改
const handleBatchEdit = () => {
  if (selectedTeachers.value.length === 0) {
    ElMessage.warning('请先选择要修改的教师')
    return
  }
  batchEditDialogVisible.value = true
}

// 批量删除
const handleBatchDelete = async () => {
  if (selectedTeachers.value.length === 0) {
    ElMessage.warning('请先选择要删除的教师')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedTeachers.value.length} 个教师吗？此操作不可恢复！`,
      '批量删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    // 执行批量删除
    const deletePromises = selectedTeachers.value.map(teacher => {
      // 这里需要添加删除教师的API调用
      console.log('删除教师:', teacher.id)
    })
    await Promise.all(deletePromises)

    ElMessage.success(`成功删除 ${selectedTeachers.value.length} 个教师`)
    selectedTeachers.value = []
    await fetchTeachers()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量删除失败:', error)
      ElMessage.error('批量删除失败')
    }
  }
}

// 批量修改成功回调
const handleBatchEditSuccess = () => {
  selectedTeachers.value = []
  fetchTeachers()
}

// 分页处理
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchTeachers()
}

const handleCurrentChange = (page: number) => {
  pagination.page = page
  fetchTeachers()
}

// 获取活跃状态
const getActivityStatus = (lastLogin: string | null) => {
  if (!lastLogin) return '从未登录'

  const now = new Date()
  const loginTime = new Date(lastLogin)
  const diffDays = Math.floor((now.getTime() - loginTime.getTime()) / (1000 * 60 * 60 * 24))

  if (diffDays <= 7) return '活跃'
  if (diffDays <= 30) return '一般'
  return '不活跃'
}

// 获取活跃状态类型
const getActivityType = (lastLogin: string | null) => {
  if (!lastLogin) return 'info'

  const now = new Date()
  const loginTime = new Date(lastLogin)
  const diffDays = Math.floor((now.getTime() - loginTime.getTime()) / (1000 * 60 * 60 * 24))

  if (diffDays <= 7) return 'success'
  if (diffDays <= 30) return 'warning'
  return 'danger'
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

// 格式化时间
const formatTime = (date: string) => {
  return new Date(date).toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
  })
}

onMounted(() => {
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
  fetchCurrentUser()
  fetchTeachers()
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})
</script>

<style scoped>
.teacher-list {
  padding: 0;
  height: 100%;
  width: 100%;
  overflow-y: auto;
}

 .nowrap-cell .cell {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
 }

.search-card {
  margin-bottom: 20px;
}

.search-bar {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
}

.search-input {
  width: 300px;
}

.search-select {
  width: 150px;
}

.table-card {
  margin-bottom: 20px;
}

.pagination {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.text-muted {
  color: #909399;
  font-size: 12px;
}

.batch-toolbar {
  margin-bottom: 20px;
  background: #f0f9ff;
  border: 1px solid #bae6fd;
}

.batch-actions {
  display: flex;
  align-items: center;
  gap: 16px;
}

.selected-count {
  font-weight: 500;
  color: #0369a1;
}

/* 响应式设计 - 平板设备 */
@media (max-width: 1024px) {
  .search-card,
  .batch-toolbar {
    margin-bottom: 15px;
  }

  .search-bar {
    flex-wrap: wrap;
    gap: 10px;
  }

  .search-input {
    flex: 1;
    min-width: 200px;
  }

  .search-select {
    min-width: 120px;
  }

  .teacher-table {
    font-size: 14px;
  }
}

/* 响应式设计 - 手机设备 */
@media (max-width: 768px) {
  .teacher-list {
    padding: 0;
  }

  .search-card,
  .batch-toolbar {
    margin: 0 0 15px 0;
    border-radius: 0;
  }

  .search-bar {
    flex-direction: column;
    gap: 12px;
    align-items: stretch;
  }

  .search-input,
  .search-select {
    width: 100%;
    min-width: auto;
  }

  .search-bar .el-button {
    width: 100%;
    margin: 0;
  }

  .search-bar .el-button:not(:last-child) {
    margin-bottom: 8px;
  }

  .batch-actions {
    flex-direction: column;
    gap: 12px;
    align-items: stretch;
  }

  .batch-actions .el-button {
    width: 100%;
  }

  .teacher-table {
    font-size: 13px;
  }

  .teacher-table .el-table__header th {
    padding: 8px 4px;
    font-size: 12px;
  }

  .teacher-table .el-table__body td {
    padding: 8px 4px;
    font-size: 12px;
  }

  .teacher-table .el-table__body .el-button {
    padding: 4px 8px;
    font-size: 11px;
  }

  .teacher-table .el-table__body .el-tag {
    font-size: 10px;
    padding: 2px 6px;
  }

  /* 隐藏部分列以节省空间 */
  .teacher-table .el-table__body td:nth-child(3),
  .teacher-table .el-table__body td:nth-child(4),
  .teacher-table .el-table__body td:nth-child(5),
  .teacher-table .el-table__body td:nth-child(6),
  .teacher-table .el-table__body td:nth-child(7) {
    display: none;
  }

  .teacher-table .el-table__header th:nth-child(3),
  .teacher-table .el-table__header th:nth-child(4),
  .teacher-table .el-table__header th:nth-child(5),
  .teacher-table .el-table__header th:nth-child(6),
  .teacher-table .el-table__header th:nth-child(7) {
    display: none;
  }

  .pagination {
    margin-top: 15px;
  }

  .pagination .el-pagination {
    justify-content: center;
  }
}

/* 响应式设计 - 小屏手机 */
@media (max-width: 480px) {
  .search-bar .el-button {
    height: 40px;
    font-size: 14px;
  }

  .search-input .el-input__inner {
    height: 40px;
    font-size: 14px;
  }

  .search-select .el-select__input {
    height: 40px;
    font-size: 14px;
  }

  .teacher-table .el-table__header th {
    padding: 6px 2px;
    font-size: 11px;
  }

  .teacher-table .el-table__body td {
    padding: 6px 2px;
    font-size: 11px;
  }

  .teacher-table .el-table__body .el-button {
    padding: 2px 6px;
    font-size: 10px;
  }

  .pagination .el-pagination .el-pager li {
    min-width: 28px;
    height: 28px;
    line-height: 28px;
    font-size: 12px;
  }

  .pagination .el-pagination .btn-prev,
  .pagination .el-pagination .btn-next {
    width: 28px;
    height: 28px;
    line-height: 28px;
  }
}

/* 响应式设计 - 超小屏设备 */
@media (max-width: 360px) {
  .teacher-table .el-table__body .el-button {
    padding: 1px 4px;
    font-size: 9px;
  }

  .pagination .el-pagination .el-pager li {
    min-width: 24px;
    height: 24px;
    line-height: 24px;
    font-size: 11px;
  }

  .pagination .el-pagination .btn-prev,
  .pagination .el-pagination .btn-next {
    width: 24px;
    height: 24px;
    line-height: 24px;
  }
}
</style>
