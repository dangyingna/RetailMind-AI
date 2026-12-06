<template>
  <div class="system-page">
    <PageHeader
      title="文档管理"
      :description="kb ? `${kb.name}（${kb.kb_code}）· 上传后自动解析、切分并向量化，AI 问答会引用这里的内容。` : '上传后自动解析、切分并向量化。'"
      :icon="FolderOpenOutlined"
      back
      :breadcrumb="[
        { title: '首页', path: '/dashboard' },
        { title: '知识库', path: '/knowledge' },
        { title: '文档管理' },
      ]"
    >
      <template #extra>
        <a-space>
          <a-tag color="blue">{{ kb?.doc_count ?? 0 }} 篇文档</a-tag>
          <a-tag color="purple">{{ kb?.chunk_count ?? 0 }} 个片段</a-tag>
        </a-space>
      </template>
    </PageHeader>

    <a-card v-if="canCreate" class="upload-card">
      <a-upload-dragger
        name="file"
        accept=".pdf,.docx,.txt,.md"
        :multiple="true"
        :show-upload-list="false"
        :custom-request="customUpload"
        :disabled="uploading"
        class="uploader"
      >
        <p class="ant-upload-drag-icon"><InboxOutlined /></p>
        <p class="ant-upload-text">{{ uploading ? '正在上传并解析，请稍候…' : '点击或拖拽文件到这里上传' }}</p>
        <p class="ant-upload-hint">支持 pdf / docx / txt / md，单个文件不超过 20MB</p>
      </a-upload-dragger>
    </a-card>

    <a-card class="list-card">
      <a-form layout="inline" class="filter-bar">
        <a-form-item label="文档名">
          <a-input v-model:value="query.keyword" placeholder="按文档名搜索" allow-clear @press-enter="search" />
        </a-form-item>
        <a-form-item label="状态">
          <a-select v-model:value="query.status" style="width: 130px" allow-clear placeholder="全部">
            <a-select-option value="indexed">已入库</a-select-option>
            <a-select-option value="failed">失败</a-select-option>
            <a-select-option value="parsing">解析中</a-select-option>
          </a-select>
        </a-form-item>
        <a-form-item>
          <a-space>
            <a-button type="primary" @click="search">查询</a-button>
            <a-button @click="resetQuery">重置</a-button>
          </a-space>
        </a-form-item>
      </a-form>

      <TableToolbar
        v-model:visibleKeys="visibleKeys"
        :columns="columns"
        :selected-count="selectedRows.length"
        :export-rows="documents"
        export-name="文档列表"
      >
        <template #batch>
          <a-button
            v-if="canIngest && selectedRows.length"
            size="small"
            :loading="batchLoading"
            @click="batchReindex"
          >
            <SyncOutlined /> 批量重新入库
          </a-button>
        </template>
        <template #right>
          <a-button size="small" @click="loadDocuments">
            <ReloadOutlined /> 刷新
          </a-button>
        </template>
      </TableToolbar>

      <a-table
        :columns="filteredColumns"
        :data-source="documents"
        :loading="loading"
        :pagination="pagination"
        :row-selection="{ selectedRowKeys, onChange: onSelectChange }"
        row-key="id"
        size="middle"
        @change="onTableChange"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'doc_name'">
            <a-space>
              <span class="file-badge" :class="`type-${record.file_type}`">{{ record.file_type }}</span>
              <a @click="openPreview(record)">{{ record.doc_name }}</a>
            </a-space>
          </template>
          <template v-else-if="column.key === 'file_size'">
            {{ formatSize(record.file_size) }}
          </template>
          <template v-else-if="column.key === 'status'">
            <a-tooltip :title="record.error_msg || ''">
              <a-tag :color="statusMeta(record.status).color">
                <component :is="statusMeta(record.status).icon" />
                {{ statusMeta(record.status).text }}
              </a-tag>
            </a-tooltip>
          </template>
          <template v-else-if="column.key === 'uploader_name'">
            <a-avatar :size="22" :style="{ background: avatarColor(record.uploader_name || '?'), fontSize: '11px' }">
              {{ (record.uploader_name || '?').slice(0, 1) }}
            </a-avatar>
            <span class="uploader-name">{{ record.uploader_name || '-' }}</span>
          </template>
          <template v-else-if="column.key === 'created_at'">
            {{ formatTime(record.created_at) }}
          </template>
          <template v-else-if="column.key === 'action'">
            <a-space :size="10">
              <a @click="openPreview(record)">预览</a>
              <a @click="openChunks(record)">分片</a>
              <a v-if="canIngest" @click="handleReindex(record)">重新入库</a>
              <a-popconfirm
                v-if="canCreate"
                title="删除后该文档的分片和向量都会移除，确定？"
                ok-text="删除"
                cancel-text="取消"
                @confirm="handleDelete(record)"
              >
                <a class="danger">删除</a>
              </a-popconfirm>
            </a-space>
          </template>
        </template>
      </a-table>
    </a-card>

    <!-- 原文预览 -->
    <a-drawer v-model:open="previewOpen" :title="`文档预览 · ${previewTitle}`" width="720">
      <a-spin :spinning="previewLoading">
        <a-alert
          v-if="previewData?.truncated"
          type="info"
          show-icon
          message="文档较长，这里只展示前 2 万字，完整内容可在分片里逐条查看。"
          class="preview-tip"
        />
        <a-alert
          v-if="previewData?.source === 'chunks'"
          type="warning"
          show-icon
          message="原始文件已不在服务器上，以下内容由已入库的知识分片拼接而成。"
          class="preview-tip"
        />
        <a-alert v-if="previewError" type="error" show-icon :message="previewError" />
        <div v-if="previewData" class="preview-body">{{ previewData.content }}</div>
      </a-spin>
    </a-drawer>

    <!-- 分片预览 -->
    <a-drawer v-model:open="chunksOpen" :title="chunksTitle" width="680">
      <a-spin :spinning="chunksLoading">
        <a-empty v-if="!chunks.length" description="还没有分片" />
        <a-card
          v-for="chunk in chunks"
          :key="chunk.id"
          size="small"
          class="chunk-card"
          :class="{ 'chunk-highlight': chunk.id === highlightChunkId }"
        >
          <template #title>
            <a-space>
              <a-tag color="blue">第 {{ chunk.chunk_index + 1 }} 片</a-tag>
              <span class="muted">约 {{ chunk.token_count }} tokens</span>
              <a-tag v-if="chunk.id === highlightChunkId" color="orange">引用来源</a-tag>
            </a-space>
          </template>
          <div class="chunk-content">{{ chunk.content }}</div>
        </a-card>
      </a-spin>
    </a-drawer>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import { useRoute } from 'vue-router'
