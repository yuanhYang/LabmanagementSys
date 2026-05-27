<template>
  <div class="borrow-request-management">
    <!-- 搜索和操作区域 -->
    <el-card class="search-card">
      <el-form :model="searchForm" inline>
        <el-form-item label="请求状态">
          <el-select v-model="searchForm.status" placeholder="选择请求状态" clearable>
            <el-option label="全部" value="" />
            <el-option label="待处理" value="pending" />
            <el-option label="已批准" value="approved" />
            <el-option label="已拒绝" value="rejected" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input
            v-model="searchForm.keyword"
            placeholder="搜索申请号/时间标签/学生/设备"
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
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 借用请求列表 -->
    <el-card class="list-card">
      <template #header>
        <div class="card-header">
          <span>借用请求列表</span>
          <div class="header-actions">
            <el-button type="text" @click="refreshRequests">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="requestList"
        stripe
        @row-click="handleRowClick"
        class="request-table"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)" size="small">
              {{ row.status_display }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="学生" width="120">
          <template #default="{ row }">
            <div>
              <div class="student-name">{{ row.student_name }}</div>
              <div class="student-id">{{ row.student_id }}</div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="设备" min-width="200">
          <template #default="{ row }">
            <div>
              <div class="device-name">{{ row.device_name }}</div>
              <div class="device-model">{{ row.device_model }}</div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="借用日期" width="120">
          <template #default="{ row }">
            {{ formatDate(row.expected_borrow_date) }}
          </template>
        </el-table-column>
        <el-table-column label="归还日期" width="120">
          <template #default="{ row }">
            {{ formatDate(row.expected_return_date) }}
          </template>
        </el-table-column>
        <el-table-column label="借用用途" prop="purpose" min-width="150" show-overflow-tooltip />
        <el-table-column label="申请时间" width="120">
          <template #default="{ row }">
            {{ formatDate(row.request_date) }}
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
                v-if="row.status === 'pending'"
                size="small"
                type="success"
                @click.stop="handleApprove(row)"
              >
                <el-icon><Check /></el-icon>
                批准
              </el-button>
              <el-button
                v-if="row.status === 'pending'"
                size="small"
                type="danger"
                @click.stop="handleReject(row)"
              >
                <el-icon><Close /></el-icon>
                拒绝
              </el-button>
              <el-button
                v-if="row.status === 'approved'"
                size="small"
                type="info"
                @click.stop="handleViewTimeTag(row)"
              >
                <el-icon><Clock /></el-icon>
                查看时间标签
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          :current-page="pagination.page"
          :page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 请求详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      :title="`借用请求详情 - ${currentRequest?.student_name}`"
      width="600px"
      @close="handleCloseDetail"
    >
      <div v-if="currentRequest" class="request-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="学生姓名">
            {{ currentRequest.student_name }}
          </el-descriptions-item>
          <el-descriptions-item label="学号">
            {{ currentRequest.student_id }}
          </el-descriptions-item>
          <el-descriptions-item label="设备名称">
            {{ currentRequest.device_name }}
          </el-descriptions-item>
          <el-descriptions-item label="设备型号">
            {{ currentRequest.device_model }}
          </el-descriptions-item>
          <el-descriptions-item label="借用日期">
            {{ formatDateTime(currentRequest.expected_borrow_date) }}
          </el-descriptions-item>
          <el-descriptions-item label="归还日期">
            {{ formatDateTime(currentRequest.expected_return_date) }}
          </el-descriptions-item>
          <el-descriptions-item label="申请时间">
            {{ formatDateTime(currentRequest.request_date) }}
          </el-descriptions-item>
          <el-descriptions-item label="请求状态">
            <el-tag :type="getStatusTagType(currentRequest.status)">
              {{ currentRequest.status_display }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <div class="purpose-section">
          <h4>借用用途</h4>
          <div class="purpose-text">{{ currentRequest.purpose }}</div>
        </div>

        <div v-if="currentRequest.teacher_response" class="response-section">
          <h4>教师回复</h4>
          <div class="response-text">{{ currentRequest.teacher_response }}</div>
        </div>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="handleCloseDetail">关闭</el-button>
          <el-button
            v-if="currentRequest?.status === 'pending'"
            type="success"
            @click="handleApprove(currentRequest)"
          >
            批准
          </el-button>
          <el-button
            v-if="currentRequest?.status === 'pending'"
            type="danger"
            @click="handleReject(currentRequest)"
          >
            拒绝
          </el-button>
          <el-button
            v-if="currentRequest?.status === 'approved'"
            type="info"
            @click="handleViewTimeTag(currentRequest)"
          >
            查看时间标签
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 审批对话框 -->
    <el-dialog
      v-model="approvalDialogVisible"
      :title="`${approvalMode === 'approve' ? '批准' : '拒绝'}借用请求`"
      width="500px"
      @close="handleCloseApproval"
    >
      <el-form
        ref="approvalFormRef"
        :model="approvalForm"
        :rules="approvalRules"
        label-width="80px"
        size="large"
      >
        <el-form-item label="回复内容" prop="response">
          <el-input
            v-model="approvalForm.response"
            type="textarea"
            :rows="4"
            :placeholder="approvalMode === 'approve' ? '请输入批准说明（可选）' : '请输入拒绝原因'"
            size="default"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="handleCloseApproval">取消</el-button>
          <el-button
            :type="approvalMode === 'approve' ? 'success' : 'danger'"
            @click="handleSubmitApproval"
            :loading="submitting"
          >
            {{ approvalMode === 'approve' ? '批准' : '拒绝' }}
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, View, Check, Close, Clock } from '@element-plus/icons-vue'
import { getBorrowRequests, approveBorrowRequest, rejectBorrowRequest } from '../api/borrowRequests'
import type { BorrowRequest } from '../api/borrowRequests'

// 响应式数据
const loading = ref(false)
const requestList = ref<BorrowRequest[]>([])
const currentRequest = ref<BorrowRequest | null>(null)
const detailDialogVisible = ref(false)
const approvalDialogVisible = ref(false)
const approvalMode = ref<'approve' | 'reject'>('approve')
const submitting = ref(false)

// 搜索表单
const searchForm = reactive({
  status: '',
  keyword: '',
})

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
})

