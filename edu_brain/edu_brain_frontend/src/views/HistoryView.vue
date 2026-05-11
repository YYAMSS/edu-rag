<script setup lang="ts">
import { ref } from 'vue'
import { ElMessageBox } from 'element-plus'
import * as historyApi from '@/api/history'
import { elapsedTime } from '@/utils/format'
import ChatMessage from '@/components/chat/ChatMessage.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import type { HistorySession, SessionDetailResponse } from '@/types/api'
import type { ChatMessage as ChatMessageType } from '@/types/chat'

const sessions = ref<HistorySession[]>([])
const selectedId = ref<string | null>(null)
const detail = ref<SessionDetailResponse | null>(null)
const loadingDetail = ref(false)

async function loadSessions() {
  try {
    const res = await historyApi.getSessions({ page: 1, page_size: 50 })
    sessions.value = res.sessions
  } catch { /* handled */ }
}

async function selectSession(sessionId: string) {
  selectedId.value = sessionId
  loadingDetail.value = true
  try {
    detail.value = await historyApi.getSessionDetail(sessionId)
  } catch {
    detail.value = null
  } finally {
    loadingDetail.value = false
  }
}

async function deleteSession(sessionId: string) {
  try {
    await ElMessageBox.confirm('确定要删除该会话吗？', '确认删除', { type: 'warning' })
    await historyApi.deleteSession(sessionId)
    sessions.value = sessions.value.filter((s) => s.session_id !== sessionId)
    if (selectedId.value === sessionId) {
      selectedId.value = null
      detail.value = null
    }
  } catch { /* cancelled or error */ }
}

function toChatMessages(): ChatMessageType[] {
  if (!detail.value) return []
  return detail.value.messages.map((m, i) => ({
    id: `h-${i}`,
    role: m.role,
    content: m.content,
    timestamp: m.timestamp,
    citations: m.citations,
    sourceType: m.source_type,
  }))
}

loadSessions()
</script>

<template>
  <div class="history-view">
    <el-container style="height: 100%; gap: 16px">
      <!-- 左侧：会话列表 -->
      <el-aside width="320px" class="session-list">
        <h4 style="margin-bottom: 12px">历史会话</h4>
        <div
          v-for="s in sessions"
          :key="s.session_id"
          class="session-item"
          :class="{ active: s.session_id === selectedId }"
          @click="selectSession(s.session_id)"
        >
          <div class="session-preview">{{ s.first_message?.slice(0, 50) || '无消息' }}</div>
          <div class="session-meta">
            <span>{{ elapsedTime(s.last_message_time) }}</span>
            <el-badge :value="s.message_count" type="info" />
          </div>
          <el-button
            class="delete-btn"
            text
            type="danger"
            size="small"
            @click.stop="deleteSession(s.session_id)"
          >
            删除
          </el-button>
        </div>
        <EmptyState v-if="!sessions.length" description="暂无历史会话" />
      </el-aside>

      <!-- 右侧：会话详情 -->
      <el-main class="session-detail">
        <EmptyState v-if="!selectedId" description="请选择一个会话" />
        <div v-else-if="loadingDetail" v-loading="loadingDetail" style="height: 200px" />
        <div v-else-if="detail" class="messages">
          <ChatMessage v-for="msg in toChatMessages()" :key="msg.id" :message="msg" />
        </div>
      </el-main>
    </el-container>
  </div>
</template>

<style scoped>
.history-view { height: 100%; }
.session-list { border-right: 1px solid #e4e7ed; overflow-y: auto; padding-right: 8px; }
.session-item {
  position: relative;
  padding: 12px;
  margin-bottom: 4px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s;
}
.session-item:hover { background: #f5f7fa; }
.session-item.active { background: #ecf5ff; }
.session-preview { font-size: 14px; margin-bottom: 4px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.session-meta { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: #909399; }
.delete-btn { position: absolute; top: 8px; right: 8px; opacity: 0; }
.session-item:hover .delete-btn { opacity: 1; }
.session-detail { overflow-y: auto; }
</style>
