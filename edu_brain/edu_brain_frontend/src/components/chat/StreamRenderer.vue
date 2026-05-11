<script setup lang="ts">
import { watch, ref, nextTick, onMounted, onUnmounted } from 'vue'
import { renderMarkdown } from '@/utils/markdown'

const props = defineProps<{ content: string; isStreaming: boolean }>()

const containerRef = ref<HTMLElement | null>(null)
const renderedHtml = ref('')
const userScrolledUp = ref(false)
let updateTimer: ReturnType<typeof requestAnimationFrame> | null = null

watch(
  () => props.content,
  () => {
    if (updateTimer) cancelAnimationFrame(updateTimer)
    updateTimer = requestAnimationFrame(() => {
      renderedHtml.value = renderMarkdown(props.content)
      if (!userScrolledUp.value) {
        nextTick(() => scrollToBottom())
      }
    })
  },
)

function onScroll() {
  const el = containerRef.value?.parentElement
  if (!el) return
  const distToBottom = el.scrollHeight - el.scrollTop - el.clientHeight
  userScrolledUp.value = distToBottom > 50
}

function scrollToBottom() {
  const el = containerRef.value?.parentElement
  if (el) el.scrollTop = el.scrollHeight
}

onMounted(() => {
  containerRef.value?.parentElement?.addEventListener('scroll', onScroll)
})

onUnmounted(() => {
  containerRef.value?.parentElement?.removeEventListener('scroll', onScroll)
  if (updateTimer) cancelAnimationFrame(updateTimer)
})
</script>

<template>
  <div ref="containerRef" class="stream-renderer" v-html="renderedHtml" />
</template>

<style scoped>
.stream-renderer {
  line-height: 1.6;
}
</style>