import {
  CheckCircleOutlined,
  CloseCircleOutlined,
  FolderOpenOutlined,
  InboxOutlined,
  LoadingOutlined,
  ReloadOutlined,
  SyncOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import TableToolbar from '@/components/TableToolbar.vue'
import { useUserStore } from '@/stores/user'
import {
  deleteKnowledgeDocument,
  getKnowledgeBase,
  listKnowledgeChunks,
  listKnowledgeDocuments,
  previewKnowledgeDocument,
  reindexKnowledgeDocument,
  uploadKnowledgeDocument,
} from '@/api/modules'
import { avatarColor, formatSize, formatTime } from '@/utils/format'

const route = useRoute()
const userStore = useUserStore()
const kbId = Number(route.params.kbId)

const canCreate = computed(() => userStore.hasPermission('knowledge:create'))
const canIngest = computed(() => userStore.hasPermission('knowledge:ingest'))

const kb = ref(null)
const loading = ref(false)
const uploading = ref(false)
const documents = ref([])

const query = reactive({ keyword: '', status: undefined })
const pagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0,
  showSizeChanger: true,
  showTotal: (total) => `共 ${total} 条`,
})

const columns = [
  { title: '文档名称', dataIndex: 'doc_name', key: 'doc_name', ellipsis: true },
  { title: '类型', dataIndex: 'file_type', key: 'file_type', width: 80 },
  { title: '大小', key: 'file_size', width: 95 },
  { title: '上传人', key: 'uploader_name', width: 120 },
  { title: '分片数', dataIndex: 'chunk_count', key: 'chunk_count', width: 85 },
  { title: '向量化状态', key: 'status', width: 130 },
  { title: '上传时间', key: 'created_at', width: 155 },
  { title: '操作', key: 'action', width: 210, fixed: 'right' },
]

const visibleKeys = ref(columns.map((column) => column.key))
const filteredColumns = computed(() =>
  columns.filter((column) => column.key === 'action' || visibleKeys.value.includes(column.key)),
)

const selectedRowKeys = ref([])
const selectedRows = computed(() => documents.value.filter((row) => selectedRowKeys.value.includes(row.id)))
const batchLoading = ref(false)

function onSelectChange(keys) {
  selectedRowKeys.value = keys
}

const STATUS_MAP = {
  indexed: { color: 'green', text: '已入库', icon: CheckCircleOutlined },
  parsing: { color: 'blue', text: '解析中', icon: LoadingOutlined },
  failed: { color: 'red', text: '失败', icon: CloseCircleOutlined },
  pending: { color: 'default', text: '待处理', icon: LoadingOutlined },
}

function statusMeta(status) {
  return STATUS_MAP[status] || { color: 'default', text: status, icon: LoadingOutlined }
}

async function loadKb() {
  kb.value = await getKnowledgeBase(kbId)
}

async function loadDocuments() {
  loading.value = true
  try {
    const data = await listKnowledgeDocuments({
      kb_id: kbId,
      page: pagination.current,
      size: pagination.pageSize,
      keyword: query.keyword || undefined,
      status: query.status || undefined,
    })
    documents.value = data.items
    pagination.total = data.total
    selectedRowKeys.value = []
  } finally {
    loading.value = false
  }
}

function search() {
  pagination.current = 1
  loadDocuments()
}

function resetQuery() {
  query.keyword = ''
  query.status = undefined
  search()
}

