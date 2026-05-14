<script setup lang="ts">
import { ref } from 'vue'
import { ElMessageBox } from 'element-plus'
import * as historyApi from '@/api/history'
import { elapsedTime } from '@/utils/format'
import ChatMessage from '@/components/chat/ChatMessage.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { Delete, ChatLineSquare } from '@element-plus/icons-vue'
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
    await ElMessageBox.confirm('确定要删除该会话吗？', '确认删除', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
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
    <div class="history-layout">
      <aside class="session-panel">
        <h3 class="panel-title">历史会话</h3>

        <div v-if="!sessions.length" class="panel-empty">
          <EmptyState description="暂无历史会话" />
        </div>

        <div v-else class="session-list">
          <div
            v-for="s in sessions"
            :key="s.session_id"
            class="session-item"
            :class="{ active: s.session_id === selectedId }"
            @click="selectSession(s.session_id)"
          >
            <div class="session-content">
              <div class="session-preview">
                <el-icon :size="14"><ChatLineSquare /></el-icon>
                <span>{{ s.first_message?.slice(0, 40) || '无消息' }}</span>
              </div>
              <div class="session-meta">
                <span>{{ elapsedTime(s.last_message_time) }}</span>
                <span class="session-count">{{ s.message_count }} 条消息</span>
              </div>
            </div>
            <button
              class="session-delete"
              title="删除会话"
              @click.stop="deleteSession(s.session_id)"
            >
              <el-icon :size="14"><Delete /></el-icon>
            </button>
          </div>
        </div>
      </aside>

      <main class="detail-panel">
        <EmptyState v-if="!selectedId" description="请选择一个会话查看详情" />

        <div v-else-if="loadingDetail" class="detail-loading">
          <el-skeleton :rows="6" animated />
        </div>

        <div v-else-if="detail" class="detail-messages">
          <ChatMessage v-for="msg in toChatMessages()" :key="msg.id" :message="msg" />
        </div>
      </main>
    </div>
  </div>
</template>

<style scoped>
.history-view {
  height: 100%;
}

.history-layout {
  display: flex;
  height: 100%;
  gap: 0;
  background: #ffffff;
  border-radius: 16px;
  border: 1px solid #e0e7ff;
  overflow: hidden;
}

.session-panel {
  width: 320px;
  flex-shrink: 0;
  border-right: 1px solid #f5f3ff;
  display: flex;
  flex-direction: column;
  background: #faf9ff;
}

.panel-title {
  font-family: 'Nunito', sans-serif;
  padding: 18px 20px 14px;
  font-size: 16px;
  font-weight: 700;
  color: #1e1b4b;
  border-bottom: 1px solid #f5f3ff;
}

.panel-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

.session-list {
  flex: 1;
  overflow-y: auto;
  padding: 6px;
}

.session-item {
  width: 100%;
  display: flex;
  align-items: center;
  padding: 12px 14px;
  margin-bottom: 2px;
  border-radius: 12px;
  border: none;
  background: transparent;
  cursor: pointer;
  transition: background 180ms ease;
  text-align: left;
  font-family: inherit;
  gap: 8px;
}

.session-item:hover {
  background: #f5f3ff;
}

.session-item.active {
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.08), rgba(129, 140, 248, 0.06));
}

.session-content {
  flex: 1;
  min-width: 0;
}

.session-preview {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 500;
  color: #1e1b4b;
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.session-preview .el-icon {
  color: #a5b4fc;
  flex-shrink: 0;
}

.session-meta {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: #a5b4c3;
}

.session-count {
  color: #64748b;
}

.session-delete {
  opacity: 0;
  width: 30px;
  height: 30px;
  border-radius: 8px;
  border: none;
  background: transparent;
  color: #a5b4c3;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 150ms ease;
  flex-shrink: 0;
}

.session-item:hover .session-delete {
  opacity: 1;
}

.session-delete:hover {
  color: #ef4444;
  background: rgba(239, 68, 68, 0.08);
}

.detail-panel {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #faf9ff;
}

.detail-panel:has(.detail-messages) {
  align-items: stretch;
  justify-content: stretch;
}

.detail-loading {
  width: 100%;
  max-width: 600px;
}

.detail-messages {
  width: 100%;
  max-width: 800px;
  margin: 0 auto;
}
</style>
