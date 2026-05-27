<template>
  <div class="student-list">
    <!-- 搜索和操作栏 -->
    <el-card class="search-card" v-if="isAdmin">
      <div class="search-bar">
        <el-input
          v-model="searchForm.keyword"
          placeholder="搜索学生姓名或学号"
          class="search-input"
          @keyup.enter="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>

        <el-select v-model="searchForm.class_no" placeholder="班级" clearable class="search-select">
          <el-option label="全部" value="" />
          <el-option
            v-for="classNo in classList"
            :key="classNo"
            :label="classNo"
            :value="classNo"
          />
        </el-select>

        <el-button type="primary" @click="handleSearch">
          <el-icon><Search /></el-icon>
          搜索
        </el-button>

        <el-button @click="handleReset">
          <el-icon><Refresh /></el-icon>
          重置
        </el-button>

        <el-button type="success" @click="handleAddStudent">
          <el-icon><Plus /></el-icon>
          添加学生
        </el-button>
      </div>
    </el-card>

    <!-- 学生用户信息提示 -->
    <el-card class="info-card" v-else>
      <el-alert
        title="个人信息查看"
        type="info"
        description="您只能查看和编辑自己的信息"
        show-icon
        :closable="false"
      />
    </el-card>

    <!-- 批量操作工具栏 -->
    <el-card class="batch-toolbar" v-if="isAdmin && selectedStudents.length > 0">
      <div class="batch-actions">
        <span class="selected-count">已选择 {{ selectedStudents.length }} 个学生</span>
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

    <!-- 学生列表 -->
    <el-card class="table-card">
      <el-table
        :data="studentList"
        v-loading="loading"
        stripe
        table-layout="fixed"
        style="width: 100%"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" v-if="isAdmin" />
        <el-table-column prop="id" label="ID" width="60">
          <template #default="{ row, $index }">
            {{ row.id || $index + 1 + (pagination.page - 1) * pagination.pageSize }}
          </template>
        </el-table-column>
        <el-table-column
          prop="student_id"
          label="学号"
          width="140"
          class-name="nowrap-cell"
          show-overflow-tooltip
          sortable
        />
        <el-table-column prop="name" label="姓名" width="100" sortable />
        <el-table-column prop="gender_display" label="性别" width="80" sortable />
        <el-table-column prop="class_no" label="班级" min-width="120" sortable />
        <el-table-column prop="college_name" label="所属学院" min-width="120" sortable>
          <template #default="{ row }">
            {{ row.college_name || '未分配' }}
          </template>
        </el-table-column>
        <el-table-column
          prop="telephone"
          label="电话"
          width="140"
          class-name="nowrap-cell"
          show-overflow-tooltip
          sortable
        />
        <el-table-column label="学生状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStudentStatusType(row.status)" size="small">
              {{ getStudentStatusDisplay(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="in_date" label="入学时间" width="120">
          <template #default="{ row }">
            {{ formatDate(row.in_date) }}
          </template>
        </el-table-column>
        <el-table-column prop="borrow_count" label="借用次数" width="100" />
        <el-table-column prop="overdue_count" label="逾期次数" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.overdue_count > 0" type="danger" size="small">
              {{ row.overdue_count }}
            </el-tag>
            <span v-else>0</span>
          </template>
        </el-table-column>
        <el-table-column label="当前借用" min-width="150">
          <template #default="{ row }">
            <div v-if="row.current_borrows.length > 0">
              <div
                v-for="borrow in row.current_borrows.slice(0, 2)"
                :key="borrow.record_id"
                class="borrow-item"
              >
                {{ borrow.device_name }}
              </div>
              <div v-if="row.current_borrows.length > 2" class="more-borrows">
                等{{ row.current_borrows.length }}件设备
              </div>
            </div>
            <span v-else class="text-muted">无</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" :width="isMobile ? 96 : 120" v-bind="isMobile ? {} : { fixed: 'right' }">
          <template #default="{ row }">
            <!-- 管理员可以看到所有操作 -->
            <el-dropdown v-if="isAdmin" trigger="click">
              <el-button type="primary" size="small">
                操作
                <el-icon class="el-icon--right"><ArrowDown /></el-icon>
              </el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item @click="handleAction('view', row)">
                    <el-icon><View /></el-icon>
                    查看详情
                  </el-dropdown-item>
                  <el-dropdown-item @click="handleAction('status', row)" divided>
                    <el-icon><Setting /></el-icon>
                    状态管理
                  </el-dropdown-item>
                  <el-dropdown-item @click="handleAction('delete', row)" divided>
                    <el-icon><Delete /></el-icon>
                    删除
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
            <!-- 学生用户只能查看自己的信息 -->
            <div v-else>
              <el-button
                v-if="!isUserFrozen"
                type="primary"
                size="small"
                @click="handleStudentView(row)"
              >
                <el-icon><View /></el-icon>
                查看详情
              </el-button>
              <el-button v-if="isUserFrozen" type="info" size="small" disabled>
                <el-icon><Lock /></el-icon>
                已被冻结
              </el-button>
            </div>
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

    <!-- 学生详情对话框 -->
    <StudentDetailDialog
      :visible="detailDialogVisible"
      :student="currentStudent"
      @edit="handleEditStudent"
      @editProfile="handleEditProfile"
      @update:visible="detailDialogVisible = $event"
    />

    <!-- 学生编辑对话框 -->
    <StudentDialog
      :visible="editDialogVisible"
      :student="currentStudent"
      :mode="editDialogMode"
      @success="handleEditSuccess"
      @update:visible="editDialogVisible = $event"
    />

    <!-- 状态管理对话框 -->
    <StudentStatusDialog
      :visible="statusDialogVisible"
      :student="currentStudent"
      @success="handleStatusSuccess"
      @update:visible="statusDialogVisible = $event"
    />

    <!-- 批量修改对话框 -->
    <BatchEditDialog
      :visible="batchEditDialogVisible"
      :selected-items="selectedStudents"
      type="student"
      @success="handleBatchEditSuccess"
      @update:visible="batchEditDialogVisible = $event"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  ArrowDown,
  View,
  Delete,
  Edit,
  Setting,
  Plus,
} from '@element-plus/icons-vue'
import { getStudents, deleteStudent, getCurrentStudent } from '../api/students'
import { getCurrentUser } from '../api/auth'
import { defineAsyncComponent } from 'vue'
const StudentDetailDialog = defineAsyncComponent(() => import('./StudentDetailDialog.vue'))
const StudentDialog = defineAsyncComponent(() => import('./StudentDialog.vue'))
const StudentStatusDialog = defineAsyncComponent(() => import('./StudentStatusDialog.vue'))
const BatchEditDialog = defineAsyncComponent(() => import('./BatchEditDialog.vue'))
import type { Student } from '../api/students'
import type { User } from '../api/auth'

// 响应式数据
const loading = ref(false)
const studentList = ref<Student[]>([])
const classList = ref<string[]>([])
const currentUser = ref<User | null>(null)

// 搜索表单
const searchForm = reactive({
  keyword: '',
  class_no: '',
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
const editDialogMode = ref<'view' | 'edit' | 'add'>('edit')
const statusDialogVisible = ref(false)
const batchEditDialogVisible = ref(false)
const currentStudent = ref<Student | null>(null)

// 批量操作
const selectedStudents = ref<Student[]>([])

const isMobile = ref(false)
const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

// 计算属性：是否为管理员或教师
const isAdmin = computed(() => {
  if (!currentUser.value) return false
  return (
    currentUser.value.is_superuser ||
    currentUser.value.roles.some(role =>
      ['管理员', '超级管理员', 'admin', '教师', 'teacher'].includes(role.name)
    )
  )
})

// 计算属性：用户是否被冻结
const isUserFrozen = computed(() => {
  if (!currentUser.value) return false
  return currentUser.value.status === 'frozen'
})

// 获取当前用户信息
const fetchCurrentUser = async () => {
  try {
    currentUser.value = await getCurrentUser()
  } catch (error) {
    console.error('获取用户信息失败:', error)
  }
}

// 获取学生列表
const fetchStudents = async () => {
  loading.value = true
  try {
    if (isAdmin.value) {
      // 管理员获取所有学生列表
      const params = {
        page: pagination.page,
        page_size: pagination.pageSize,
        search: searchForm.keyword || undefined,
        class_no: searchForm.class_no || undefined,
      }

      const response = await getStudents(params)
      studentList.value = response.results
      pagination.total = response.count

      // 提取班级列表
      const classes = new Set<string>()
      response.results.forEach(student => {
        if (student.class_no) {
          classes.add(student.class_no)
        }
      })
      classList.value = Array.from(classes).sort()
    } else {
      // 学生用户只能获取自己的信息
      const student = await getCurrentStudent()
      studentList.value = [student]
      pagination.total = 1
      classList.value = []
    }
  } catch (error) {
    console.error('获取学生信息失败:', error)
    ElMessage.error('获取学生信息失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchStudents()
}

// 重置
const handleReset = () => {
  searchForm.keyword = ''
  searchForm.class_no = ''
  pagination.page = 1
  fetchStudents()
}

// 统一操作处理函数
const handleAction = (command: string, student: Student) => {
  if (!student) return

  currentStudent.value = student

  switch (command) {
    case 'view':
      handleView()
      break
    case 'status':
      handleStatus()
      break
    case 'delete':
      handleDelete(student)
      break
  }
}

// 查看学生
const handleView = () => {
  detailDialogVisible.value = true
}

// 状态管理
const handleStatus = () => {
  statusDialogVisible.value = true
}

// 学生用户查看详情
const handleStudentView = (student: Student) => {
  currentStudent.value = student
  detailDialogVisible.value = true
}

// 删除学生
const handleDelete = async (student: Student) => {
  try {
    await ElMessageBox.confirm(`确定要删除学生"${student.name}"吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await deleteStudent(student.id)
    ElMessage.success('删除成功')
    fetchStudents()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除学生失败:', error)
      ElMessage.error('删除学生失败')
    }
  }
}

// 编辑学生
const handleEditStudent = (student: Student | null) => {
  currentStudent.value = student
  editDialogMode.value = 'edit'
  editDialogVisible.value = true
  detailDialogVisible.value = false
}

// 添加学生
const handleAddStudent = () => {
  currentStudent.value = null
  editDialogMode.value = 'add'
  editDialogVisible.value = true
}

// 编辑成功回调
const handleEditSuccess = () => {
  editDialogVisible.value = false
  fetchStudents()
}

// 状态管理成功回调
const handleStatusSuccess = () => {
  statusDialogVisible.value = false
  fetchStudents()
}

// 编辑个人信息（学生用户）
const handleEditProfile = () => {
  // 关闭当前对话框
  detailDialogVisible.value = false
  // 触发父组件的事件，让父组件处理跳转到用户资料编辑
  // 这里可以通过emit通知父组件，或者直接跳转
  ElMessage.info('请通过右上角用户菜单编辑个人信息')
}

// 选择变化处理
const handleSelectionChange = (selection: Student[]) => {
  selectedStudents.value = selection
}

// 批量修改
const handleBatchEdit = () => {
  if (selectedStudents.value.length === 0) {
    ElMessage.warning('请先选择要修改的学生')
    return
  }
  batchEditDialogVisible.value = true
}

// 批量删除
const handleBatchDelete = async () => {
  if (selectedStudents.value.length === 0) {
    ElMessage.warning('请先选择要删除的学生')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedStudents.value.length} 个学生吗？此操作不可恢复！`,
      '批量删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    // 执行批量删除
    const deletePromises = selectedStudents.value.map(student => deleteStudent(student.id))
    await Promise.all(deletePromises)

    ElMessage.success(`成功删除 ${selectedStudents.value.length} 个学生`)
    selectedStudents.value = []
    await fetchStudents()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量删除失败:', error)
      ElMessage.error('批量删除失败')
    }
  }
}

// 批量修改成功回调
const handleBatchEditSuccess = () => {
  selectedStudents.value = []
  fetchStudents()
}

// 分页处理
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchStudents()
}

const handleCurrentChange = (page: number) => {
  pagination.page = page
  fetchStudents()
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

// 获取学生状态类型
const getStudentStatusType = (status: string) => {
  const statusMap: Record<string, string> = {
    normal: 'success',
    frozen: 'warning',
    banned: 'danger',
  }
  return statusMap[status] || 'info'
}

// 获取学生状态显示文本
const getStudentStatusDisplay = (status: string) => {
  const statusMap: Record<string, string> = {
    normal: '正常',
    frozen: '冻结',
    banned: '禁止登录',
  }
  return statusMap[status] || status
}

onMounted(async () => {
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
  await fetchCurrentUser()
  await fetchStudents()
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})
</script>

<style scoped>
.student-list {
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

.search-card,
.info-card {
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
  width: 100%;
  overflow-x: auto;
  overflow-y: hidden;
}

.pagination :deep(.el-pagination) {
  flex-wrap: wrap;
}

.borrow-item {
  font-size: 12px;
  color: #606266;
  margin-bottom: 2px;
}

.more-borrows {
  font-size: 12px;
  color: #909399;
  font-style: italic;
}

.text-muted {
  color: #909399;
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
  .info-card,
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

  .student-table {
    font-size: 14px;
  }
}

/* 响应式设计 - 手机设备 */
@media (max-width: 768px) {
  .student-list {
    padding: 0;
  }

  .search-card,
  .info-card,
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

  .student-table {
    font-size: 13px;
  }

  .student-table .el-table__header th {
    padding: 8px 4px;
    font-size: 12px;
  }

  .student-table .el-table__body td {
    padding: 8px 4px;
    font-size: 12px;
  }

  .student-table .el-table__body .el-button {
    padding: 4px 8px;
    font-size: 11px;
  }

  .student-table .el-table__body .el-tag {
    font-size: 10px;
    padding: 2px 6px;
  }

  /* 隐藏部分列以节省空间 */
  .student-table .el-table__body td:nth-child(3),
  .student-table .el-table__body td:nth-child(4),
  .student-table .el-table__body td:nth-child(5),
  .student-table .el-table__body td:nth-child(6) {
    display: none;
  }

  .student-table .el-table__header th:nth-child(3),
  .student-table .el-table__header th:nth-child(4),
  .student-table .el-table__header th:nth-child(5),
  .student-table .el-table__header th:nth-child(6) {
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

  .student-table .el-table__header th {
    padding: 6px 2px;
    font-size: 11px;
  }

  .student-table .el-table__body td {
    padding: 6px 2px;
    font-size: 11px;
  }

  .student-table .el-table__body .el-button {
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
  .student-table .el-table__body .el-button {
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