function onTableChange(pg) {
  pagination.current = pg.current
  pagination.pageSize = pg.pageSize
  loadDocuments()
}

// ------- 上传 -------
async function customUpload({ file, onSuccess, onError }) {
  if (file.size > 20 * 1024 * 1024) {
    message.error(`${file.name} 超过 20MB，无法上传`)
    onError?.(new Error('文件过大'))
    return
  }
  const formData = new FormData()
  formData.append('kb_id', String(kbId))
  formData.append('file', file)
  uploading.value = true
  try {
    const doc = await uploadKnowledgeDocument(formData)
    message.success(`${file.name} 上传成功，切分为 ${doc.chunk_count} 个片段`)
    onSuccess?.(doc)
    loadDocuments()
    loadKb()
  } catch (error) {
    onError?.(error)
  } finally {
    uploading.value = false
  }
}

// ------- 重新入库 / 删除 -------
async function handleReindex(record) {
  const doc = await reindexKnowledgeDocument(record.id)
  message.success(`重新入库完成，共 ${doc.chunk_count} 个片段`)
  loadDocuments()
  loadKb()
}

async function batchReindex() {
  if (!selectedRows.value.length) return
  batchLoading.value = true
  try {
    for (const record of selectedRows.value) {
      await reindexKnowledgeDocument(record.id)
    }
    message.success(`已重新入库 ${selectedRows.value.length} 篇文档`)
    loadDocuments()
    loadKb()
  } finally {
    batchLoading.value = false
  }
}

async function handleDelete(record) {
  await deleteKnowledgeDocument(record.id)
  message.success('文档已删除')
  if (documents.value.length === 1 && pagination.current > 1) {
    pagination.current -= 1
  }
  loadDocuments()
  loadKb()
}

// ------- 原文预览 -------
const previewOpen = ref(false)
const previewLoading = ref(false)
const previewData = ref(null)
const previewTitle = ref('')
const previewError = ref('')

async function openPreview(record) {
  previewTitle.value = record.doc_name
  previewData.value = null
  previewError.value = ''
  previewOpen.value = true
  previewLoading.value = true
  try {
    previewData.value = await previewKnowledgeDocument(record.id)
  } catch (error) {
    previewError.value = error.response?.data?.detail || '预览失败，请稍后重试'
  } finally {
    previewLoading.value = false
  }
}

// ------- 分片预览 -------
const chunksOpen = ref(false)
const chunksLoading = ref(false)
const chunks = ref([])
const chunksTitle = ref('分片预览')
const highlightChunkId = ref(null)

async function openChunks(record, chunkId = null) {
  chunksTitle.value = `分片预览 · ${record.doc_name}`
  chunks.value = []
  highlightChunkId.value = chunkId
  chunksOpen.value = true
  chunksLoading.value = true
  try {
    chunks.value = await listKnowledgeChunks(record.id)
    if (chunkId) {
      await nextTick()
      document.querySelector('.chunk-highlight')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  } finally {
    chunksLoading.value = false
  }
}

// 从 AI 问答的引用跳过来时，自动打开对应文档的分片
async function openCitationFromQuery() {
  const docId = Number(route.query.doc_id)
  if (!docId) return
  const chunkId = route.query.chunk_id ? Number(route.query.chunk_id) : null
  try {
    const data = await listKnowledgeDocuments({ kb_id: kbId, page: 1, size: 100 })
    const record = data.items.find((item) => item.id === docId)
    if (record) openChunks(record, chunkId)
  } catch (error) {
    /* 找不到就静默忽略 */
  }
}

onMounted(async () => {
  loadKb().catch(() => {})
  await loadDocuments()
  openCitationFromQuery()
})
</script>

<style scoped>
.upload-card {
  margin-bottom: 16px;
}

.uploader :deep(.ant-upload-drag) {
  border-radius: 12px;
  border-style: dashed;
  transition: border-color 0.2s ease, background 0.2s ease;
}

.uploader :deep(.ant-upload-drag:hover) {
  border-color: var(--rm-primary);
  background: var(--rm-primary-soft);
}

.list-card {
  min-height: 480px;
}

.file-badge {
  display: inline-block;
  min-width: 42px;
  text-align: center;
  padding: 1px 6px;
  border-radius: 6px;
  font-size: 11px;
  text-transform: uppercase;
  color: #fff;
  background: #64748b;
}

.type-pdf {
  background: #ef4444;
}
.type-docx {
  background: #2563eb;
}
.type-txt {
  background: #64748b;
}
.type-md {
  background: #7c3aed;
}

.uploader-name {
  margin-left: 6px;
  font-size: 12px;
  color: var(--rm-text-secondary);
}

.preview-tip {
  margin-bottom: 12px;
}

.preview-body {
  white-space: pre-wrap;
  line-height: 1.9;
  color: var(--rm-text-secondary);
  font-size: 13px;
}

.chunk-card {
  margin-bottom: 12px;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.chunk-highlight {
  border-color: #f59e0b !important;
  box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.16);
}

.chunk-content {
  white-space: pre-wrap;
  line-height: 1.8;
  color: var(--rm-text);
  font-size: 13px;
}
</style>
