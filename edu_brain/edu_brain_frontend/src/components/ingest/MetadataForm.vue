<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import type { ContentType } from '@/types/ingest'
import { CONTENT_TYPE_LABELS } from '@/types/ingest'
import { searchCourses } from '@/api/query'

const props = defineProps<{ contentType: ContentType }>()
const emit = defineEmits<{ updateMetadata: [metadata: Record<string, unknown>] }>()

const taskName = ref('')
const selectedCourse = ref<number | null>(null)
const selectedProject = ref<number | null>(null)
const chapterName = ref('')
const questionBankName = ref('')

const courseOptions = ref<Array<{ label: string; value: number }>>([])
const projectOptions = ref<Array<{ label: string; value: number }>>([])
const courseLoading = ref(false)
const projectLoading = ref(false)

const contentTypeOptions: ContentType[] = ['course_intro', 'doc_fragment', 'project_material', 'question']

const showChapterName = computed(() =>
  props.contentType === 'course_intro' || props.contentType === 'doc_fragment',
)
const showQuestionBank = computed(() => props.contentType === 'question')

async function remoteSearchCourse(query: string) {
  if (!query) {
    courseOptions.value = []
    return
  }
  courseLoading.value = true
  try {
    const res = await searchCourses({ query, top_k: 20 })
    courseOptions.value = (res.items || []).map((c: any) => ({
      label: c.name || c.course_name || String(c.id),
      value: c.id,
    }))
  } catch {
    courseOptions.value = []
  } finally {
    courseLoading.value = false
  }
}

async function remoteSearchProject(query: string) {
  if (!query) {
    projectOptions.value = []
    return
  }
  projectLoading.value = true
  try {
    const res = await searchCourses({ query, top_k: 20 })
    projectOptions.value = (res.items || []).map((c: any) => ({
      label: c.name || c.course_name || String(c.id),
      value: c.id,
    }))
  } catch {
    projectOptions.value = []
  } finally {
    projectLoading.value = false
  }
}

function emitMetadata() {
  emit('updateMetadata', {
    task_name: taskName.value,
    content_type: props.contentType,
    course_id: selectedCourse.value,
    project_id: selectedProject.value,
    chapter_name: chapterName.value,
    question_bank_name: questionBankName.value,
  })
}

watch([taskName, selectedCourse, selectedProject, chapterName, questionBankName], emitMetadata)
</script>

<template>
  <el-form label-width="100px" class="metadata-form">
    <el-form-item label="任务名称" required>
      <el-input v-model="taskName" placeholder="输入任务名称" />
    </el-form-item>
    <el-form-item label="内容类型" required>
      <el-select :model-value="contentType" disabled>
        <el-option v-for="t in contentTypeOptions" :key="t" :label="CONTENT_TYPE_LABELS[t]" :value="t" />
      </el-select>
    </el-form-item>
    <el-form-item label="关联课程">
      <el-select
        v-model="selectedCourse"
        filterable
        remote
        clearable
        placeholder="搜索课程..."
        :remote-method="remoteSearchCourse"
        :loading="courseLoading"
        class="full-width"
      >
        <el-option
          v-for="opt in courseOptions"
          :key="opt.value"
          :label="opt.label"
          :value="opt.value"
        />
      </el-select>
    </el-form-item>
    <el-form-item label="关联项目">
      <el-select
        v-model="selectedProject"
        filterable
        remote
        clearable
        placeholder="搜索项目..."
        :remote-method="remoteSearchProject"
        :loading="projectLoading"
        class="full-width"
      >
        <el-option
          v-for="opt in projectOptions"
          :key="opt.value"
          :label="opt.label"
          :value="opt.value"
        />
      </el-select>
    </el-form-item>
    <el-form-item v-if="showChapterName" label="章节名称">
      <el-input v-model="chapterName" placeholder="输入章节名称" />
    </el-form-item>
    <el-form-item v-if="showQuestionBank" label="题库名称">
      <el-input v-model="questionBankName" placeholder="输入题库名称" />
    </el-form-item>
  </el-form>
</template>

<style scoped>
.metadata-form :deep(.el-form-item__label) {
  font-weight: 500;
  color: #1a202c;
}

.metadata-form :deep(.el-input__wrapper) {
  border-radius: 8px;
  box-shadow: 0 0 0 1px #e2e8f0;
}

.metadata-form :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px #b3c8e0;
}

.metadata-form :deep(.el-select) {
  width: 100%;
}

.metadata-form :deep(.el-select .el-input__wrapper) {
  border-radius: 8px;
}
</style>
