<script setup lang="ts">
import { ref } from 'vue'

interface Question {
  stem?: string
  question_type?: string
  options?: string[]
  answer?: string
}
defineProps<{ question: Question }>()

const showAnswer = ref(false)
</script>

<template>
  <el-card class="question-card" shadow="hover">
    <div class="question-stem">
      <el-tag v-if="question.question_type" size="small" type="warning" class="type-tag">
        {{ question.question_type }}
      </el-tag>
      <span>{{ question.stem }}</span>
    </div>
    <ul v-if="question.options?.length" class="options-list">
      <li v-for="(opt, i) in question.options" :key="i">{{ String.fromCharCode(65 + i) }}. {{ opt }}</li>
    </ul>
    <div v-if="question.answer" class="answer-section">
      <el-button text type="primary" @click="showAnswer = !showAnswer">
        {{ showAnswer ? '收起答案' : '展开答案' }}
      </el-button>
      <div v-if="showAnswer" class="answer-content">{{ question.answer }}</div>
    </div>
  </el-card>
</template>

<style scoped>
.question-card { margin-bottom: 12px; }
.question-stem { display: flex; align-items: flex-start; gap: 8px; }
.type-tag { flex-shrink: 0; }
.options-list { margin: 8px 0; padding-left: 20px; }
.answer-section { margin-top: 8px; }
.answer-content { margin-top: 4px; padding: 8px; background: #f5f7fa; border-radius: 4px; }
</style>
