<template>
  <div class="lab-list">
    <!-- 搜索和操作栏 -->
    <el-card class="search-card" v-if="canManage">
      <div class="search-bar">
        <el-input
          v-model="searchForm.keyword"
          placeholder="搜索实验室名称或位置"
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
          添加实验室
        </el-button>
      </div>
    </el-card>

    <!-- 学生用户信息提示和搜索 -->
    <el-card class="info-card" v-else>
      <div class="student-search">
        <el-alert
          title="实验室信息查看"
          type="info"
          description="您只能查看实验室信息，无法进行修改操作"
          show-icon
          :closable="false"
          style="margin-bottom: 16px"
        />
        <div class="search-bar">
          <el-input
            v-model="searchForm.keyword"
            placeholder="搜索实验室名称或位置"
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
        </div>
      </div>
    </el-card>

    <!-- 批量操作工具栏 -->
    <el-card class="batch-toolbar" v-if="canManage && selectedLabs.length > 0">
      <div class="batch-actions">
        <span class="selected-count">已选择 {{ selectedLabs.length }} 个实验室</span>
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

    <!-- 实验室列表 -->
    <el-card class="table-card">
      <el-table
        :data="labList"
        v-loading="loading"
        stripe
        style="width: 100%"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" v-if="canManage" />
        <el-table-column prop="lab_id" label="ID" width="60">
          <template #default="{ row, $index }">
            {{ row.lab_id || $index + 1 + (pagination.page - 1) * pagination.pageSize }}
          </template>
        </el-table-column>
        <el-table-column prop="name" label="实验室名称" min-width="120" sortable />
        <el-table-column prop="location" label="位置" min-width="100" sortable />
        <el-table-column prop="college_name" label="所属学院" min-width="100" sortable>
          <template #default="{ row }">
            {{ row.college_name || '未分配' }}
          </template>
        </el-table-column>
        <el-table-column
          prop="description"
          label="描述"
          min-width="150"
          show-overflow-tooltip
          sortable
        />
        <el-table-column prop="device_count" label="设备总数" width="80" sortable />
        <el-table-column prop="available_devices" label="可用" width="60">
          <template #default="{ row }">
            <el-tag type="success" size="small">{{ row.available_devices }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="borrowed_devices" label="已借" width="60">
          <template #default="{ row }">
            <el-tag type="warning" size="small">{{ row.borrowed_devices }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="maintenance_devices" label="维护" width="60">
          <template #default="{ row }">
            <el-tag type="info" size="small">{{ row.maintenance_devices }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" :width="isMobile ? 96 : 120" v-bind="isMobile ? {} : { fixed: 'right' }">
          <template #default="{ row }">
            <!-- 管理员/教师可以看到所有操作 -->
            <el-dropdown
              v-if="canManage"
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
                  <el-dropdown-item command="devices">
                    <el-icon><Monitor /></el-icon>
                    查看设备
                  </el-dropdown-item>
                  <el-dropdown-item v-if="isAdmin" command="set_principal_teacher" divided>
                    <el-icon><Edit /></el-icon>
                    修改负责老师
                  </el-dropdown-item>
                  <el-dropdown-item command="delete" divided>
                    <el-icon><Delete /></el-icon>
                    删除
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
            <!-- 学生用户只能查看实验室详情和设备 -->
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
                  <el-dropdown-item command="devices">
                    <el-icon><Monitor /></el-icon>
                    查看设备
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

    <!-- 实验室详情对话框 -->
    <LabDetailDialog
      :visible="detailDialogVisible"
      :lab="currentLab"
      @update:visible="detailDialogVisible = $event"
      @edit="handleEditLab"
      @devices="handleViewDevices"
    />

    <!-- 实验室编辑对话框 -->
    <LabDialog
      :visible="editDialogVisible"
      :lab="currentLab"
      :mode="editDialogMode"
      @success="handleEditSuccess"
      @update:visible="editDialogVisible = $event"
    />

    <!-- 实验室设备对话框 -->
    <LabDevicesDialog
      :visible="devicesDialogVisible"
      :lab="currentLab"
      @update:visible="devicesDialogVisible = $event"
    />

    <!-- 批量修改对话框 -->
    <BatchEditDialog
      :visible="batchEditDialogVisible"
      :selected-items="selectedLabs"
      type="lab"
      @success="handleBatchEditSuccess"
      @update:visible="batchEditDialogVisible = $event"
    />

    <el-dialog
      v-model="principalDialogVisible"
      title="修改实验室负责老师"
      width="520px"
      destroy-on-close
    >
      <el-form label-width="110px">
        <el-form-item label="实验室">
          <span>{{ currentLab?.name }}</span>
        </el-form-item>
        <el-form-item label="选择教师">
          <el-select
            v-model="selectedTeacherId"
            filterable
            remote
            reserve-keyword
            placeholder="输入教师姓名/工号搜索"
            :remote-method="fetchTeacherOptions"
            :loading="teacherLoading"
            style="width: 100%"
          >
            <el-option
              v-for="t in teacherOptions"
              :key="t.id"
              :label="`${t.name}（${t.teacher_id}）`"
              :value="t.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="principalDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="principalSubmitting" @click="handleSubmitPrincipalTeacher">
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus, ArrowDown, View, Monitor, Delete, Edit } from '@element-plus/icons-vue'
import { getLabs, deleteLab, setLabPrincipalTeacher } from '../api/labs'
import { defineAsyncComponent } from 'vue'
const LabDetailDialog = defineAsyncComponent(() => import('./LabDetailDialog.vue'))
const LabDialog = defineAsyncComponent(() => import('./LabDialog.vue'))
const LabDevicesDialog = defineAsyncComponent(() => import('./LabDevicesDialog.vue'))
const BatchEditDialog = defineAsyncComponent(() => import('./BatchEditDialog.vue'))
import type { Lab } from '../api/labs'
import { TokenManager } from '../utils/auth'
import { getTeachers } from '../api/teachers'
import type { Teacher } from '../api/teachers'

// 用户权限
const currentUser = ref(TokenManager.getUser())

// 权限计算
const isAdmin = computed(() => {
  return currentUser.value?.roles?.some((role: any) => 
    role.name === '管理员' || role.name === '超级管理员' || currentUser.value?.is_superuser
  ) || false
})

const isTeacher = computed(() => {
  return currentUser.value?.roles?.some((role: any) => role.name === '教师') || false
})

const canManage = computed(() => {
  return isAdmin.value || isTeacher.value
})

const isMobile = ref(false)
const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

// 响应式数据
const loading = ref(false)
const labList = ref<Lab[]>([])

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
const editDialogVisible = ref(false)
const editDialogMode = ref<'view' | 'edit' | 'add'>('edit')
const devicesDialogVisible = ref(false)
const batchEditDialogVisible = ref(false)
const currentLab = ref<Lab | null>(null)

// 批量操作
const selectedLabs = ref<Lab[]>([])

// 获取实验室列表
const fetchLabs = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      search: searchForm.keyword || undefined,
    }

    const response = await getLabs(params)
    labList.value = response.results
    pagination.total = response.count
  } catch (error) {
    console.error('获取实验室列表失败:', error)
    ElMessage.error('获取实验室列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  fetchLabs()
}

// 重置
const handleReset = () => {
  searchForm.keyword = ''
  pagination.page = 1
  fetchLabs()
}

// 添加实验室
const handleAdd = () => {
  currentLab.value = null
  editDialogMode.value = 'add'
  editDialogVisible.value = true
}

// 统一操作处理函数
const handleAction = (command: string, lab: Lab) => {
  currentLab.value = lab

  switch (command) {
    case 'view':
      detailDialogVisible.value = true
      break
    case 'devices':
      handleViewDevices(lab)
      break
    case 'delete':
      handleDelete(lab)
      break
    case 'set_principal_teacher':
      handleOpenPrincipalDialog(lab)
      break
  }
}

const principalDialogVisible = ref(false)
const teacherOptions = ref<Teacher[]>([])
const teacherLoading = ref(false)
const principalSubmitting = ref(false)
const selectedTeacherId = ref<number | null>(null)

const fetchTeacherOptions = async (keyword: string) => {
  try {
    teacherLoading.value = true
    const res = await getTeachers({ page: 1, page_size: 50, search: keyword || undefined, status: 'normal' })
    teacherOptions.value = res.results
  } catch (error) {
    console.error('获取教师列表失败:', error)
  } finally {
    teacherLoading.value = false
  }
}

const handleOpenPrincipalDialog = async (lab: Lab) => {
  currentLab.value = lab
  selectedTeacherId.value = lab.principal_teacher_id ?? null
  principalDialogVisible.value = true
  await fetchTeacherOptions('')
}

const handleSubmitPrincipalTeacher = async () => {
  if (!currentLab.value) return
  if (!selectedTeacherId.value) {
    ElMessage.warning('请选择教师')
    return
  }

  try {
    principalSubmitting.value = true
    await setLabPrincipalTeacher(currentLab.value.lab_id, selectedTeacherId.value)
    ElMessage.success('负责老师更新成功')
    principalDialogVisible.value = false
    await fetchLabs()
  } catch (error) {
    console.error('更新负责老师失败:', error)
    ElMessage.error('更新负责老师失败')
  } finally {
    principalSubmitting.value = false
  }
}

// 查看实验室设备
const handleViewDevices = (lab: Lab | null) => {
  if (!lab || !lab.lab_id) {
    ElMessage.error('实验室信息不完整')
    return
  }
  currentLab.value = lab
  devicesDialogVisible.value = true
}

// 编辑实验室
const handleEditLab = (lab: Lab | null) => {
  currentLab.value = lab
  editDialogMode.value = 'edit'
  editDialogVisible.value = true
  detailDialogVisible.value = false
}

// 编辑成功回调
const handleEditSuccess = () => {
  editDialogVisible.value = false
  fetchLabs()
}

// 删除实验室
const handleDelete = async (lab: Lab) => {
  try {
    await ElMessageBox.confirm(`确定要删除实验室"${lab.name}"吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await deleteLab(lab.lab_id)
    ElMessage.success('删除成功')
    fetchLabs()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除实验室失败:', error)
      ElMessage.error('删除实验室失败')
    }
  }
}

// 选择变化处理
const handleSelectionChange = (selection: Lab[]) => {
  selectedLabs.value = selection
}

// 批量修改
const handleBatchEdit = () => {
  if (selectedLabs.value.length === 0) {
    ElMessage.warning('请先选择要修改的实验室')
    return
  }
  batchEditDialogVisible.value = true
}

// 批量删除
const handleBatchDelete = async () => {
  if (selectedLabs.value.length === 0) {
    ElMessage.warning('请先选择要删除的实验室')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedLabs.value.length} 个实验室吗？此操作不可恢复！`,
      '批量删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    // 执行批量删除
    const deletePromises = selectedLabs.value.map(lab => deleteLab(lab.lab_id))
    await Promise.all(deletePromises)

    ElMessage.success(`成功删除 ${selectedLabs.value.length} 个实验室`)
    selectedLabs.value = []
    await fetchLabs()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量删除失败:', error)
      ElMessage.error('批量删除失败')
    }
  }
}

// 批量修改成功回调
const handleBatchEditSuccess = () => {
  selectedLabs.value = []
  fetchLabs()
}

// 分页处理
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchLabs()
}

const handleCurrentChange = (page: number) => {
  pagination.page = page
  fetchLabs()
}

onMounted(() => {
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
  fetchLabs()
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})
</script>

<style scoped>
.lab-list {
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

.info-card {
  margin-bottom: 20px;
}

.student-search .search-bar {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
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

@media (max-width: 768px) {
  .search-bar,
  .student-search .search-bar {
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

  .pagination {
    margin-top: 14px;
  }
}
</style>
