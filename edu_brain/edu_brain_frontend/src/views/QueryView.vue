<script setup lang="ts">
import { computed, watch, ref, nextTick } from 'vue'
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
      keyword: searchKeyword.value,
      page: 1,
      page_size: coursePagination.pageSize.value,
    })
    courseResults.value = res.items
    coursePagination.total.value = res.total
  } catch { /* handled by interceptor */ }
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
      keyword: searchKeyword.value,
      question_type: questionType.value || undefined,
      question_bank_name: questionBank.value || undefined,
      page: 1,
      page_size: questionPagination.pageSize.value,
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
        <EmptyState v-if="!chatStore.messages.length" description="输入问题开始对话" />
        <ChatMessage v-for="msg in chatStore.messages" :key="msg.id" :message="msg" />
      </div>
      <ChatInput :is-streaming="isStreaming" @send="sendMessage" @stop="stopStreaming" />
    </div>

    <!-- 课程检索 -->
    <div v-if="chatStore.mode === 'course_search'" class="search-area">
      <div class="search-bar">
        <el-input v-model="searchKeyword" placeholder="搜索课程..." @keyup.enter="searchCourses" />
        <el-button type="primary" @click="searchCourses">搜索</el-button>
      </div>
      <CourseCard v-for="(c, i) in courseResults" :key="i" :course="c as any" />
      <EmptyState v-if="!courseResults.length" />
      <el-pagination v-if="courseResults.length" v-bind="coursePagination.paginationProps.value" />
    </div>

    <!-- 文档检索 -->
    <div v-if="chatStore.mode === 'doc_search'" class="search-area">
      <div class="search-bar">
        <el-input v-model="searchKeyword" placeholder="搜索文档..." @keyup.enter="searchDocuments" />
        <el-button type="primary" @click="searchDocuments">搜索</el-button>
      </div>
      <DocFragmentCard v-for="(d, i) in docResults" :key="i" :fragment="d as any" />
      <EmptyState v-if="!docResults.length" />
    </div>

    <!-- 题库检索 -->
    <div v-if="chatStore.mode === 'question_search'" class="search-area">
      <div class="search-bar">
        <el-input v-model="searchKeyword" placeholder="搜索题目..." @keyup.enter="searchQuestions" />
        <el-select v-model="questionType" clearable placeholder="题型">
          <el-option label="单选题" value="single_choice" />
          <el-option label="多选题" value="multi_choice" />
          <el-option label="判断题" value="true_false" />
          <el-option label="简答题" value="essay" />
        </el-select>
        <el-select v-model="questionBank" clearable placeholder="题库">
          <el-option label="期中考试" value="期中考试" />
          <el-option label="期末考试" value="期末考试" />
        </el-select>
        <el-button type="primary" @click="searchQuestions">搜索</el-button>
      </div>
      <QuestionCard v-for="(q, i) in questionResults" :key="i" :question="q as any" />
      <EmptyState v-if="!questionResults.length" />
      <el-pagination v-if="questionResults.length" v-bind="questionPagination.paginationProps.value" />
    </div>
  </div>
</template>

<style scoped>
.query-view { height: 100%; display: flex; flex-direction: column; }
.chat-area { flex: 1; display: flex; flex-direction: column; min-height: 0; }
.messages-container { flex: 1; overflow-y: auto; padding: 8px 0; }
.search-area { padding-top: 16px; }
.search-bar { display: flex; gap: 8px; margin-bottom: 16px; }
</style>
