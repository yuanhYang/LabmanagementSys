<template>
  <div class="device-list">
    <!-- 搜索和操作栏 - 管理员/教师可见 -->
    <el-card class="search-card" v-if="isAdminOrTeacher">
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
          placeholder="设备状态"
          clearable
          class="search-select"
        >
          <el-option label="全部" value="" />
          <el-option label="可用" value="available" />
          <el-option label="已借出" value="borrowed" />
          <el-option label="维护中" value="maintenance" />
          <el-option label="损坏" value="damaged" />
          <el-option label="已报废" value="retired" />
        </el-select>

        <el-select v-model="searchForm.lab" placeholder="实验室" clearable class="search-select">
          <el-option label="全部" value="" />
          <el-option v-for="lab in labs" :key="lab.lab_id" :label="lab.name" :value="lab.lab_id" />
        </el-select>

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
          添加设备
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
          placeholder="设备状态"
          clearable
          class="search-select"
        >
          <el-option label="全部" value="" />
          <el-option label="可用" value="available" />
          <el-option label="已借出" value="borrowed" />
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

    <!-- 设备列表 -->
    <el-card class="table-card">
      <el-table :data="deviceList" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="device_id" label="设备ID" width="80">
          <template #default="{ row, $index }">
            {{ row.device_id || $index + 1 + (pagination.page - 1) * pagination.pageSize }}
          </template>
        </el-table-column>
        <el-table-column prop="name" label="设备名称" min-width="120" />
        <el-table-column prop="model" label="型号" min-width="120" />
        <el-table-column prop="lab_name" label="所属实验室" min-width="120" />
        <el-table-column prop="status_display" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ row.status_display }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="borrow_count" label="借用次数" width="100" />
        <el-table-column label="当前借用者" min-width="150">
          <template #default="{ row }">
            <div v-if="row.current_borrower_info">
              <div class="borrower-name">{{ row.current_borrower_info.student_name }}</div>
              <div class="borrower-info">
                {{ row.current_borrower_info.student_id }} -
                {{ row.current_borrower_info.student_class }}
              </div>
              <div class="borrow-date">
                <small class="text-muted">
                  借期: {{ formatDate(row.current_borrower_info.borrow_date) }}
                </small>
              </div>
              <div class="return-date">
                <small class="text-muted">
                  预期归还: {{ formatDate(row.current_borrower_info.expected_return_date) }}
                </small>
              </div>
            </div>
            <span v-else class="text-muted">无</span>
          </template>
        </el-table-column>
        <el-table-column prop="purchase_date" label="购买日期" width="120">
          <template #default="{ row }">
            {{ formatDate(row.purchase_date) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" :width="isMobile ? 96 : 120" v-bind="isMobile ? {} : { fixed: 'right' }">
          <template #default="{ row }">
            <!-- 管理员/教师可以看到所有操作 -->
            <el-dropdown
              v-if="isAdminOrTeacher"
              @command="(command) => handleAction(command, row)"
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
                  <el-dropdown-item command="delete" divided>
                    <el-icon><Delete /></el-icon>
                    删除
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
            <!-- 学生用户只能查看设备详情 -->
            <div v-else>
              <el-button type="primary" size="small" @click="handleView(row)">
                <el-icon><View /></el-icon>
                查看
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

    <!-- 设备详情对话框 -->
    <DeviceDetailDialog
      :visible="detailDialogVisible"
      :device-id="currentDeviceId"
      @update:visible="detailDialogVisible = $event"
      @edit="handleEditDevice"
      @borrow="handleBorrowDevice"
    />

    <!-- 设备编辑对话框 -->
    <DeviceDialog
      :visible="editDialogVisible"
      :device="currentDevice"
      :mode="editDialogMode"
      @success="handleDialogSuccess"
      @update:visible="editDialogVisible = $event"
    />

    <!-- 借用设备对话框 -->
    <BorrowDeviceDialog
      :visible="borrowDialogVisible"
      :device-id="currentDeviceId"
      @success="handleDialogSuccess"
      @update:visible="borrowDialogVisible = $event"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  Plus,
  ArrowDown,
  View,
  Delete,
  Document as _Document,
} from '@element-plus/icons-vue'
import { getDevices, deleteDevice } from '../api/devices'
import { getLabs } from '../api/labs'
import { getCurrentUser } from '../api/auth'
import { defineAsyncComponent } from 'vue'
const DeviceDetailDialog = defineAsyncComponent(() => import('./DeviceDetailDialog.vue'))
const DeviceDialog = defineAsyncComponent(() => import('./DeviceDialog.vue'))
const BorrowDeviceDialog = defineAsyncComponent(() => import('./BorrowDeviceDialog.vue'))
import type { Device } from '../api/devices'
import type { Lab } from '../api/labs'
import type { User } from '../api/auth'

// 响应式数据
const loading = ref(false)
const deviceList = ref<Device[]>([])
const labs = ref<Lab[]>([])
const currentUser = ref<User | null>(null)

const isMobile = ref(false)
const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

// 搜索表单
const searchForm = reactive({
  keyword: '',
  status: '',
  lab: '',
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
const borrowDialogVisible = ref(false)
const editDialogMode = ref<'view' | 'edit' | 'add'>('view')
const currentDevice = ref<Device | null>(null)
const currentDeviceId = ref<number | null>(null)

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

// 获取设备列表
const fetchDevices = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      search: searchForm.keyword || undefined,
      status: searchForm.status || undefined,
      lab: searchForm.lab ? Number(searchForm.lab) : undefined,
    }

    const response = await getDevices(params)
    deviceList.value = response.results
    pagination.total = response.count
  } catch (error) {
    console.error('获取设备列表失败:', error)
    ElMessage.error('获取设备列表失败')
  } finally {
    loading.value = false
  }
}

