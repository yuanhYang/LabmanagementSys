<template>
  <div class="borrow-record-list">
    <!-- 搜索和操作栏 - 管理员/教师可见 -->
    <el-card class="search-card" v-if="isAdminOrTeacher">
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

        <el-select
          v-model="searchForm.status"
          placeholder="借用状态"
          clearable
          class="search-select"
        >
          <el-option label="全部" value="" />
          <el-option label="已借出" value="borrowed" />
          <el-option label="已归还" value="returned" />
          <el-option label="逾期" value="overdue" />
          <el-option label="丢失" value="lost" />
        </el-select>

        <el-select
          v-model="searchForm.device"
          placeholder="设备"
          clearable
          filterable
          class="search-select"
        >
          <el-option label="全部" value="" />
          <el-option
            v-for="device in devices"
            :key="device.device_id"
            :label="device.name"
            :value="device.device_id"
          />
        </el-select>

        <el-date-picker
          v-model="searchForm.dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          class="search-date"
        />

        <el-button type="primary" @click="handleSearch">
          <el-icon><Search /></el-icon>
          搜索
        </el-button>

        <el-button @click="handleReset">
          <el-icon><Refresh /></el-icon>
          重置
        </el-button>

        <el-button type="success" @click="handleAdd">
          <el-icon><Plus /></el-icon>
          新增借用
        </el-button>

        <el-button type="warning" @click="handleOverdue">
          <el-icon><Warning /></el-icon>
          逾期记录
        </el-button>
      </div>
    </el-card>

    <!-- 学生用户搜索栏 - 简化版 -->
    <el-card class="search-card" v-else>
      <div class="search-bar">
        <el-input
          v-model="searchForm.keyword"
          placeholder="搜索设备名称或型号"
          class="search-input"
          @keyup.enter="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>

        <el-select
          v-model="searchForm.status"
          placeholder="借用状态"
          clearable
          class="search-select"
        >
          <el-option label="全部" value="" />
          <el-option label="已借出" value="borrowed" />
          <el-option label="已归还" value="returned" />
        </el-select>

        <el-button type="primary" @click="handleSearch">
          <el-icon><Search /></el-icon>
          搜索
        </el-button>

        <el-button @click="handleReset">
          <el-icon><Refresh /></el-icon>
          重置
        </el-button>
      </div>
    </el-card>

    <!-- 借用记录列表 -->
    <el-card class="table-card">
      <el-table :data="recordList" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="record_id" label="记录ID" width="80">
          <template #default="{ row, $index }">
            {{ row.record_id || $index + 1 + (pagination.page - 1) * pagination.pageSize }}
          </template>
        </el-table-column>
        <el-table-column label="设备信息" min-width="150">
          <template #default="{ row }">
            <div>
              <div class="device-name">{{ row.device_name }}</div>
              <div class="device-model">{{ row.device_model }}</div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="学生信息" min-width="150">
          <template #default="{ row }">
            <div>
              <div class="student-name">{{ row.student_name }}</div>
              <div class="student-info">{{ row.student_id }} - {{ row.student_class }}</div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="borrow_date" label="借用日期" width="120">
          <template #default="{ row }">
            {{ formatDate(row.borrow_date) }}
          </template>
        </el-table-column>
        <el-table-column prop="expected_return_date" label="预期归还" width="120">
          <template #default="{ row }">
            {{ formatDate(row.expected_return_date) }}
          </template>
        </el-table-column>
        <el-table-column prop="return_date" label="实际归还" width="120">
          <template #default="{ row }">
            {{ row.return_date ? formatDate(row.return_date) : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="status_display" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ row.status_display }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="days_borrowed" label="借用天数" width="100" />
        <el-table-column label="登记教师" width="120">
          <template #default="{ row }">
            <div>
              <div class="teacher-name">{{ row.registered_by_name || '未知' }}</div>
              <div class="teacher-id">{{ row.registered_by_id || '' }}</div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="notes" label="备注" min-width="120" show-overflow-tooltip />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <!-- 管理员/教师可以看到所有操作 -->
            <el-dropdown
              v-if="isAdminOrTeacher"
              @command="(command: string) => handleAction(command, row)"
              trigger="click"
            >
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
                  <el-dropdown-item v-if="row.status === 'borrowed'" command="return">
                    <el-icon><Check /></el-icon>
                    归还设备
                  </el-dropdown-item>
                  <el-dropdown-item command="delete" divided>
                    <el-icon><Delete /></el-icon>
                    删除记录
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
            <!-- 学生用户只能查看自己的借用记录 -->
            <el-dropdown
              v-else
              @command="(command: string) => handleAction(command, row)"
              trigger="click"
            >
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

    <!-- 借用记录详情/编辑对话框 -->
    <BorrowRecordDialog
      :visible="dialogVisible"
      :record="currentRecord"
      :mode="dialogMode"
      @success="handleDialogSuccess"
      @update:visible="dialogVisible = $event"
    />

    <!-- 归还设备对话框 -->
    <ReturnDeviceDialog
      :visible="returnDialogVisible"
      :record="currentRecord"
      @success="handleDialogSuccess"
      @update:visible="returnDialogVisible = $event"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  Plus,
  Warning,
  ArrowDown,
  View,
  Check,
  Delete,
} from '@element-plus/icons-vue'
import { getBorrowRecords, deleteBorrowRecord, getOverdueRecords } from '../api/borrow'
import { getCurrentStudentBorrows } from '../api/students'
import { getDevices } from '../api/devices'
import { getCurrentUser } from '../api/auth'
import { defineAsyncComponent } from 'vue'
const BorrowRecordDialog = defineAsyncComponent(() => import('./BorrowRecordDialog.vue'))
const ReturnDeviceDialog = defineAsyncComponent(() => import('./ReturnDeviceDialog.vue'))
import type { BorrowRecord } from '../api/borrow'
import type { Device } from '../api/devices'
import type { User } from '../api/auth'

