<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import type { ContentType } from '@/types/ingest'

const props = defineProps<{ contentType: ContentType }>()
const emit = defineEmits<{ updateMetadata: [metadata: Record<string, unknown>] }>()

const taskName = ref('')
const selectedCourse = ref<number | null>(null)
const selectedProject = ref<number | null>(null)
const chapterName = ref('')
const questionBankName = ref('')

const contentTypeOptions: ContentType[] = ['课程介绍', '文档片段', '项目资料', '题目']

const showChapterName = computed(() =>
  props.contentType === '课程介绍' || props.contentType === '文档片段',
)
const showQuestionBank = computed(() => props.contentType === '题目')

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
  <el-form label-width="100px">
    <el-form-item label="任务名称" required>
      <el-input v-model="taskName" placeholder="输入任务名称" />
    </el-form-item>
    <el-form-item label="内容类型" required>
      <el-select :model-value="contentType" disabled>
        <el-option v-for="t in contentTypeOptions" :key="t" :label="t" :value="t" />
      </el-select>
    </el-form-item>
    <el-form-item label="关联课程">
      <el-select
        v-model="selectedCourse"
        filterable
        remote
        clearable
        placeholder="搜索课程..."
        :remote-method="() => {}"
      />
    </el-form-item>
    <el-form-item label="关联项目">
      <el-select
        v-model="selectedProject"
        filterable
        remote
        clearable
        placeholder="搜索项目..."
        :remote-method="() => {}"
      />
    </el-form-item>
    <el-form-item v-if="showChapterName" label="章节名称">
      <el-input v-model="chapterName" placeholder="输入章节名称" />
    </el-form-item>
    <el-form-item v-if="showQuestionBank" label="题库名称">
      <el-input v-model="questionBankName" placeholder="输入题库名称" />
    </el-form-item>
  </el-form>
</template>
