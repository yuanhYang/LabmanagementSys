<template>
  <el-dialog :model-value="visible" :title="dialogTitle" width="600px" @close="handleClose">
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="120px"
      size="large"
      :disabled="mode === 'view'"
    >
      <el-form-item label="实验室名称" prop="name">
        <el-input v-model="form.name" placeholder="请输入实验室名称" />
      </el-form-item>

      <el-form-item label="位置" prop="location">
        <el-input v-model="form.location" placeholder="请输入实验室位置" />
      </el-form-item>

      <el-form-item label="负责人" prop="principal">
        <el-input v-model="form.principal" placeholder="请输入负责人姓名" />
      </el-form-item>

      <el-form-item label="所属学院" prop="college">
        <el-select v-model="form.college" placeholder="请选择所属学院" style="width: 100%">
          <el-option
            v-for="(college, index) in colleges"
            :key="college.college_id"
            :label="`${index + 1}: ${college.name}`"
            :value="college.college_id"
          />
        </el-select>
      </el-form-item>

      <el-form-item label="描述">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="3"
          placeholder="请输入实验室描述"
          size="default"
        />
      </el-form-item>
    </el-form>

    <!-- 实验室详情信息 -->
    <div v-if="mode === 'view' && lab" class="lab-info">
      <el-divider content-position="left">实验室详情</el-divider>

      <el-descriptions :column="2" border>
        <el-descriptions-item label="实验室ID">
          {{ lab.lab_id }}
        </el-descriptions-item>
        <el-descriptions-item label="实验室名称">
          {{ lab.name }}
        </el-descriptions-item>
        <el-descriptions-item label="位置">
          {{ lab.location }}
        </el-descriptions-item>
        <el-descriptions-item label="负责人">
          {{ lab.principal || '未设置' }}
        </el-descriptions-item>
        <el-descriptions-item label="所属学院">
          {{ lab.college_name || '未分配' }}
        </el-descriptions-item>
        <el-descriptions-item label="设备总数">
          {{ lab.device_count }}
        </el-descriptions-item>
        <el-descriptions-item label="可用设备">
          <el-tag type="success">{{ lab.available_devices }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="已借出设备">
          <el-tag type="warning">{{ lab.borrowed_devices }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="维护中设备">
          <el-tag type="info">{{ lab.maintenance_devices }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ formatDateTime(lab.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ formatDateTime(lab.updated_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="描述" :span="2">
          {{ lab.description || '无' }}
        </el-descriptions-item>
      </el-descriptions>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button v-if="mode === 'view'" type="primary" @click="handleEdit">编辑</el-button>
        <el-button
          v-if="mode !== 'view'"
          type="primary"
          @click="handleSubmit"
          :loading="submitting"
        >
          {{ mode === 'add' ? '添加' : '保存' }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { createLab, updateLab } from '../api/labs'
import { getColleges } from '../api/colleges'
import type { Lab } from '../api/labs'
import type { College } from '../api/colleges'

interface Props {
  visible: boolean
  lab: Lab | null
  mode: 'view' | 'edit' | 'add'
}

interface Emits {
  (e: 'update:visible', value: boolean): void
  (e: 'success'): void
  (e: 'edit'): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emits>()

// 响应式数据
const formRef = ref()
const submitting = ref(false)
const colleges = ref<College[]>([])

// 表单数据
const form = reactive({
  name: '',
  location: '',
  principal: '',
  college: null as number | null,
  description: '',
})

// 表单验证规则
const rules = {
  name: [{ required: true, message: '请输入实验室名称', trigger: 'blur' }],
  location: [{ required: true, message: '请输入实验室位置', trigger: 'blur' }],
  principal: [{ required: true, message: '请输入负责人姓名', trigger: 'blur' }],
  college: [{ required: true, message: '请选择所属学院', trigger: 'change' }],
}

// 计算属性
const dialogTitle = computed(() => {
  const titles = {
    view: '查看实验室',
    edit: '编辑实验室',
    add: '添加实验室',
  }
  return titles[props.mode]
})

// 监听实验室变化，更新表单
watch(
  () => props.lab,
  newLab => {
    if (newLab && (props.mode === 'edit' || props.mode === 'view')) {
      form.name = newLab.name
      form.location = newLab.location
      form.principal = newLab.principal || ''
      form.college = newLab.college || (null as number | null)
      form.description = newLab.description || ''
    } else if (props.mode === 'add') {
      resetForm()
    }
  },
  { immediate: true }
)

// 监听对话框显示，获取学院列表
watch(
  () => props.visible,
  visible => {
    if (visible) {
      fetchColleges()
    }
  }
)

// 重置表单
const resetForm = () => {
  form.name = ''
  form.location = ''
  form.principal = ''
  form.college = null as number | null
  form.description = ''
}

// 关闭对话框
const handleClose = () => {
  emit('update:visible', false)
  resetForm()
}

// 编辑按钮处理
const handleEdit = () => {
  emit('edit')
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
    submitting.value = true

    const formData = {
      name: form.name,
      location: form.location,
      principal: form.principal,
      college: form.college!,
      description: form.description,
    }

    if (props.mode === 'add') {
      await createLab(formData)
      ElMessage.success('实验室添加成功')
    } else if (props.mode === 'edit' && props.lab) {
      await updateLab(props.lab.lab_id, formData)
      ElMessage.success('实验室信息更新成功')
    }

    emit('success')
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error('操作失败')
  } finally {
    submitting.value = false
  }
}

// 获取学院数据
const fetchColleges = async () => {
  try {
    const response = await getColleges()
    colleges.value = response.results
  } catch (error) {
    console.error('获取学院列表失败:', error)
  }
}

// 格式化日期时间
const formatDateTime = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

onMounted(() => {
  // 只有在对话框显示时才获取学院列表
  // 这里不直接调用，而是在对话框显示时调用
})
</script>

<style scoped>
.lab-info {
  margin-top: 20px;
}

.dialog-footer {
  text-align: right;
}
</style>
