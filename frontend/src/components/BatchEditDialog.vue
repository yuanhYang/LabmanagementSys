<template>
  <el-dialog :model-value="visible" title="批量修改" width="600px" @close="handleClose">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="120px" size="large">
      <el-form-item label="选择类型" prop="type">
        <el-select
          v-model="form.type"
          placeholder="选择要修改的类型"
          style="width: 100%"
          @change="handleTypeChange"
        >
          <el-option label="学生" value="student" />
          <el-option label="教师" value="teacher" />
          <el-option label="实验室" value="lab" />
        </el-select>
      </el-form-item>

      <el-form-item label="选择项目" prop="items">
        <el-select
          v-model="form.items"
          placeholder="请选择要修改的项目"
          multiple
          style="width: 100%"
          :loading="loadingItems"
        >
          <el-option
            v-for="item in availableItems"
            :key="item.id"
            :label="item.name"
            :value="item.id"
          />
        </el-select>
      </el-form-item>

      <el-form-item label="修改字段" prop="field">
        <el-select
          v-model="form.field"
          placeholder="选择要修改的字段"
          style="width: 100%"
          @change="handleFieldChange"
        >
          <el-option
            v-for="field in availableFields"
            :key="field.value"
            :label="field.label"
            :value="field.value"
          />
        </el-select>
      </el-form-item>

      <el-form-item :label="fieldLabel" prop="value">
        <el-input
          v-if="form.field === 'college'"
          v-model="form.value"
          placeholder="请输入学院ID，格式：1: 计算机学院"
        />
        <el-input
          v-else-if="form.field === 'status'"
          v-model="form.value"
          placeholder="请输入新的状态"
        />
        <el-input
          v-else-if="form.field === 'class_no'"
          v-model="form.value"
          placeholder="请输入新的班级"
        />
        <el-input
          v-else-if="form.field === 'department'"
          v-model="form.value"
          placeholder="请输入新的部门"
        />
        <el-input v-else v-model="form.value" placeholder="请输入新值" />
        <div v-if="form.field === 'college'" class="field-tip">
          <el-alert title="学院ID格式说明" type="info" :closable="false" show-icon>
            <p>
              请输入学院ID，格式为：
              <code>1: 计算机学院</code>
            </p>
            <p>其中数字为学院ID，冒号后为学院名称</p>
          </el-alert>
        </div>
      </el-form-item>
    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">确认修改</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { getStudents } from '../api/students'
import { getTeachers } from '../api/teachers'
import { getLabs } from '../api/labs'
import { updateStudent } from '../api/students'
import { updateTeacher } from '../api/teachers'
import { updateLab } from '../api/labs'

interface Props {
  visible: boolean
  selectedItems?: any[]
  type?: 'student' | 'teacher' | 'lab'
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'success'): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const formRef = ref()
const submitting = ref(false)
const loadingItems = ref(false)
const availableItems = ref<any[]>([])

// 表单数据
const form = reactive({
  type: '',
  items: [] as number[],
  field: '',
  value: '',
})

// 表单验证规则
const rules = {
  type: [{ required: true, message: '请选择类型', trigger: 'change' }],
  items: [{ required: true, message: '请选择要修改的项目', trigger: 'change' }],
  field: [{ required: true, message: '请选择要修改的字段', trigger: 'change' }],
  value: [{ required: true, message: '请输入新值', trigger: 'blur' }],
}

// 可用的字段配置
const fieldConfigs = {
  student: [
    { label: '所属学院', value: 'college' },
    { label: '班级', value: 'class_no' },
    { label: '状态', value: 'status' },
  ],
  teacher: [
    { label: '所属学院', value: 'college' },
    { label: '部门', value: 'department' },
    { label: '状态', value: 'status' },
  ],
  lab: [
    { label: '所属学院', value: 'college' },
    { label: '状态', value: 'status' },
  ],
}

// 计算属性
const availableFields = computed(() => {
  return fieldConfigs[form.type as keyof typeof fieldConfigs] || []
})

