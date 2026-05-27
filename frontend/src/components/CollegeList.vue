<template>
  <div class="college-list">
    <!-- 搜索和操作栏 -->
    <el-card class="search-card">
      <div class="search-bar">
        <el-input
          v-model="searchForm.keyword"
          placeholder="搜索学院名称或ID"
          class="search-input"
          @keyup.enter="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>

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
          添加学院
        </el-button>
      </div>
    </el-card>

    <!-- 学院列表 -->
    <el-card class="table-card">
      <el-table :data="collegeList" v-loading="loading" stripe table-layout="fixed" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" sortable />
        <el-table-column prop="name" label="学院名称" min-width="150" sortable />
        <el-table-column prop="dean" label="院长" min-width="120" show-overflow-tooltip sortable />
        <el-table-column
          prop="contact_phone"
          label="联系电话"
          min-width="150"
          class-name="nowrap-cell"
          show-overflow-tooltip
          sortable
        />
        <el-table-column
          prop="contact_email"
          label="联系邮箱"
          min-width="240"
          class-name="nowrap-cell"
          show-overflow-tooltip
          sortable
        />
        <el-table-column
          prop="address"
          label="地址"
          min-width="150"
          show-overflow-tooltip
          sortable
        />
        <el-table-column prop="created_at" label="创建时间" width="120">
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
                  <el-dropdown-item command="delete" divided>
                    <el-icon><Delete /></el-icon>
                    删除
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

    <!-- 学院详情对话框 -->
    <CollegeDetailDialog
      :visible="detailDialogVisible"
      :college="currentCollege"
      :mode="detailDialogMode"
      @success="handleDetailSuccess"
      @update:visible="detailDialogVisible = $event"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus, ArrowDown, View, Delete } from '@element-plus/icons-vue'
import { defineAsyncComponent } from 'vue'
import { getColleges, deleteCollege, type College } from '../api/colleges'

const CollegeDetailDialog = defineAsyncComponent(() => import('./CollegeDetailDialog.vue'))

// 响应式数据
const loading = ref(false)
const collegeList = ref<College[]>([])

const isMobile = ref(false)
const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

// 搜索表单
const searchForm = reactive({
  keyword: '',
})

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
})

// 对话框
const detailDialogVisible = ref(false)
const detailDialogMode = ref<'view' | 'edit' | 'add'>('view')
const currentCollege = ref<College | null>(null)

// 编辑对话框
const editDialogVisible = ref(false)
const editDialogMode = ref<'view' | 'edit' | 'add'>('view')

// 获取学院列表
const fetchColleges = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      search: searchForm.keyword || undefined,
    }

    const response = await getColleges(params)
    collegeList.value = response.results
    pagination.total = response.count
  } catch (error) {
    console.error('获取学院列表失败:', error)
    ElMessage.error('获取学院列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchColleges()
}

// 重置
const handleReset = () => {
  searchForm.keyword = ''
  pagination.page = 1
  fetchColleges()
}

// 添加学院
const handleAdd = () => {
  currentCollege.value = null
  editDialogMode.value = 'add'
  editDialogVisible.value = true
}

// 统一操作处理函数
const handleAction = (command: string, college: College) => {
  currentCollege.value = college

  switch (command) {
    case 'view':
      detailDialogMode.value = 'view'
      detailDialogVisible.value = true
      break
    case 'delete':
      handleDelete(college)
      break
  }
}

// 删除学院
const handleDelete = async (college: College) => {
  try {
    await ElMessageBox.confirm(`确定要删除学院"${college.name}"吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await deleteCollege(college.college_id)
    ElMessage.success('删除成功')
    fetchColleges()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除学院失败:', error)
      ElMessage.error('删除学院失败')
    }
  }
}

// 详情对话框成功回调
const handleDetailSuccess = () => {
  detailDialogVisible.value = false
  fetchColleges()
}

// 分页处理
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchColleges()
}

const handleCurrentChange = (page: number) => {
  pagination.page = page
  fetchColleges()
}

// 格式化日期
const formatDate = (date: string) => {
  const d = new Date(date)
  return `${d.getFullYear()}/${d.getMonth() + 1}/${d.getDate()}`
}

onMounted(() => {
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
  fetchColleges()
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})
</script>

<style scoped>
.college-list {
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

.table-card {
  margin-bottom: 20px;
}

.pagination {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

@media (max-width: 768px) {
  .search-bar {
    flex-direction: column;
    gap: 12px;
    align-items: stretch;
  }

  .search-input {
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
