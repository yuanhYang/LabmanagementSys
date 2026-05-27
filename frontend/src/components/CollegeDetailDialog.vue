<template>
  <el-dialog :model-value="visible" :title="dialogTitle" width="800px" @close="handleClose">
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="8" animated />
    </div>

    <div v-else-if="college" class="college-detail">
      <!-- 基本信息 -->
      <el-card class="info-card">
        <template #header>
          <div class="card-header">
            <span>基本信息</span>
            <div class="header-actions" v-if="!isEditMode && isAdmin">
              <el-button type="primary" size="small" @click="handleEdit">
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
              <el-button type="success" size="small" @click="openBulkImport">
                批量导入成员
              </el-button>
            </div>
          </div>
        </template>

        <div v-if="!isEditMode">
          <el-descriptions :column="isMobile ? 1 : 2" border>
            <el-descriptions-item label="学院ID">
              {{ college.college_id }}
            </el-descriptions-item>
            <el-descriptions-item label="学院名称">
              {{ college.name }}
            </el-descriptions-item>
            <el-descriptions-item label="学院描述" :span="2">
              {{ college.description || '无' }}
            </el-descriptions-item>
            <el-descriptions-item label="院长">
              {{ college.dean || '未设置' }}
            </el-descriptions-item>
            <el-descriptions-item label="联系电话">
              {{ college.contact_phone || '未设置' }}
            </el-descriptions-item>
            <el-descriptions-item label="联系邮箱">
              {{ college.contact_email || '未设置' }}
            </el-descriptions-item>
            <el-descriptions-item label="学院地址">
              {{ college.address || '未设置' }}
            </el-descriptions-item>
            <el-descriptions-item label="创建时间">
              {{ formatDateTime(college.created_at) }}
            </el-descriptions-item>
            <el-descriptions-item label="更新时间">
              {{ formatDateTime(college.updated_at) }}
            </el-descriptions-item>
          </el-descriptions>
        </div>

        <!-- 编辑表单 -->
        <el-form
          v-else
          ref="formRef"
          :model="form"
          :rules="rules"
          :label-width="isMobile ? 'auto' : '120px'"
          :label-position="isMobile ? 'top' : 'right'"
          size="large"
        >
          <el-form-item label="学院ID" prop="college_id">
            <el-input v-model="form.college_id" placeholder="请输入学院ID" disabled />
          </el-form-item>

          <el-form-item label="学院名称" prop="name">
            <el-input v-model="form.name" placeholder="请输入学院名称" />
          </el-form-item>

          <el-form-item label="学院描述" prop="description">
            <el-input
              v-model="form.description"
              type="textarea"
              :rows="3"
              placeholder="请输入学院描述"
              size="default"
            />
          </el-form-item>

          <el-form-item label="院长" prop="dean">
            <el-input v-model="form.dean" placeholder="请输入院长姓名" />
          </el-form-item>

          <el-form-item label="联系电话" prop="contact_phone">
            <el-input v-model="form.contact_phone" placeholder="请输入联系电话" />
          </el-form-item>

          <el-form-item label="联系邮箱" prop="contact_email">
            <el-input v-model="form.contact_email" placeholder="请输入联系邮箱" />
          </el-form-item>

          <el-form-item label="学院地址" prop="address">
            <el-input
              v-model="form.address"
              type="textarea"
              :rows="2"
              placeholder="请输入学院地址"
              size="default"
            />
          </el-form-item>
        </el-form>
      </el-card>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button v-if="isEditMode" @click="handleCancel">取消</el-button>
        <el-button v-if="isEditMode" type="primary" @click="handleSave" :loading="submitting">
          保存
        </el-button>
      </div>
    </template>
  </el-dialog>

  <!-- 批量导入成员弹窗 -->
  <el-dialog v-model="bulkImportVisible" title="批量导入成员到该学院" width="720px">
    <el-form
      :model="bulkForm"
      :label-width="isMobile ? 'auto' : '120px'"
      :label-position="isMobile ? 'top' : 'right'"
      size="large"
    >
      <el-form-item label="导入类型">
        <el-radio-group v-model="bulkForm.entity_type">
          <el-radio label="student">学生（学号）</el-radio>
          <el-radio label="teacher">教师（工号）</el-radio>
        </el-radio-group>
      </el-form-item>
      <el-form-item label="学号/工号列表">
        <el-input
          v-model="bulkForm.identifiers"
          type="textarea"
          :rows="10"
          placeholder="支持换行/逗号/空格分隔，例如：\n20240001\n20240002\n20240003"
          size="default"
        />
      </el-form-item>
    </el-form>

    <div v-if="bulkResult" class="bulk-result">
      <el-alert
        type="success"
        :closable="false"
        :title="`导入完成：成功 ${bulkResult.success_count}/${bulkResult.input_count}，未找到 ${bulkResult.missing_count}`"
        show-icon
      />
      <el-collapse v-if="bulkResult.missing_count > 0" style="margin-top: 12px">
        <el-collapse-item title="未找到的编号（最多显示200条）">
          <div class="missing-list">
            {{ bulkResult.missing.join('、') }}
          </div>
        </el-collapse-item>
      </el-collapse>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="bulkImportVisible = false">关闭</el-button>
        <el-button type="primary" :loading="bulkSubmitting" @click="submitBulkImport">
          开始导入
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Edit } from '@element-plus/icons-vue'
import { bulkAssignCollegeMembers, updateCollege, type College, type CollegeBulkAssignResponse } from '../api/colleges'
import { getCurrentUser } from '../api/auth'
import type { User } from '../api/auth'

