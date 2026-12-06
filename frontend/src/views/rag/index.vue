<template>
  <div class="chat-page">
    <PageHeader
      title="AI 问答"
      description="基于知识库检索回答顾客问题，答案会标注引用的文档片段，点开可回到原文核对。"
      :icon="MessageOutlined"
    >
      <template #extra>
        <a-button type="primary" @click="newSession">
          <PlusOutlined /> 新建对话
        </a-button>
      </template>
    </PageHeader>

    <a-row :gutter="16">
      <a-col :xs="24" :md="7" :xl="6">
        <a-card title="会话记录" size="small" class="side-card">
          <a-form layout="vertical" class="kb-select">
            <a-form-item label="检索范围">
              <a-select
                v-model:value="kbId"
                :options="kbOptions"
                allow-clear
                placeholder="全部知识库"
                :loading="kbLoading"
              />
            </a-form-item>
          </a-form>

          <a-spin :spinning="sessionLoading">
            <a-empty v-if="!sessions.length" description="还没有会话" :image-style="{ height: '40px' }" />
            <div
              v-for="item in sessions"
              :key="item.session_id"
              class="session-item"
              :class="{ active: item.session_id === sessionId }"
              @click="openSession(item)"
            >
              <div class="session-main">
                <div class="session-title">
                  <MessageOutlined class="session-icon" />
                  {{ item.title }}
                </div>
                <div class="session-meta">
                  {{ item.message_count }} 轮 · {{ formatTime(item.last_time) }}
                </div>
              </div>
              <a-dropdown :trigger="['click']" @click.stop>
                <a class="session-more" @click.stop><EllipsisOutlined /></a>
                <template #overlay>
                  <a-menu>
                    <a-menu-item key="rename" @click="openRename(item)">重命名</a-menu-item>
                    <a-menu-item key="delete" @click="openDelete(item)">
                      <span class="danger">删除会话</span>
                    </a-menu-item>
                  </a-menu>
                </template>
              </a-dropdown>
            </div>
          </a-spin>
        </a-card>
      </a-col>

      <a-col :xs="24" :md="17" :xl="18">
        <a-card class="chat-card" :body-style="{ padding: 0 }">
          <template #title>
            <a-space>
              <span>{{ currentSessionTitle }}</span>
              <a-tag :color="currentKbName ? 'blue' : 'default'">{{ currentKbName || '全部知识库' }}</a-tag>
            </a-space>
          </template>
          <template #extra>
            <span class="muted">答案由大模型生成，请结合引用片段核对</span>
          </template>

          <div ref="messageBox" class="message-box">
            <a-empty
              v-if="!messages.length"
              description="试试问：顾客退货后多久能收到退款？"
              class="empty"
            >
              <template #image><RobotOutlined class="empty-icon" /></template>
            </a-empty>

            <div v-for="(msg, index) in messages" :key="index" :class="['msg-row', msg.role]">
              <div class="avatar">{{ msg.role === 'user' ? '我' : 'AI' }}</div>
              <div class="bubble-wrap">
                <div class="bubble">{{ msg.content }}</div>

                <div v-if="msg.references && msg.references.length" class="refs">
                  <div class="refs-head">
                    <FileSearchOutlined />
                    引用 {{ msg.references.length }} 个知识片段
                  </div>
                  <div v-for="(ref, refIndex) in msg.references" :key="refIndex" class="ref-item">
                    <div class="ref-top">
                      <a-tag color="blue">{{ ref.doc_name || '未知文档' }}</a-tag>
                      <span class="muted">相似度 {{ ref.score }}</span>
                      <a
                        v-if="canViewKnowledge && ref.doc_id"
                        class="ref-link"
                        @click="openCitation(ref)"
                      >
                        查看原文 <ExportOutlined />
                      </a>
                    </div>
                    <div class="ref-content">{{ ref.content }}</div>
                  </div>
                </div>

                <div v-if="msg.role === 'assistant' && msg.usage" class="meta">
                  模型 {{ msg.model || '-' }} · tokens {{ msg.usage.total_tokens || 0 }} · 耗时
                  {{ msg.latency || 0 }}ms
                </div>
              </div>
            </div>

            <div v-if="sending" class="msg-row assistant">
              <div class="avatar">AI</div>
              <div class="bubble typing">
                <span class="dot" /><span class="dot" /><span class="dot" />
                正在检索知识库并思考…
              </div>
            </div>
          </div>

          <div class="input-area">
            <a-textarea
              v-model:value="input"
              :rows="2"
              :maxlength="500"
              placeholder="输入问题，Enter 发送，Shift+Enter 换行"
              @press-enter="onPressEnter"
            />
            <a-button type="primary" :loading="sending" :disabled="!input.trim()" @click="send">
              <SendOutlined /> 发送
            </a-button>
          </div>
        </a-card>
      </a-col>
    </a-row>

    <!-- 重命名会话 -->
    <a-modal v-model:open="renameOpen" title="重命名会话" :confirm-loading="saving" @ok="submitRename">
      <a-input v-model:value="renameTitle" :maxlength="60" show-count placeholder="给这次对话起个名字" />
    </a-modal>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { message, Modal } from 'ant-design-vue'