// 响应式数据
const loading = ref(false)
const recordList = ref<BorrowRecord[]>([])
const devices = ref<Device[]>([])
const currentUser = ref<User | null>(null)

// 搜索表单
const searchForm = reactive({
  keyword: '',
  status: '',
  device: '',
  dateRange: null as [string, string] | null,
})

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
})

// 对话框
const dialogVisible = ref(false)
const returnDialogVisible = ref(false)
const dialogMode = ref<'view' | 'edit' | 'add'>('view')
const currentRecord = ref<BorrowRecord | null>(null)

// 计算属性：是否为管理员或教师
const isAdminOrTeacher = computed(() => {
  if (!currentUser.value) return false
  return (
    currentUser.value.is_superuser ||
    currentUser.value.roles.some(role =>
      ['管理员', '超级管理员', '教师', 'admin', 'teacher'].includes(role.name)
    )
  )
})

// 获取当前用户信息
const fetchCurrentUser = async () => {
  try {
    currentUser.value = await getCurrentUser()
  } catch (error) {
    console.error('获取用户信息失败:', error)
  }
}

// 获取借用记录列表
const fetchRecords = async () => {
  loading.value = true
  try {
    if (isAdminOrTeacher.value) {
      // 管理员/教师获取所有借用记录
      const params = {
        page: pagination.page,
        page_size: pagination.pageSize,
        search: searchForm.keyword || undefined,
        status: searchForm.status || undefined,
        device: searchForm.device ? Number(searchForm.device) : undefined,
      }

      const response = await getBorrowRecords(params)
      recordList.value = response.results
      pagination.total = response.count
    } else {
      // 学生用户只能获取自己的借用记录
      const records = await getCurrentStudentBorrows()
      // 转换类型以匹配BorrowRecord接口
      recordList.value = records as any[]
      pagination.total = records.length
    }
  } catch (error) {
    console.error('获取借用记录失败:', error)
    ElMessage.error('获取借用记录失败')
  } finally {
    loading.value = false
  }
}

