<script setup lang="ts">
import { ref } from 'vue'
import { EditPen, ArrowDown, ArrowUp } from '@element-plus/icons-vue'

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
  <div class="question-card">
    <div class="question-header">
      <el-icon :size="16" color="#f59e0b"><EditPen /></el-icon>
      <el-tag v-if="question.question_type" size="small" type="warning" effect="plain" round>
        {{ question.question_type }}
      </el-tag>
    </div>
    <p class="question-stem">{{ question.stem }}</p>
    <ul v-if="question.options?.length" class="options-list">
      <li v-for="(opt, i) in question.options" :key="i">
        <span class="option-label">{{ String.fromCharCode(65 + i) }}</span>
        {{ opt }}
      </li>
    </ul>
    <div v-if="question.answer" class="answer-section">
      <button class="answer-toggle" @click="showAnswer = !showAnswer">
        <el-icon :size="14"><component :is="showAnswer ? ArrowUp : ArrowDown" /></el-icon>
        {{ showAnswer ? '收起答案' : '展开答案' }}
      </button>
      <div v-if="showAnswer" class="answer-content">{{ question.answer }}</div>
    </div>
  </div>
</template>

<style scoped>
.question-card {
  padding: 18px 20px;
  margin-bottom: 10px;
  background: #ffffff;
  border: 1px solid #e0e7ff;
  border-radius: 14px;
  transition: all 180ms ease;
}

.question-card:hover {
  border-color: #a5b4fc;
  box-shadow: 0 4px 16px rgba(99, 102, 241, 0.06);
}

.question-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.question-stem {
  font-size: 15px;
  font-weight: 600;
  font-family: 'Nunito', sans-serif;
  color: #1e1b4b;
  line-height: 1.7;
  margin: 4px 0 10px;
}

.options-list {
  list-style: none;
  padding: 0 0 0 4px;
  margin: 8px 0;
}

.options-list li {
  padding: 6px 0;
  font-size: 14px;
  color: #1e1b4b;
  display: flex;
  align-items: center;
  gap: 8px;
}

.option-label {
  width: 24px;
  height: 24px;
  border-radius: 7px;
  background: #ede9fe;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: 'Nunito', sans-serif;
  font-size: 12px;
  font-weight: 700;
  color: #6366f1;
  flex-shrink: 0;
}

.answer-section {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #f5f3ff;
}

.answer-toggle {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 4px 0;
  border: none;
  background: none;
  color: #6366f1;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  font-family: inherit;
  transition: color 150ms ease;
}

.answer-toggle:hover {
  color: #818cf8;
}

.answer-content {
  margin-top: 8px;
  padding: 12px 14px;
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 10px;
  font-size: 14px;
  color: #1e1b4b;
  line-height: 1.6;
}
</style>
