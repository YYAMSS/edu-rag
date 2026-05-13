<script setup lang="ts">
import { watch, ref, nextTick } from 'vue'
import { useChatStore } from '@/stores/chat'
import { useChat } from '@/composables/useChat'
import ModeSwitch from '@/components/common/ModeSwitch.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ChatMessage from '@/components/chat/ChatMessage.vue'
import ChatInput from '@/components/chat/ChatInput.vue'
import CourseCard from '@/components/search/CourseCard.vue'
import DocFragmentCard from '@/components/search/DocFragmentCard.vue'
import QuestionCard from '@/components/search/QuestionCard.vue'
import * as queryApi from '@/api/query'
import { usePagination } from '@/composables/usePagination'

const chatStore = useChatStore()
const { sendMessage, stopStreaming, isStreaming } = useChat()

const searchKeyword = ref('')
const questionType = ref('')
const questionBank = ref('')
const courseResults = ref<unknown[]>([])
const docResults = ref<unknown[]>([])
const questionResults = ref<unknown[]>([])
const coursePagination = usePagination()
const questionPagination = usePagination()
const messagesContainer = ref<HTMLElement | null>(null)

async function searchCourses() {
  try {
    coursePagination.setPage(1)
    const res = await queryApi.searchCourses({
      query: searchKeyword.value,
      top_k: coursePagination.pageSize.value,
    })
    courseResults.value = res.items
    coursePagination.total.value = res.total
  } catch { /* handled */ }
}

async function searchDocuments() {
  try {
    const res = await queryApi.searchDocuments({
      query: searchKeyword.value,
      top_k: 10,
    })
    docResults.value = res.results
  } catch { /* handled */ }
}

async function searchQuestions() {
  try {
    questionPagination.setPage(1)
    const res = await queryApi.searchQuestions({
      query: searchKeyword.value,
      top_k: questionPagination.pageSize.value,
      question_type: questionType.value || undefined,
      question_bank_name: questionBank.value || undefined,
    })
    questionResults.value = res.items
    questionPagination.total.value = res.total
  } catch { /* handled */ }
}

function scrollToBottom() {
  nextTick(() => {
    const el = messagesContainer.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

watch(() => chatStore.messages.length, scrollToBottom)
</script>

<template>
  <div class="query-view">
    <ModeSwitch v-model="chatStore.mode" />

    <!-- 知识问答 -->
    <div v-if="chatStore.mode === 'knowledge_qa'" class="chat-area">
      <div ref="messagesContainer" class="messages-container">
        <EmptyState v-if="!chatStore.messages.length" description="输入问题，开始知识问答" />
        <ChatMessage v-for="msg in chatStore.messages" :key="msg.id" :message="msg" />
      </div>
      <ChatInput :is-streaming="isStreaming" @send="sendMessage" @stop="stopStreaming" />
    </div>

    <!-- 课程检索 -->
    <div v-if="chatStore.mode === 'course_search'" class="search-area">
      <div class="search-bar">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索课程名称或描述..."
          size="large"
          class="search-input"
          @keyup.enter="searchCourses"
        />
        <el-button type="primary" size="large" class="search-btn" @click="searchCourses">
          搜索课程
        </el-button>
      </div>
      <CourseCard v-for="(c, i) in courseResults" :key="i" :course="c as any" />
      <EmptyState v-if="!courseResults.length" description="输入关键词搜索课程" />
      <el-pagination
        v-if="courseResults.length"
        v-bind="coursePagination.paginationProps.value"
        class="search-pagination"
      />
    </div>

    <!-- 文档检索 -->
    <div v-if="chatStore.mode === 'doc_search'" class="search-area">
      <div class="search-bar">
        <el-input
          v-model="searchKeyword"
          placeholder="输入关键词搜索文档片段..."
          size="large"
          class="search-input"
          @keyup.enter="searchDocuments"
        />
        <el-button type="primary" size="large" class="search-btn" @click="searchDocuments">
          搜索文档
        </el-button>
      </div>
      <DocFragmentCard v-for="(d, i) in docResults" :key="i" :fragment="d as any" />
      <EmptyState v-if="!docResults.length" description="输入关键词搜索文档" />
    </div>

    <!-- 题库检索 -->
    <div v-if="chatStore.mode === 'question_search'" class="search-area">
      <div class="search-bar">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索题目内容..."
          size="large"
          class="search-input"
          @keyup.enter="searchQuestions"
        />
        <el-select
          v-model="questionType"
          clearable
          placeholder="题型筛选"
          size="large"
          class="search-filter"
        >
          <el-option label="单选题" value="single_choice" />
          <el-option label="多选题" value="multi_choice" />
          <el-option label="判断题" value="true_false" />
          <el-option label="简答题" value="essay" />
        </el-select>
        <el-select
          v-model="questionBank"
          clearable
          placeholder="题库筛选"
          size="large"
          class="search-filter"
        >
          <el-option label="期中考试" value="期中考试" />
          <el-option label="期末考试" value="期末考试" />
        </el-select>
        <el-button type="primary" size="large" class="search-btn" @click="searchQuestions">
          搜索题目
        </el-button>
      </div>
      <QuestionCard v-for="(q, i) in questionResults" :key="i" :question="q as any" />
      <EmptyState v-if="!questionResults.length" description="输入关键词搜索题目" />
      <el-pagination
        v-if="questionResults.length"
        v-bind="questionPagination.paginationProps.value"
        class="search-pagination"
      />
    </div>
  </div>
</template>

<style scoped>
.query-view {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.chat-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 8px 4px 16px;
  scroll-behavior: smooth;
}

.search-area {
  padding-top: 8px;
}

.search-bar {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.search-input {
  flex: 1;
  min-width: 200px;
}

.search-input :deep(.el-input__wrapper) {
  border-radius: 12px;
  box-shadow: 0 0 0 1.5px #e0e7ff;
}

.search-input :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1.5px #a5b4fc;
}

.search-filter {
  width: 150px;
}

.search-filter :deep(.el-input__wrapper) {
  border-radius: 12px;
}

.search-btn {
  border-radius: 12px;
  font-weight: 600;
  font-family: 'Nunito', sans-serif;
  padding: 0 24px;
  background: linear-gradient(135deg, #6366f1, #4f46e5);
  border: none;
  box-shadow: 0 2px 8px rgba(99, 102, 241, 0.25);
}

.search-btn:hover {
  box-shadow: 0 4px 16px rgba(99, 102, 241, 0.35);
}

.search-pagination {
  margin-top: 20px;
  justify-content: center;
}
</style>
