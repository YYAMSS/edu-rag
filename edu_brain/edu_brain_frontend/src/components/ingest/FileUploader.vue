<script setup lang="ts">
import { ref } from 'vue'
import { validateFileFormat, validateFileSize, validateFileCount } from '@/composables/useUpload'
import { formatFileSize } from '@/utils/format'
import { ElMessage } from 'element-plus'
import { UploadFilled, Document, Close } from '@element-plus/icons-vue'

const props = defineProps<{ files: File[]; uploading?: boolean; uploadProgress?: number }>()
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
    if (!validateFileSize(f)) { ElMessage.warning(`${f.name}: 超过 50MB 限制`); continue }
    if (!validateFileCount(props.files.length + validFiles.length + 1)) {
      ElMessage.warning('单次最多上传 20 个文件')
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
    :class="{ 'is-dragover': dragOver, 'is-uploading': uploading }"
    @dragenter="onDragEnter"
    @dragover="onDragOver"
    @dragleave="onDragLeave"
    @drop="onDrop"
    @click="uploading ? undefined : onClick()"
  >
    <!-- 上传进度叠加层 -->
    <template v-if="uploading">
      <div class="upload-progress-overlay">
        <div class="progress-icon">
          <el-icon :size="32"><UploadFilled /></el-icon>
        </div>
        <p class="progress-title">正在上传文件到服务器...</p>
        <div class="progress-bar-wrap">
          <div class="progress-bar-fill" :style="{ width: (uploadProgress || 0) + '%' }"></div>
        </div>
        <p class="progress-pct">{{ uploadProgress || 0 }}%</p>
        <p class="progress-files">共 {{ files.length }} 个文件</p>
      </div>
    </template>
    <!-- 空闲时显示拖拽区 -->
    <template v-else>
      <div class="upload-icon">
        <el-icon :size="40"><UploadFilled /></el-icon>
      </div>
      <p class="upload-title">拖拽文件到此处，或点击选择</p>
      <p class="upload-hint">支持 PDF、Word、PPT、Markdown、TXT、HTML、图片、ZIP</p>
      <p class="upload-limit">单文件 ≤ 50MB · 单次最多 20 个文件</p>
    </template>
    <input ref="fileInput" type="file" multiple hidden @change="onFileChange" />
  </div>

  <div v-if="files.length" class="file-list">
    <div class="file-list-header">
      <span>已选文件 ({{ files.length }})</span>
      <span class="file-total-size">{{ formatFileSize(files.reduce((s, f) => s + f.size, 0)) }}</span>
    </div>
    <div v-for="(f, i) in files" :key="i" class="file-item">
      <el-icon :size="17"><Document /></el-icon>
      <span class="file-name">{{ f.name }}</span>
      <span class="file-size">{{ formatFileSize(f.size) }}</span>
      <el-button
        :icon="Close"
        text
        size="small"
        class="file-remove"
        @click.stop="remove(i)"
      />
    </div>
  </div>
</template>

<style scoped>
.file-uploader {
  border: 2px dashed #c7d2fe;
  border-radius: 16px;
  padding: 42px 24px;
  text-align: center;
  cursor: pointer;
  transition: all 250ms ease;
  background: #faf9ff;
}

.file-uploader:hover {
  border-color: #818cf8;
  background: #f5f3ff;
}

.file-uploader.is-dragover {
  border-color: #6366f1;
  background: rgba(99, 102, 241, 0.04);
  transform: scale(1.01);
}

.upload-icon {
  color: #a5b4fc;
  margin-bottom: 14px;
  transition: color 250ms ease;
}

.file-uploader.is-uploading {
  cursor: default;
  border-color: #818cf8;
  background: #f5f3ff;
}

.file-uploader:hover .upload-icon,
.file-uploader.is-dragover .upload-icon {
  color: #6366f1;
}

/* Upload Progress Overlay */
.upload-progress-overlay {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

.progress-icon {
  color: #6366f1;
  animation: pulse 1.5s ease-in-out infinite;
  margin-bottom: 2px;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.6; transform: scale(1.08); }
}

.progress-title {
  font-size: 15px;
  font-weight: 600;
  color: #1e1b4b;
}

.progress-bar-wrap {
  width: 260px;
  height: 8px;
  background: #e0e7ff;
  border-radius: 12px;
  overflow: hidden;
}

.progress-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #6366f1, #818cf8);
  border-radius: 12px;
  transition: width 0.3s ease;
}

.progress-pct {
  font-size: 28px;
  font-weight: 800;
  background: linear-gradient(135deg, #6366f1, #4f46e5);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.progress-files {
  font-size: 12px;
  color: #a5b4c3;
  margin-top: -2px;
}

.upload-title {
  font-size: 15px;
  font-weight: 600;
  color: #1e1b4b;
  margin-bottom: 6px;
}

.upload-hint {
  font-size: 13px;
  color: #64748b;
  margin-bottom: 2px;
}

.upload-limit {
  font-size: 12px;
  color: #a5b4c3;
}

/* --- File List --- */
.file-list {
  margin-top: 14px;
  background: #ffffff;
  border: 1px solid #e0e7ff;
  border-radius: 14px;
  overflow: hidden;
}

.file-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  font-size: 13px;
  font-weight: 600;
  color: #1e1b4b;
  background: #f5f3ff;
  border-bottom: 1px solid #ede9fe;
}

.file-total-size {
  font-weight: 400;
  color: #64748b;
  font-size: 12px;
}

.file-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  color: #64748b;
  transition: background 150ms ease;
}

.file-item:hover {
  background: #faf9ff;
}

.file-item + .file-item {
  border-top: 1px solid #f5f3ff;
}

.file-name {
  flex: 1;
  font-size: 13px;
  color: #1e1b4b;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-size {
  font-size: 12px;
  color: #a5b4c3;
  flex-shrink: 0;
}

.file-remove {
  color: #a5b4c3;
  flex-shrink: 0;
}

.file-remove:hover {
  color: #ef4444;
}
</style>
