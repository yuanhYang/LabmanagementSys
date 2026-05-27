<template>
  <el-dialog :model-value="visible" title="教师批准记录" width="1200px" @close="handleClose">
    <div v-if="teacher" class="teacher-borrows">
      <!-- 教师信息 -->
      <el-card class="teacher-info-card">
        <el-descriptions :column="4" border>
          <el-descriptions-item label="教师姓名">
            {{ teacher.name }}
          </el-descriptions-item>
          <el-descriptions-item label="工号">
            {{ teacher.user_id }}
          </el-descriptions-item>
          <el-descriptions-item label="已批准">
            <el-tag type="success">{{ teacher.approved_borrows || 0 }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="待处理">
            <el-tag type="warning">{{ teacher.pending_borrows || 0 }}</el-tag>
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 筛选条件 -->
      <el-card class="filter-card">
        <div class="filter-bar">
          <el-select
            v-model="filterForm.status"
            placeholder="状态筛选"
            clearable
            class="filter-select"
          >
            <el-option label="全部" value="" />
            <el-option label="已批准" value="approved" />
            <el-option label="待处理" value="pending" />
            <el-option label="已归还" value="returned" />
            <el-option label="逾期" value="overdue" />
          </el-select>

          <el-date-picker
            v-model="filterForm.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            class="filter-date"
          />

          <el-button type="primary" @click="handleFilter">
            <el-icon><Search /></el-icon>
            筛选
          </el-button>

          <el-button @click="handleResetFilter">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
        </div>
      </el-card>

      <!-- 批准记录列表 -->
      <el-card class="table-card">
        <el-table :data="borrowList" v-loading="loading" stripe style="width: 100%">
          <el-table-column prop="record_id" label="记录ID" width="80" />
          <el-table-column prop="student_name" label="学生姓名" width="120" />
          <el-table-column prop="student_id" label="学号" width="100" />
          <el-table-column prop="device_name" label="设备名称" min-width="150" />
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
              {{ row.return_date ? formatDate(row.return_date) : '未归还' }}
            </template>
          </el-table-column>
          <el-table-column prop="status_display" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)" size="small">
                {{ row.status_display }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="notes" label="备注" min-width="150" show-overflow-tooltip />
          <el-table-column prop="created_at" label="批准时间" width="150">
            <template #default="{ row }">
              {{ formatDateTime(row.created_at) }}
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
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, watch, onMounted } from 'vue'
import { Search, Refresh } from '@element-plus/icons-vue'
import { getTeacherBorrows } from '../api/teachers'
import type { Teacher, TeacherBorrowRecord } from '../api/teachers'

interface Props {
  visible: boolean
  teacher: Teacher | null
}

interface Emits {
  (e: 'update:visible', value: boolean): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const loading = ref(false)
const borrowList = ref<TeacherBorrowRecord[]>([])

// 筛选表单
const filterForm = reactive({
  status: '',
  dateRange: null as [Date, Date] | null,
})

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
})

// 监听对话框显示
watch(
  () => props.visible,
  async visible => {
    if (visible && props.teacher) {
      await fetchBorrows()
    }
  }
)

// 获取批准记录
const fetchBorrows = async () => {
  if (!props.teacher) return

  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      status: filterForm.status || undefined,
    }

    const response = await getTeacherBorrows(props.teacher.id, params)
    borrowList.value = response.results
    pagination.total = response.count
  } catch (error) {
    console.error('获取批准记录失败:', error)
  } finally {
    loading.value = false
  }
}

// 筛选
const handleFilter = () => {
  pagination.page = 1
  fetchBorrows()
}

// 重置筛选
const handleResetFilter = () => {
  filterForm.status = ''
  filterForm.dateRange = null
  pagination.page = 1
  fetchBorrows()
}

// 分页处理
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchBorrows()
}

const handleCurrentChange = (page: number) => {
  pagination.page = page
  fetchBorrows()
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  borrowList.value = []
}

// 获取状态类型
const getStatusType = (status: string) => {
  const statusMap: Record<string, string> = {
    approved: 'success',
    pending: 'warning',
    returned: 'info',
    overdue: 'danger',
    cancelled: 'info',
  }
  return statusMap[status] || 'info'
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

onMounted(() => {
  if (props.visible && props.teacher) {
    fetchBorrows()
  }
})
</script>

<style scoped>
.teacher-borrows {
  max-height: 70vh;
  overflow-y: auto;
}

.teacher-info-card {
  margin-bottom: 20px;
}

.filter-card {
  margin-bottom: 20px;
}

.filter-bar {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
}

.filter-select {
  width: 150px;
}

.filter-date {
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

.dialog-footer {
  text-align: right;
}
</style>
