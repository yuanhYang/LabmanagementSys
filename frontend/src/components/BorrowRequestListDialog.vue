<template>
  <el-dialog
    v-model="visible"
    :title="isStudent ? '我的借用申请' : '借用申请管理'"
    width="90%"
    :before-close="handleClose"
    class="borrow-request-list-dialog"
  >
    <!-- 搜索和操作区域 -->
    <div class="search-section">
      <el-form :model="searchForm" inline>
        <el-form-item label="请求状态">
          <el-select
            v-model="searchForm.status"
            placeholder="选择请求状态"
            clearable
            style="width: 120px"
          >
            <el-option label="全部" value="" />
            <el-option label="待处理" value="pending" />
            <el-option label="已批准" value="approved" />
            <el-option label="已拒绝" value="rejected" />
            <el-option label="已取消" value="cancelled" />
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
          <el-button v-if="isStudent" type="success" @click="handleCreateRequest">
            <el-icon><Plus /></el-icon>
            新建申请
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 借用请求列表 -->
    <div class="request-list-section">
      <el-table
        v-loading="loading"
        :data="requestList"
        stripe
        @row-click="handleRowClick"
        class="request-table"
        height="400"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)" size="small">
              {{ row.status_display }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column v-if="!isStudent" label="学生" width="120">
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
                v-if="!isStudent && row.status === 'pending'"
                size="small"
                type="success"
                @click.stop="handleApprove(row)"
              >
                <el-icon><Check /></el-icon>
                批准
              </el-button>
              <el-button
                v-if="!isStudent && row.status === 'pending'"
                size="small"
                type="danger"
                @click.stop="handleReject(row)"
              >
                <el-icon><Close /></el-icon>
                拒绝
              </el-button>
              <el-button
                v-if="isStudent && row.status === 'pending'"
                size="small"
                type="warning"
                @click.stop="handleCancel(row)"
              >
                <el-icon><Close /></el-icon>
                取消
              </el-button>
              <el-button
                v-if="row.status === 'approved'"
                size="small"
                type="info"
                @click.stop="handleViewTimeTag(row)"
              >
                <el-icon><Clock /></el-icon>
                时间标签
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
    </div>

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

        <div v-if="currentRequest.borrow_time_tag" class="time-tag-section">
          <h4>借用时间标签</h4>
          <div class="time-tag-text">{{ currentRequest.borrow_time_tag }}</div>
        </div>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="handleCloseDetail">关闭</el-button>
          <el-button
            v-if="!isStudent && currentRequest?.status === 'pending'"
            type="success"
            @click="handleApprove(currentRequest)"
          >
            批准
          </el-button>
          <el-button
            v-if="!isStudent && currentRequest?.status === 'pending'"
            type="danger"
            @click="handleReject(currentRequest)"
          >
            拒绝
          </el-button>
          <el-button
            v-if="isStudent && currentRequest?.status === 'pending'"
            type="warning"
            @click="handleCancel(currentRequest)"
          >
            取消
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

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus, View, Check, Close, Clock } from '@element-plus/icons-vue'
import {
  getBorrowRequests,
  approveBorrowRequest,
  rejectBorrowRequest,
  cancelBorrowRequest,
} from '../api/borrowRequests'
import { getCurrentUser } from '../api/auth'
import type { BorrowRequest } from '../api/borrowRequests'
import type { User } from '../api/auth'

// Props
interface Props {
  modelValue: boolean
  isStudent?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  isStudent: false,
})

// Emits
const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  'create-request': []
}>()

// 响应式数据
const visible = computed({
  get: () => props.modelValue,
  set: value => emit('update:modelValue', value),
})

const loading = ref(false)
const requestList = ref<BorrowRequest[]>([])
const currentRequest = ref<BorrowRequest | null>(null)
const detailDialogVisible = ref(false)
const approvalDialogVisible = ref(false)
const approvalMode = ref<'approve' | 'reject'>('approve')
const submitting = ref(false)

// 当前用户
const currentUser = ref<User | null>(null)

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

// 监听弹窗显示状态
watch(visible, newVal => {
  if (newVal) {
    fetchCurrentUser()
    fetchRequests()
  }
})

// 获取当前用户信息
const fetchCurrentUser = async () => {
  try {
    const user = await getCurrentUser()
    currentUser.value = user
  } catch (error) {
    console.error('获取用户信息失败:', error)
  }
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

// 取消请求
const handleCancel = async (request: BorrowRequest) => {
  try {
    await ElMessageBox.confirm('确定要取消这个借用申请吗？', '确认取消', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await cancelBorrowRequest(request.request_id)
    ElMessage.success('借用申请已取消')
    fetchRequests()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('取消申请失败:', error)
      ElMessage.error('操作失败')
    }
  }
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
      })
      ElMessage.success('借用请求已批准')
    } else {
      await rejectBorrowRequest(currentRequest.value!.request_id, {
        reject_reason: approvalForm.response,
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

// 新建申请
const handleCreateRequest = () => {
  emit('create-request')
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

// 关闭主对话框
const handleClose = () => {
  visible.value = false
}

// 获取状态标签类型
const getStatusTagType = (status: string) => {
  const typeMap: Record<string, string> = {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
    cancelled: 'info',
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
</script>

<style scoped>
.search-section {
  margin-bottom: 20px;
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.request-list-section .request-table {
  cursor: pointer;
}

.request-list-section .student-name,
.request-list-section .device-name {
  font-weight: 500;
  color: #303133;
}

.request-list-section .student-id,
.request-list-section .device-model {
  font-size: 12px;
  color: #909399;
}

.request-list-section .pagination-container {
  margin-top: 20px;
  text-align: right;
}

.request-detail {
  max-height: 500px;
  overflow-y: auto;
}

.purpose-section,
.response-section,
.time-tag-section {
  margin-top: 20px;
}

.purpose-section h4,
.response-section h4,
.time-tag-section h4 {
  margin-bottom: 10px;
  color: #303133;
}

.purpose-text,
.response-text,
.time-tag-text {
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