const fieldLabel = computed(() => {
  const field = availableFields.value.find(f => f.value === form.field)
  return field ? field.label : '新值'
})

// 监听类型变化
const handleTypeChange = async () => {
  form.items = []
  form.field = ''
  form.value = ''
  if (!props.selectedItems || props.selectedItems.length === 0) {
    await fetchItems()
  } else {
    // 使用传入的选中项目
    availableItems.value = props.selectedItems.map((item: any) => ({
      id: item.id,
      name: item.name || `${item.student_id || item.teacher_id || item.name}`,
    }))
    form.items = props.selectedItems.map((item: any) => item.id)
  }
}

// 监听字段变化
const handleFieldChange = () => {
  form.value = ''
}

// 监听对话框显示和props变化
watch(
  () => props.visible,
  visible => {
    if (visible) {
      // 根据传入的类型设置表单类型
      if (props.type) {
        form.type = props.type
        handleTypeChange()
      }
    }
  }
)

// 监听选中项目变化
watch(
  () => props.selectedItems,
  newItems => {
    if (newItems && newItems.length > 0 && props.visible) {
      availableItems.value = newItems.map((item: any) => ({
        id: item.id,
        name: item.name || `${item.student_id || item.teacher_id || item.name}`,
      }))
      form.items = newItems.map((item: any) => item.id)
    }
  },
  { deep: true }
)

// 获取项目列表
const fetchItems = async () => {
  if (!form.type) return

  loadingItems.value = true
  try {
    switch (form.type) {
      case 'student': {
        const studentsResponse = await getStudents({ page: 1, page_size: 1000 })
        availableItems.value = studentsResponse.results.map((s: any) => ({
          id: s.id,
          name: `${s.name} (${s.student_id})`,
        }))
        break
      }
      case 'teacher': {
        const teachersResponse = await getTeachers({ page: 1, page_size: 1000 })
        availableItems.value = teachersResponse.results.map((t: any) => ({
          id: t.id,
          name: `${t.name} (${t.teacher_id})`,
        }))
        break
      }
      case 'lab': {
        const labsResponse = await getLabs({ page: 1, page_size: 1000 })
        availableItems.value = labsResponse.results.map((l: any) => ({
          id: l.id,
          name: l.name,
        }))
        break
      }
    }
  } catch (error) {
    console.error('获取项目列表失败:', error)
    ElMessage.error('获取项目列表失败')
  } finally {
    loadingItems.value = false
  }
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  resetForm()
}

// 重置表单
const resetForm = () => {
  form.type = ''
  form.items = []
  form.field = ''
  form.value = ''
  availableItems.value = []
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
    submitting.value = true

    const updatePromises = form.items.map(async itemId => {
      const updateData = { [form.field]: form.value }

      switch (form.type) {
        case 'student':
          return updateStudent(itemId, updateData)
        case 'teacher':
          return updateTeacher(itemId, updateData)
        case 'lab':
          return updateLab(itemId, updateData)
        default:
          throw new Error('未知的类型')
      }
    })

    await Promise.all(updatePromises)

    ElMessage.success(
      `成功修改 ${form.items.length} 个${getTypeName(form.type)}的${fieldLabel.value}`
    )
    emit('success')
    handleClose()
  } catch (error) {
    console.error('批量修改失败:', error)
    ElMessage.error('批量修改失败')
  } finally {
    submitting.value = false
  }
}

// 获取类型名称
const getTypeName = (type: string) => {
  const typeNames = {
    student: '学生',
    teacher: '教师',
    lab: '实验室',
  }
  return typeNames[type as keyof typeof typeNames] || type
}
</script>

<style scoped>
.dialog-footer {
  text-align: right;
}

.field-tip {
  margin-top: 8px;
}

.field-tip code {
  background-color: #f5f5f5;
  padding: 2px 4px;
  border-radius: 3px;
  font-family: 'Courier New', monospace;
}
</style>
