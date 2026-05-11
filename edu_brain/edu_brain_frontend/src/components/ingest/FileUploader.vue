<script setup lang="ts">
import { ref } from 'vue'
import { validateFileFormat, validateFileSize, validateFileCount } from '@/composables/useUpload'
import { formatFileSize } from '@/utils/format'
import { ElMessage } from 'element-plus'

const props = defineProps<{ files: File[] }>()
const emit = defineEmits<{ 'update:files': [files: File[]]; upload: [] }>()

const dragOver = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)

function onDragEnter(e: DragEvent) { e.preventDefault(); dragOver.value = true }
function onDragOver(e: DragEvent) { e.preventDefault() }
function onDragLeave() { dragOver.value = false }

function onDrop(e: DragEvent) {
  e.preventDefault()
  dragOver.value = false
  if (e.dataTransfer?.files) {
    processFiles(Array.from(e.dataTransfer.files))
  }
}

function onClick() { fileInput.value?.click() }

function onFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  if (input.files) {
    processFiles(Array.from(input.files))
    input.value = ''
  }
}

function processFiles(newFiles: File[]) {
  const validFiles: File[] = []

  for (const f of newFiles) {
    if (!validateFileFormat(f)) { ElMessage.warning(`${f.name}: 不支持的格式`); continue }
    if (!validateFileSize(f)) { ElMessage.warning(`${f.name}: 超过 50MB`); continue }
    if (!validateFileCount(props.files.length + validFiles.length + 1)) {
      ElMessage.warning('最多上传 20 个文件')
      break
    }
    validFiles.push(f)
  }

  if (validFiles.length) {
    emit('update:files', [...props.files, ...validFiles])
  }
}

function remove(index: number) {
  const updated = [...props.files]
  updated.splice(index, 1)
  emit('update:files', updated)
}
</script>

<template>
  <div
    class="file-uploader"
    :class="{ 'drag-over': dragOver }"
    @dragenter="onDragEnter"
    @dragover="onDragOver"
    @dragleave="onDragLeave"
    @drop="onDrop"
    @click="onClick"
  >
    <el-icon :size="40"><UploadFilled /></el-icon>
    <p>拖拽文件到此处，或点击选择</p>
    <p class="upload-hint">支持 PDF, Word, PPT, MD, TXT, HTML, 图片 | 单文件 ≤ 50MB，单次 ≤ 20 个</p>
    <input ref="fileInput" type="file" multiple hidden @change="onFileChange" />
  </div>

  <div v-if="files.length" class="file-list">
    <div v-for="(f, i) in files" :key="i" class="file-item">
      <el-icon><Document /></el-icon>
      <span class="file-name">{{ f.name }}</span>
      <span class="file-size">{{ formatFileSize(f.size) }}</span>
      <el-button text type="danger" size="small" @click.stop="remove(i)">移除</el-button>
    </div>
  </div>
</template>

<style scoped>
.file-uploader {
  border: 2px dashed #dcdfe6;
  border-radius: 8px;
  padding: 40px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
  color: #909399;
}
.file-uploader.drag-over {
  border-color: #409eff;
  background: rgba(64, 158, 255, 0.05);
}
.upload-hint { font-size: 12px; margin-top: 8px; }
.file-list { margin-top: 12px; }
.file-item {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 12px; background: #f5f7fa; border-radius: 6px; margin-bottom: 6px;
}
.file-name { flex: 1; font-size: 13px; }
.file-size { font-size: 12px; color: #909399; }
</style>