interface Props {
  visible: boolean
  college: College | null
  mode: 'view' | 'edit' | 'add'
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'success'): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const loading = ref(false)
const submitting = ref(false)
const isEditMode = ref(false)
const currentUser = ref<User | null>(null)
const formRef = ref()

// 批量导入
const bulkImportVisible = ref(false)
const bulkSubmitting = ref(false)
const bulkResult = ref<CollegeBulkAssignResponse | null>(null)
const bulkForm = reactive({
  entity_type: 'student' as 'student' | 'teacher',
  identifiers: '',
})

const isMobile = ref(false)
const checkScreenSize = () => {
  isMobile.value = window.innerWidth < 768
}

// 计算属性：是否为管理员
const isAdmin = computed(() => {
  if (!currentUser.value) return false
  return (
    currentUser.value.is_superuser ||
    currentUser.value.roles.some(role => ['管理员', '超级管理员', 'admin'].includes(role.name))
  )
})

// 计算属性
const dialogTitle = computed(() => {
  if (isEditMode.value) {
    return '编辑学院'
  }
  return '学院详情'
})

// 表单数据
const form = reactive({
  college_id: '',
  name: '',
  description: '',
  dean: '',
  contact_phone: '',
  contact_email: '',
  address: '',
})

// 表单验证规则
const rules = {
  name: [{ required: true, message: '请输入学院名称', trigger: 'blur' }],
  contact_email: [{ type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }],
}

// 监听对话框显示
watch(
  () => props.visible,
  visible => {
    if (visible && props.college) {
      isEditMode.value = false
      loadCollegeData()
    }
  }
)

// 监听模式变化
watch(
  () => props.mode,
  newMode => {
    if (newMode === 'add') {
      isEditMode.value = true
    } else {
      isEditMode.value = false
    }
  }
)

// 加载学院数据
const loadCollegeData = () => {
  if (props.college) {
    form.college_id = props.college.college_id
    form.name = props.college.name
    form.description = props.college.description || ''
    form.dean = props.college.dean || ''
    form.contact_phone = props.college.contact_phone || ''
    form.contact_email = props.college.contact_email || ''
    form.address = props.college.address || ''
  }
}

// 获取当前用户信息
const fetchCurrentUser = async () => {
  try {
    currentUser.value = await getCurrentUser()
  } catch (error) {
    console.error('获取用户信息失败:', error)
  }
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  isEditMode.value = false
}

const openBulkImport = () => {
  if (!props.college) return
  bulkResult.value = null
  bulkForm.entity_type = 'student'
  bulkForm.identifiers = ''
  bulkImportVisible.value = true
}

// 编辑
const handleEdit = () => {
  isEditMode.value = true
}

// 取消编辑
const handleCancel = () => {
  isEditMode.value = false
  loadCollegeData() // 重新加载原始数据
}

// 保存
const handleSave = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
    submitting.value = true

    if (props.college) {
      await updateCollege(props.college.college_id, form)
      ElMessage.success('学院信息更新成功')
    }

    isEditMode.value = false
    emit('success')
  } catch (error) {
    console.error('保存失败:', error)
    ElMessage.error('保存失败')
  } finally {
    submitting.value = false
  }
}

const submitBulkImport = async () => {
  if (!props.college) return
  if (!bulkForm.identifiers || !bulkForm.identifiers.trim()) {
    ElMessage.error('请输入要导入的学号/工号列表')
    return
  }

  bulkSubmitting.value = true
  try {
    const res = await bulkAssignCollegeMembers(props.college.college_id, {
      entity_type: bulkForm.entity_type,
      identifiers: bulkForm.identifiers,
    })
    bulkResult.value = res
    ElMessage.success(`导入完成：成功 ${res.success_count}/${res.input_count}`)
    emit('success')
  } catch (error) {
    console.error('批量导入失败:', error)
    ElMessage.error((error as any)?.response?.data?.error || '批量导入失败')
  } finally {
    bulkSubmitting.value = false
  }
}

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

// 初始化
fetchCurrentUser()

onMounted(() => {
  checkScreenSize()
  window.addEventListener('resize', checkScreenSize)
})

onUnmounted(() => {
  window.removeEventListener('resize', checkScreenSize)
})
</script>

<style scoped>
.loading-container {
  padding: 20px;
}

.college-detail {
  max-height: 70vh;
  overflow-y: auto;
}

.info-card {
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
  align-items: center;
}

@media (max-width: 768px) {
  .card-header {
    flex-wrap: wrap;
    gap: 8px;
  }

  .header-actions {
    width: 100%;
    flex-direction: column;
    align-items: stretch;
  }

  .header-actions .el-button {
    width: 100%;
    justify-content: center;
  }
}

.bulk-result {
  margin-top: 12px;
}

.missing-list {
  white-space: pre-wrap;
  word-break: break-all;
}

.dialog-footer {
  text-align: right;
}
</style>