import { useRoute, useRouter } from 'vue-router'
import {
  EllipsisOutlined,
  ExportOutlined,
  FileSearchOutlined,
  MessageOutlined,
  PlusOutlined,
  RobotOutlined,
  SendOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { useUserStore } from '@/stores/user'
import {
  deleteRagSession,
  getRagHistory,
  listKnowledgeBases,
  listRagSessions,
  ragChat,
  renameRagSession,
} from '@/api/modules'
import { formatTime } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const canViewKnowledge = computed(() => userStore.hasPermission('knowledge:view'))

const kbLoading = ref(false)
const kbOptions = ref([])
const kbId = ref(undefined)

const sessions = ref([])
const sessionLoading = ref(false)

const messages = ref([])
const input = ref('')
const sending = ref(false)
const sessionId = ref(null)
const messageBox = ref(null)

const currentKbName = computed(() => {
  if (!kbId.value) return ''
  return kbOptions.value.find((item) => item.value === kbId.value)?.name || ''
})

const currentSessionTitle = computed(() => {
  if (!sessionId.value) return '新对话'
  return sessions.value.find((item) => item.session_id === sessionId.value)?.title || '对话'
})

function scrollToBottom() {
  nextTick(() => {
    if (messageBox.value) {
      messageBox.value.scrollTop = messageBox.value.scrollHeight
    }
  })
}

async function loadBases() {
  kbLoading.value = true
  try {
    const bases = await listKnowledgeBases()
    kbOptions.value = bases.map((item) => ({
      label: `${item.name}（${item.doc_count} 篇文档）`,
      value: item.id,
      name: item.name,
    }))
  } finally {
    kbLoading.value = false
  }
}

async function loadSessions() {
  sessionLoading.value = true
  try {
    const data = await listRagSessions({ limit: 50 })
    sessions.value = data.items || []
  } finally {
    sessionLoading.value = false
  }
}

function newSession() {
  sessionId.value = null
  messages.value = []
  input.value = ''
}

async function openSession(item) {
  const data = await getRagHistory({ session_id: item.session_id, page: 1, size: 50 })
  sessionId.value = item.session_id
  kbId.value = item.kb_id || undefined
  messages.value = (data.items || [])
    .slice()
    .reverse()
    .flatMap((row) => [
      { role: 'user', content: row.question },
      {
        role: 'assistant',
        content: row.answer || '',
        references: row.references || [],
        model: row.model_name,
        usage: { total_tokens: row.total_tokens },
        latency: row.latency_ms,
      },
    ])
  scrollToBottom()
}

// 从工作台点「最近问答」进来时，直接打开对应会话
async function openSessionFromQuery() {
  const target = route.query.session
  if (!target) return
  await loadSessions()
  const item = sessions.value.find((row) => row.session_id === target)
  if (item) openSession(item)
}

function openCitation(ref) {
  router.push({
    path: `/knowledge/${ref.kb_id}/documents`,
    query: { doc_id: ref.doc_id, chunk_id: ref.chunk_id },
  })
}

async function send() {
  const question = input.value.trim()
  if (!question || sending.value) return

  messages.value.push({ role: 'user', content: question })
  input.value = ''
  sending.value = true
  scrollToBottom()

  try {
    const data = await ragChat({
      question,
      kb_id: kbId.value || undefined,
      session_id: sessionId.value || undefined,
      top_k: 4,
    })
    sessionId.value = data.session_id
    messages.value.push({
      role: 'assistant',
      content: data.answer,
      references: data.references || [],
      model: data.model,
      usage: data.usage || {},
      latency: data.latency_ms,
    })
    loadSessions().catch(() => {})
  } catch (error) {
    messages.value.push({
      role: 'assistant',
      content: '这次回答失败了，请稍后重试。如果一直失败，检查后端服务和大模型配置是否正常。',
    })
  } finally {
    sending.value = false
    scrollToBottom()
  }
}

function onPressEnter(event) {
  if (event.shiftKey) return
  event.preventDefault()
  send()
}

// ------- 会话重命名 / 删除 -------
const renameOpen = ref(false)
const renameTitle = ref('')
const renameTarget = ref(null)
const saving = ref(false)

function openRename(item) {
  renameTarget.value = item
  renameTitle.value = item.title
  renameOpen.value = true
}

async function submitRename() {
  if (!renameTitle.value.trim()) {
    message.warning('会话标题不能为空')
    return
  }
  saving.value = true
  try {
    await renameRagSession(renameTarget.value.session_id, renameTitle.value.trim())
    message.success('会话已重命名')
    renameOpen.value = false
    loadSessions()
  } finally {
    saving.value = false
  }
}

function openDelete(item) {
  Modal.confirm({
    title: '删除会话',
    content: `确定删除「${item.title}」？删除后这次对话的问答记录将不再展示。`,
    okText: '删除',
    okType: 'danger',
    cancelText: '取消',
    async onOk() {
      await deleteRagSession(item.session_id)
      message.success('会话已删除')
      if (sessionId.value === item.session_id) newSession()
      loadSessions()
    },
  })
}

onMounted(() => {
  loadBases().catch(() => {})
  loadSessions().catch(() => {})
  openSessionFromQuery().catch(() => {})
})
</script>

<style scoped>
.chat-page {
  min-height: calc(100vh - 140px);
}

.side-card {
  min-height: calc(100vh - 210px);
}

.kb-select {
  margin-bottom: 6px;
}

.session-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 9px 10px;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.2s ease;
  border: 1px solid transparent;
}