// 获取实验室列表
const fetchLabs = async () => {
  try {
    const response = await getLabs()
    labs.value = response.results
  } catch (error) {
    console.error('获取实验室列表失败:', error)
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchDevices()
}

// 重置
const handleReset = () => {
  searchForm.keyword = ''
  searchForm.status = ''
  searchForm.lab = ''
  pagination.page = 1
  fetchDevices()
}

// 添加设备
const handleAdd = () => {
  currentDevice.value = null
  editDialogMode.value = 'add'
  editDialogVisible.value = true
}

// 统一操作处理函数
const handleAction = (command: string, device: Device) => {
  switch (command) {
    case 'view':
      handleView(device)
      break
    case 'delete':
      handleDelete(device)
      break
  }
}

// 查看设备
const handleView = (device: Device) => {
  currentDeviceId.value = device.device_id
  detailDialogVisible.value = true
}

// 编辑设备
const handleEditDevice = (deviceId: number) => {
  const device = deviceList.value.find(d => d.device_id === deviceId)
  if (device) {
    currentDevice.value = device
    editDialogMode.value = 'edit'
    editDialogVisible.value = true
  }
}

// 借用设备
const handleBorrowDevice = (deviceId: number) => {
  currentDeviceId.value = deviceId
  borrowDialogVisible.value = true
}

// 删除设备
const handleDelete = async (device: Device) => {
  try {
    await ElMessageBox.confirm(`确定要删除设备"${device.name}"吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await deleteDevice(device.device_id)
    ElMessage.success('删除成功')
    fetchDevices()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除设备失败:', error)
      ElMessage.error('删除设备失败')
    }
  }
}

// 对话框成功回调
const handleDialogSuccess = () => {
  detailDialogVisible.value = false
  editDialogVisible.value = false
  borrowDialogVisible.value = false
  fetchDevices()
}

// 分页处理
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchDevices()
}

const handleCurrentChange = (page: number) => {
  pagination.page = page
  fetchDevices()
}

// 获取状态类型
const getStatusType = (status: string) => {
  const statusMap: Record<string, string> = {
    available: 'success',
    borrowed: 'warning',
    maintenance: 'info',
    damaged: 'danger',
    retired: 'info',
  }
  return statusMap[status] || 'info'
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

onMounted(async () => {
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
  await fetchCurrentUser()
  fetchDevices()
  fetchLabs()
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})
</script>

<style scoped>
.device-list {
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

.borrower-name {
  font-weight: 500;
  color: #303133;
}

.borrower-info {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.borrow-date,
.return-date {
  font-size: 11px;
  color: #909399;
  margin-top: 2px;
}

.text-muted {
  color: #909399;
  font-size: 12px;
}

/* 响应式设计 - 平板设备 */
@media (max-width: 1024px) {
  .search-card,
  .table-card {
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

  .device-table {
    font-size: 14px;
  }
}

/* 响应式设计 - 手机设备 */
@media (max-width: 768px) {
  .device-list {
    padding: 0;
  }

  .search-card,
  .table-card {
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

  .device-table {
    font-size: 13px;
  }

  .device-table .el-table__header th {
    padding: 8px 4px;
    font-size: 12px;
  }

  .device-table .el-table__body td {
    padding: 8px 4px;
    font-size: 12px;
  }

  .device-table .el-table__body .el-button {
    padding: 4px 8px;
    font-size: 11px;
  }

  .device-table .el-table__body .el-tag {
    font-size: 10px;
    padding: 2px 6px;
  }

  /* 隐藏部分列以节省空间 */
  .device-table .el-table__body td:nth-child(4),
  .device-table .el-table__body td:nth-child(5),
  .device-table .el-table__body td:nth-child(6),
  .device-table .el-table__body td:nth-child(7),
  .device-table .el-table__body td:nth-child(8) {
    display: none;
  }

  .device-table .el-table__header th:nth-child(4),
  .device-table .el-table__header th:nth-child(5),
  .device-table .el-table__header th:nth-child(6),
  .device-table .el-table__header th:nth-child(7),
  .device-table .el-table__header th:nth-child(8) {
    display: none;
  }

  .pagination {
    margin-top: 15px;
  }

  .pagination .el-pagination {
    justify-content: center;
  }

  .borrower-name {
    font-size: 11px;
  }

  .borrower-info,
  .borrow-date,
  .return-date {
    font-size: 10px;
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

  .device-table .el-table__header th {
    padding: 6px 2px;
    font-size: 11px;
  }

  .device-table .el-table__body td {
    padding: 6px 2px;
    font-size: 11px;
  }

  .device-table .el-table__body .el-button {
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
  .device-table .el-table__body .el-button {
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
