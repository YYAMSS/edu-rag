<script setup lang="ts">
import { computed } from 'vue'
import type { FileStage } from '@/types/ingest'
import {
  Clock, Download, Search, Scissor, Grid, Connection,
  Coin, CircleCheck, CircleClose, Refresh,
} from '@element-plus/icons-vue'

const props = defineProps<{ stage: FileStage }>()

const iconMap: Record<FileStage, { icon: typeof Clock; color: string }> = {
  pending:           { icon: Clock, color: '#909399' },
  saving:            { icon: Download, color: '#409eff' },
  parsing:           { icon: Search, color: '#e6a23c' },
  segmenting:        { icon: Scissor, color: '#a855f7' },
  semantic_splitting:{ icon: Grid, color: '#a855f7' },
  embedding:         { icon: Connection, color: '#06b6d4' },
  storing:           { icon: Coin, color: '#409eff' },
  success:           { icon: CircleCheck, color: '#67c23a' },
  failed:            { icon: CircleClose, color: '#f56c6c' },
  retrying:          { icon: Refresh, color: '#e6a23c' },
}

const info = computed(() => iconMap[props.stage])

const isProcessing = computed(() =>
  props.stage !== 'success' && props.stage !== 'failed',
)

const isFailed = computed(() => props.stage === 'failed')
</script>

<template>
  <el-icon :size="18" :color="info.color" :class="{ 'is-spinning': isProcessing && stage === 'retrying', 'is-blinking': isFailed }">
    <component :is="info.icon" />
  </el-icon>
</template>

<style scoped>
.is-spinning {
  animation: spin 1.5s linear infinite;
}
.is-blinking {
  animation: blink 0.8s ease-in-out infinite;
}
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
@keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }
</style>