// 审批表单
const approvalForm = reactive({
  response: '',
})

const approvalFormRef = ref()

// 表单验证规则
const approvalRules = {
  response: [
    {
      required: true,
      message: approvalMode.value === 'reject' ? '请输入拒绝原因' : '请输入回复内容',
      trigger: 'blur',
    },
  ],
}

// 获取借用请求列表
const fetchRequests = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      status: searchForm.status || undefined,
      search: searchForm.keyword || undefined,
    }

    const response = await getBorrowRequests(params)
    requestList.value = response.results
    pagination.total = response.count
  } catch (error) {
    console.error('获取借用请求列表失败:', error)
    ElMessage.error('获取借用请求列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchRequests()
}

// 重置
const handleReset = () => {
  searchForm.status = ''
  searchForm.keyword = ''
  pagination.page = 1
  fetchRequests()
}

// 刷新
const refreshRequests = () => {
  fetchRequests()
}

// 分页处理
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchRequests()
}

const handleCurrentChange = (page: number) => {
  pagination.page = page
  fetchRequests()
}

// 行点击
const handleRowClick = (row: BorrowRequest) => {
  handleView(row)
}

// 查看请求
const handleView = (request: BorrowRequest) => {
  currentRequest.value = request
  detailDialogVisible.value = true
}

// 批准请求
const handleApprove = (request: BorrowRequest) => {
  currentRequest.value = request
  approvalMode.value = 'approve'
  approvalForm.response = ''
  approvalDialogVisible.value = true
}

// 拒绝请求
const handleReject = (request: BorrowRequest) => {
  currentRequest.value = request
  approvalMode.value = 'reject'
  approvalForm.response = ''
  approvalDialogVisible.value = true
}

// 提交审批
const handleSubmitApproval = async () => {
  if (!approvalFormRef.value) return

  try {
    await approvalFormRef.value.validate()
    submitting.value = true

    if (approvalMode.value === 'approve') {
      await approveBorrowRequest(currentRequest.value!.request_id, {
        response: approvalForm.response,
        send_email_notification: true,
      })
      ElMessage.success('借用请求已批准')
    } else {
      await rejectBorrowRequest(currentRequest.value!.request_id, {
        reject_reason: approvalForm.response,
        send_email_notification: true,
      })
      ElMessage.success('借用请求已拒绝')
    }

    handleCloseApproval()
    fetchRequests()
  } catch (error) {
    console.error('审批失败:', error)
    ElMessage.error('审批失败')
  } finally {
    submitting.value = false
  }
}

// 查看时间标签
const handleViewTimeTag = (request: BorrowRequest) => {
  if (request.borrow_time_tag) {
    ElMessageBox.alert(`时间标签：${request.borrow_time_tag}`, '借用时间标签', {
      confirmButtonText: '确定',
      type: 'info',
    })
  } else {
    ElMessage.warning('该申请还没有时间标签')
  }
}

// 关闭审批对话框
const handleCloseApproval = () => {
  approvalDialogVisible.value = false
  approvalForm.response = ''
}

// 关闭详情对话框
const handleCloseDetail = () => {
  detailDialogVisible.value = false
  currentRequest.value = null
}

// 获取状态标签类型
const getStatusTagType = (status: string) => {
  const typeMap: Record<string, string> = {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
  }
  return typeMap[status] || 'info'
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

// 初始化
onMounted(() => {
  fetchRequests()
})
</script>

<style scoped>
.borrow-request-management {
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

.request-table {
  cursor: pointer;
}

.student-name,
.device-name {
  font-weight: 500;
  color: #303133;
}

.student-id,
.device-model {
  font-size: 12px;
  color: #909399;
}

.pagination-container {
  margin-top: 20px;
  text-align: right;
}

.request-detail {
  max-height: 500px;
  overflow-y: auto;
}

.purpose-section,
.response-section {
  margin-top: 20px;
}

.purpose-section h4,
.response-section h4 {
  margin-bottom: 10px;
  color: #303133;
}

.purpose-text,
.response-text {
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 4px;
  line-height: 1.6;
  white-space: pre-wrap;
}

.dialog-footer {
  text-align: right;
}

.qr-content {
  text-align: center;
}

.qr-info {
  margin-bottom: 20px;
  text-align: left;
}

.qr-info p {
  margin: 8px 0;
}

.qr-code {
  margin: 20px 0;
}

.qr-placeholder {
  padding: 20px;
  border: 2px dashed #dcdfe6;
  border-radius: 8px;
  color: #909399;
}

.qr-data {
  font-family: monospace;
  font-size: 12px;
  word-break: break-all;
  margin-top: 10px;
}

.qr-actions {
  margin-top: 20px;
  display: flex;
  gap: 10px;
  justify-content: center;
}
</style>