// 获取设备列表
const fetchDevices = async () => {
  try {
    const response = await getDevices()
    devices.value = response.results
  } catch (error) {
    console.error('获取设备列表失败:', error)
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchRecords()
}

// 重置
const handleReset = () => {
  searchForm.keyword = ''
  searchForm.status = ''
  searchForm.device = ''
  searchForm.dateRange = null
  pagination.page = 1
  fetchRecords()
}

// 添加借用记录
const handleAdd = () => {
  currentRecord.value = null
  dialogMode.value = 'add'
  dialogVisible.value = true
}

// 统一操作处理函数
const handleAction = (command: string, record: BorrowRecord) => {
  currentRecord.value = record

  switch (command) {
    case 'view':
      handleView(record)
      break
    case 'return':
      handleReturn(record)
      break
    case 'delete':
      handleDelete(record)
      break
  }
}

// 查看借用记录
const handleView = (record: BorrowRecord) => {
  currentRecord.value = record
  dialogMode.value = 'view'
  dialogVisible.value = true
}

// 归还设备
const handleReturn = (record: BorrowRecord) => {
  currentRecord.value = record
  returnDialogVisible.value = true
}

// 删除借用记录
const handleDelete = async (record: BorrowRecord) => {
  try {
    await ElMessageBox.confirm(`确定要删除借用记录吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await deleteBorrowRecord(record.record_id)
    ElMessage.success('删除成功')
    fetchRecords()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除借用记录失败:', error)
      ElMessage.error('删除借用记录失败')
    }
  }
}

// 查看逾期记录
const handleOverdue = async () => {
  try {
    const overdueRecords = await getOverdueRecords()
    recordList.value = overdueRecords
    pagination.total = overdueRecords.length
    ElMessage.info(`找到 ${overdueRecords.length} 条逾期记录`)
  } catch (error) {
    console.error('获取逾期记录失败:', error)
    ElMessage.error('获取逾期记录失败')
  }
}

// 对话框成功回调
const handleDialogSuccess = () => {
  dialogVisible.value = false
  returnDialogVisible.value = false
  fetchRecords()
}

// 分页处理
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchRecords()
}

const handleCurrentChange = (page: number) => {
  pagination.page = page
  fetchRecords()
}

// 获取状态类型
const getStatusType = (status: string) => {
  const statusMap: Record<string, string> = {
    borrowed: 'warning',
    returned: 'success',
    overdue: 'danger',
    lost: 'info',
  }
  return statusMap[status] || 'info'
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

onMounted(async () => {
  await fetchCurrentUser()
  fetchRecords()
  fetchDevices()
})
</script>

<style scoped>
.borrow-record-list {
  padding: 0;
  height: 100%;
  width: 100%;
  overflow-y: auto;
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
  width: 250px;
}

.search-select {
  width: 150px;
}

.search-date {
  width: 240px;
}

.table-card {
  margin-bottom: 20px;
}

.pagination {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.device-name,
.student-name {
  font-weight: 500;
  color: #303133;
}

.device-model,
.student-info {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.teacher-name {
  font-weight: 500;
  color: #303133;
}

.teacher-id {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

@media (max-width: 768px) {
  .borrow-record-list {
    padding: 0;
  }

  .search-card {
    margin: 0 0 15px 0;
    border-radius: 0;
  }

  .search-bar {
    flex-direction: column;
    gap: 12px;
    align-items: stretch;
  }

  .search-input,
  .search-select,
  .search-date {
    width: 100%;
  }

  .search-bar .el-button {
    width: 100%;
    margin: 0;
    justify-content: center;
  }

  .search-bar .el-button:not(:last-child) {
    margin-bottom: 8px;
  }
}
</style>