.session-item:hover {
  background: var(--rm-hover);
}

.session-item.active {
  background: var(--rm-primary-soft);
  border-color: rgba(37, 99, 235, 0.35);
}

.session-main {
  min-width: 0;
  flex: 1;
}

.session-title {
  font-size: 13px;
  color: var(--rm-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.session-icon {
  margin-right: 4px;
  color: var(--rm-primary);
}

.session-meta {
  margin-top: 3px;
  font-size: 11px;
  color: var(--rm-text-muted);
}

.session-more {
  color: var(--rm-text-muted);
  padding: 0 2px;
}

.chat-card {
  min-height: calc(100vh - 210px);
}

.message-box {
  height: calc(100vh - 400px);
  min-height: 320px;
  overflow-y: auto;
  padding: 20px 24px 8px;
  background: var(--rm-card-soft);
}

.empty {
  margin-top: 80px;
}

.empty-icon {
  font-size: 54px;
  color: rgba(37, 99, 235, 0.35);
}

.msg-row {
  display: flex;
  gap: 10px;
  margin-bottom: 18px;
  animation: rm-fade-up 0.25s ease both;
}

.msg-row.user {
  flex-direction: row-reverse;
}

.avatar {
  width: 32px;
  height: 32px;
  flex: 0 0 32px;
  border-radius: 50%;
  background: linear-gradient(135deg, #2563eb, #60a5fa);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
}

.msg-row.user .avatar {
  background: linear-gradient(135deg, #059669, #34d399);
}

.bubble-wrap {
  max-width: 78%;
}

.bubble {
  padding: 10px 14px;
  border-radius: 12px;
  background: var(--rm-card);
  border: 1px solid var(--rm-border);
  white-space: pre-wrap;
  line-height: 1.8;
  color: var(--rm-text);
}

.msg-row.user .bubble {
  background: var(--rm-primary-soft);
  border-color: rgba(37, 99, 235, 0.3);
}

.bubble.typing {
  color: var(--rm-text-muted);
  display: flex;
  align-items: center;
  gap: 4px;
}

.dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--rm-primary);
  animation: typing 1s infinite ease-in-out;
}
.dot:nth-child(2) {
  animation-delay: 0.15s;
}
.dot:nth-child(3) {
  animation-delay: 0.3s;
  margin-right: 6px;
}

@keyframes typing {
  0%,
  100% {
    opacity: 0.3;
    transform: translateY(0);
  }
  50% {
    opacity: 1;
    transform: translateY(-3px);
  }
}

.refs {
  margin-top: 8px;
  background: var(--rm-card);
  border-radius: 10px;
  border: 1px dashed var(--rm-border);
  padding: 8px 12px;
}

.refs-head {
  font-size: 12px;
  color: var(--rm-primary);
  display: flex;
  align-items: center;
  gap: 5px;
  margin-bottom: 6px;
}

.ref-item {
  padding: 8px 0;
  border-bottom: 1px dashed var(--rm-border-weak);
}

.ref-item:last-child {
  border-bottom: none;
}

.ref-top {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.ref-link {
  margin-left: auto;
  font-size: 12px;
}

.ref-content {
  margin-top: 5px;
  color: var(--rm-text-secondary);
  font-size: 12px;
  line-height: 1.7;
  white-space: pre-wrap;
}

.meta {
  margin-top: 4px;
  color: var(--rm-text-muted);
  font-size: 12px;
}

.input-area {
  display: flex;
  gap: 10px;
  padding: 12px 16px 16px;
  border-top: 1px solid var(--rm-border);
  background: var(--rm-card);
}

.input-area :deep(textarea) {
  resize: none;
}
</style>
