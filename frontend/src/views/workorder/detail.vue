<template>
  <div class="system-page">
    <PageHeader
      :title="order ? order.title : '工单详情'"
      :description="order ? `工单号 ${order.work_no} · 创建于 ${formatTime(order.created_at)}` : '加载中…'"
      :icon="CustomerServiceOutlined"
      back
      :breadcrumb="[
        { title: '首页', path: '/dashboard' },
        { title: '工单', path: '/workorder' },
        { title: '工单详情' },
      ]"
    >
      <template #tag>
        <a-tag v-if="order" :color="statusMeta.color">
          <component :is="statusMeta.icon" />
          {{ statusMeta.text }}
        </a-tag>
        <a-tag v-if="order" :color="priorityMeta.color">
          <component :is="priorityMeta.icon" />
          {{ priorityMeta.text }}优先级
        </a-tag>
      </template>
      <template #extra>
        <a-space v-if="order" wrap>
          <a-button size="small" @click="exportOrder"><DownloadOutlined /> 导出</a-button>
          <a-button size="small" @click="printOrder"><PrinterOutlined /> 打印</a-button>
          <a-button v-if="showStart" type="primary" size="small" @click="openStatus('processing')">开始处理</a-button>
          <a-button v-if="showResolve" type="primary" size="small" @click="openStatus('resolved')">处理完成</a-button>
          <a-button v-if="showClose" type="primary" size="small" @click="openStatus('closed')">关闭工单</a-button>
          <a-button v-if="canAssign && canAssignPerson" size="small" @click="openAssign">指派处理人</a-button>
          <a-button v-if="canAssign && canCancel" danger size="small" @click="openStatus('cancelled')">取消工单</a-button>
        </a-space>
      </template>
    </PageHeader>

    <a-spin :spinning="loading">
      <a-row v-if="order" :gutter="[16, 16]">
        <a-col :xs="24" :xl="16">
          <a-card title="工单信息" size="small">
            <a-descriptions bordered :column="3" size="middle">
              <a-descriptions-item label="工单号">{{ order.work_no }}</a-descriptions-item>
              <a-descriptions-item label="工单类型">{{ typeMeta.text }}</a-descriptions-item>
              <a-descriptions-item label="优先级">
                <a-tag :color="priorityMeta.color">{{ priorityMeta.text }}</a-tag>
              </a-descriptions-item>
              <a-descriptions-item label="客户">{{ order.customer_name || '-' }}</a-descriptions-item>
              <a-descriptions-item label="关联商品">{{ order.goods_name || '-' }}</a-descriptions-item>
              <a-descriptions-item label="门店">{{ order.store_name || '-' }}</a-descriptions-item>
              <a-descriptions-item label="创建人">{{ order.creator_name || '-' }}</a-descriptions-item>
              <a-descriptions-item label="处理人">{{ order.assignee_name || '未指派' }}</a-descriptions-item>
              <a-descriptions-item label="创建时间">{{ formatTime(order.created_at) }}</a-descriptions-item>
              <a-descriptions-item label="期望完成">{{ formatTime(order.expect_at) }}</a-descriptions-item>
              <a-descriptions-item label="完成时间">{{ formatTime(order.finished_at) }}</a-descriptions-item>
              <a-descriptions-item label="最近更新">{{ formatTime(order.updated_at) }}</a-descriptions-item>
            </a-descriptions>

            <div class="block-title">问题描述</div>
            <div class="content-box">{{ order.content || '暂无描述' }}</div>
          </a-card>

          <a-card title="工单流转时间线" size="small" class="section-gap">
            <a-empty v-if="!flows.length" description="暂无流转记录" />
            <a-timeline v-else class="flow-timeline">
              <a-timeline-item v-for="flow in flows" :key="flow.id" :color="flowColor(flow.action)">
                <template #dot>
                  <span class="flow-dot" :style="{ background: flowColor(flow.action) }">
                    <component :is="flowIcon(flow.action)" />
                  </span>
                </template>
                <div class="flow-card">
                  <div class="flow-head">
                    <span class="flow-action">{{ actionText(flow.action) }}</span>
                    <a-tag v-if="flow.to_status" :color="statusMetaOf(flow.to_status).color" class="flow-status">
                      {{ statusMetaOf(flow.to_status).text }}
                    </a-tag>
                    <span class="muted flow-time">{{ formatTime(flow.created_at) }}</span>
                  </div>
                  <div class="flow-meta">
                    {{ flow.operator_name || '系统' }}
                    <span v-if="flow.from_status">
                      · {{ statusLabel(flow.from_status) }} → {{ statusLabel(flow.to_status) }}
                    </span>
                  </div>
                  <div v-if="flow.remark" class="flow-remark">{{ flow.remark }}</div>
                </div>
              </a-timeline-item>
            </a-timeline>
          </a-card>

          <a-card title="内部留言" size="small" class="section-gap">
            <template #extra>
              <span class="muted">共 {{ comments.length }} 条</span>
            </template>

            <a-spin :spinning="commentLoading">
              <a-empty v-if="!comments.length" description="还没有留言，沟通记录写在这里，同事都能看到" :image-style="{ height: '44px' }" />
              <div v-for="item in comments" :key="item.id" class="comment-item">
                <a-avatar :size="34" :style="{ background: avatarColor(item.user_name || '?') }">
                  {{ (item.user_name || '?').slice(0, 1) }}
                </a-avatar>
                <div class="comment-main">
                  <div class="comment-head">
                    <b>{{ item.user_name || '同事' }}</b>
                    <span v-if="item.user_department" class="muted">{{ item.user_department }}</span>
                    <span class="muted comment-time">{{ formatTime(item.created_at) }}</span>
                  </div>
                  <div class="comment-content">{{ item.content }}</div>
                  <a v-if="item.has_attachment" class="comment-attach" @click="downloadAttachment(item)">
                    <PaperClipOutlined /> {{ item.attachment_name || '附件' }}
                  </a>
                </div>
              </div>
            </a-spin>

            <div class="comment-editor">
              <a-textarea
                v-model:value="newComment"
                :rows="3"
                :maxlength="500"
                show-count
                placeholder="写下处理进展、和同事同步的信息…"
              />
              <div class="editor-actions">
                <a-upload :before-upload="beforeUpload" :show-upload-list="false" :max-count="1">
                  <a-button size="small"><PaperClipOutlined /> 添加附件</a-button>
                </a-upload>
                <span v-if="attachmentFile" class="attach-chip">
                  {{ attachmentFile.name }}
                  <CloseOutlined class="attach-remove" @click="attachmentFile = null" />
                </span>
                <a-button type="primary" size="small" :loading="commentSaving" :disabled="!newComment.trim() && !attachmentFile" @click="submitComment">
                  <SendOutlined /> 发送留言
                </a-button>
              </div>
            </div>
          </a-card>
        </a-col>

        <a-col :xs="24" :xl="8">
          <a-card title="处理进度" size="small">
            <div class="status-steps">
              <div v-for="step in statusSteps" :key="step.value" class="status-step" :class="{ done: step.done, current: step.current }">
                <span class="step-dot"><component :is="step.icon" /></span>
                <div>
                  <div class="step-title">{{ step.label }}</div>
                  <div class="step-desc">{{ step.desc }}</div>
                </div>
              </div>
            </div>
          </a-card>

          <a-card title="快捷操作" size="small" class="section-gap">
            <a-space direction="vertical" style="width: 100%">
              <a-button block v-if="showStart" type="primary" @click="openStatus('processing')">
                <PlayCircleOutlined /> 开始处理
              </a-button>
              <a-button block v-if="showResolve" type="primary" @click="openStatus('resolved')">
                <CheckCircleOutlined /> 标记已解决
              </a-button>
              <a-button block v-if="showClose" type="primary" @click="openStatus('closed')">
                <LockOutlined /> 关闭工单
              </a-button>
              <a-button block v-if="canAssign && canAssignPerson" @click="openAssign">
                <UserSwitchOutlined /> 指派处理人
              </a-button>
              <a-button block danger v-if="canAssign && canCancel" @click="openStatus('cancelled')">
                <StopOutlined /> 取消工单
              </a-button>
              <a-button block @click="router.push('/workorder')">
                <ArrowLeftOutlined /> 返回工单列表
              </a-button>
            </a-space>
          </a-card>

          <a-card title="当前处理人" size="small" class="section-gap">
            <div class="assignee-box">
              <a-avatar :size="42" :style="{ background: avatarColor(order.assignee_name || '未') }">
                {{ (order.assignee_name || '未').slice(0, 1) }}
              </a-avatar>
              <div>
                <div class="assignee-name">{{ order.assignee_name || '未指派' }}</div>
                <div class="muted">{{ order.store_name || '未关联门店' }}</div>
              </div>
            </div>
          </a-card>
        </a-col>
      </a-row>
    </a-spin>

    <a-modal v-model:open="statusOpen" :title="`确认${statusText(statusTarget)}？`" :confirm-loading="saving" @ok="submitStatus">
      <a-form layout="vertical">
        <a-form-item label="处理说明（选填）">
          <a-textarea v-model:value="statusRemark" :rows="3" placeholder="记录这次操作的原因或结果" />
        </a-form-item>
      </a-form>
    </a-modal>

    <a-modal v-model:open="assignOpen" title="指派处理人" :confirm-loading="saving" @ok="submitAssign">
      <a-form layout="vertical">
        <a-form-item label="处理人">
          <a-select v-model:value="assigneeId" placeholder="选择一位同事" :options="userOptions" show-search option-filter-prop="label" />
        </a-form-item>
        <a-form-item label="指派说明（选填）">
          <a-textarea v-model:value="assignRemark" :rows="2" />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowLeftOutlined,
  ArrowUpOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CloseOutlined,
  CustomerServiceOutlined,
  DownloadOutlined,
  ExclamationCircleOutlined,
  LockOutlined,
  MinusOutlined,
  PaperClipOutlined,
  PlayCircleOutlined,
  PrinterOutlined,
  SendOutlined,
  StopOutlined,
  SyncOutlined,
  ThunderboltOutlined,
  UserSwitchOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { useUserStore } from '@/stores/user'
import {
  assignWorkOrder,
  createWorkOrderComment,
  getWorkOrder,
  getWorkOrderFlows,
  getWorkOrderOptions,
  listWorkOrderComments,
  updateWorkOrderStatus,
} from '@/api/modules'
import request from '@/api/request'
import { exportExcel } from '@/utils/exportExcel'
import { avatarColor, formatTime } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const orderId = Number(route.params.id)

const order = ref(null)
const flows = ref([])
const comments = ref([])
const loading = ref(false)
const saving = ref(false)

const STATUS_META = {
  pending: { text: '待处理', color: 'orange', icon: ClockCircleOutlined },
  processing: { text: '处理中', color: 'blue', icon: SyncOutlined },
  resolved: { text: '已解决', color: 'green', icon: CheckCircleOutlined },
  closed: { text: '已关闭', color: 'default', icon: LockOutlined },
  cancelled: { text: '已取消', color: 'red', icon: ExclamationCircleOutlined },
}
const TYPE_LABELS = { return: '退货', exchange: '换货', repair: '维修', complaint: '投诉', other: '其他' }
const PRIORITY_META = {
  low: { text: '低', color: 'default', icon: MinusOutlined },
  normal: { text: '普通', color: 'blue', icon: MinusOutlined },
  high: { text: '高', color: 'volcano', icon: ArrowUpOutlined },
  urgent: { text: '紧急', color: 'red', icon: ThunderboltOutlined },
}
const ACTION_LABELS = {
  create: '创建工单',
  assign: '指派工单',
  process: '开始处理',
  resolve: '处理完成',
  close: '关闭工单',
  cancel: '取消工单',
}
const ACTION_COLORS = {
  create: '#2563eb',
  assign: '#7c3aed',
  process: '#0ea5e9',
  resolve: '#16a34a',
  close: '#16a34a',
  cancel: '#ef4444',
}
const ACTION_ICONS = {
  create: CustomerServiceOutlined,
  assign: UserSwitchOutlined,
  process: PlayCircleOutlined,
  resolve: CheckCircleOutlined,
  close: LockOutlined,
  cancel: StopOutlined,
}

function statusMetaOf(value) {
  return STATUS_META[value] || { text: value, color: 'default' }
}

const statusMeta = computed(() => ({
  text: STATUS_META[order.value?.status]?.text || '-',
  color: STATUS_META[order.value?.status]?.color || 'default',
  icon: STATUS_META[order.value?.status]?.icon || ClockCircleOutlined,
}))
const typeMeta = computed(() => ({ text: TYPE_LABELS[order.value?.work_type] || '-' }))
const priorityMeta = computed(() => ({
  text: PRIORITY_META[order.value?.priority]?.text || '-',
  color: PRIORITY_META[order.value?.priority]?.color || 'default',
  icon: PRIORITY_META[order.value?.priority]?.icon || MinusOutlined,
}))

const statusSteps = computed(() => {
  const current = order.value?.status
  const steps = [
    { value: 'pending', label: '待处理', desc: '工单已创建，等待受理', icon: ClockCircleOutlined },
    { value: 'processing', label: '处理中', desc: '已指派处理人，正在跟进', icon: SyncOutlined },
    { value: 'resolved', label: '已解决', desc: '问题处理完成，待确认关闭', icon: CheckCircleOutlined },
    { value: 'closed', label: '已关闭', desc: '工单归档完成', icon: LockOutlined },
  ]
  const index = steps.findIndex((step) => step.value === current)
  return steps.map((step, stepIndex) => ({
    ...step,
    done: current === 'cancelled' ? false : stepIndex < index,
    current: stepIndex === index,
  }))
})

const canAssign = computed(() => userStore.hasPermission('workorder:assign'))
const canClose = computed(() => userStore.hasPermission('workorder:close'))
const currentStatus = computed(() => order.value?.status)
const showStart = computed(() => canAssign.value && currentStatus.value === 'pending')
const showResolve = computed(() => canAssign.value && currentStatus.value === 'processing')
const showClose = computed(() => canClose.value && currentStatus.value === 'resolved')
const canCancel = computed(() => ['pending', 'processing'].includes(currentStatus.value))
const canAssignPerson = computed(() => !['closed', 'cancelled'].includes(currentStatus.value))

function statusLabel(value) {
  return value ? STATUS_META[value]?.text || value : '—'
}
function statusText(value) {
  return STATUS_META[value]?.text || value
}
function actionText(value) {
  return ACTION_LABELS[value] || value
}
function flowColor(value) {
  return ACTION_COLORS[value] || '#2563eb'
}
function flowIcon(value) {
  return ACTION_ICONS[value] || CustomerServiceOutlined
}

async function loadOrder() {
  loading.value = true
  try {
    order.value = await getWorkOrder(orderId)
  } finally {
    loading.value = false
  }
}

async function loadFlows() {
  flows.value = await getWorkOrderFlows(orderId)
}

// ------- 状态变更 -------
const statusOpen = ref(false)
const statusTarget = ref('')
const statusRemark = ref('')

function openStatus(target) {
  statusTarget.value = target
  statusRemark.value = ''
  statusOpen.value = true
}

async function submitStatus() {
  saving.value = true
  try {
    order.value = await updateWorkOrderStatus(orderId, {
      status: statusTarget.value,
      remark: statusRemark.value || undefined,
    })
    statusOpen.value = false
    message.success('工单状态已更新')
    loadFlows()
  } finally {
    saving.value = false
  }
}

// ------- 指派 -------
const assignOpen = ref(false)
const assigneeId = ref(undefined)
const assignRemark = ref('')
const userOptions = ref([])

async function openAssign() {
  if (!userOptions.value.length) {
    const data = await getWorkOrderOptions()
    userOptions.value = (data.users || []).map((item) => ({
      value: item.id,
      label: `${item.name}（${item.username}）`,
    }))
  }
  assigneeId.value = order.value?.assignee_id || undefined
  assignRemark.value = ''
  assignOpen.value = true
}

async function submitAssign() {
  if (!assigneeId.value) {
    message.warning('请选择处理人')
    return
  }
  saving.value = true
  try {
    order.value = await assignWorkOrder(orderId, {
      assignee_id: assigneeId.value,
      remark: assignRemark.value || undefined,
    })
    assignOpen.value = false
    message.success('已指派处理人')
    loadFlows()
  } finally {
    saving.value = false
  }
}

// ------- 内部留言 -------
const commentLoading = ref(false)
const commentSaving = ref(false)
const newComment = ref('')
const attachmentFile = ref(null)

async function loadComments() {
  commentLoading.value = true
  try {
    comments.value = await listWorkOrderComments(orderId)
  } finally {
    commentLoading.value = false
  }
}

function beforeUpload(file) {
  if (file.size > 10 * 1024 * 1024) {
    message.error('附件不能超过 10MB')
    return false
  }
  attachmentFile.value = file
  return false
}

async function submitComment() {
  const content = newComment.value.trim()
  if (!content && !attachmentFile.value) {
    message.warning('写点内容或加个附件再发送吧')
    return
  }
  const formData = new FormData()
  formData.append('content', content)
  if (attachmentFile.value) formData.append('file', attachmentFile.value)
  commentSaving.value = true
  try {
    await createWorkOrderComment(orderId, formData)
    message.success('留言已发送')
    newComment.value = ''
    attachmentFile.value = null
    loadComments()
  } finally {
    commentSaving.value = false
  }
}

async function downloadAttachment(item) {
  const blob = await request.get(`/workorder/comments/${item.id}/attachment`, { responseType: 'blob' })
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = item.attachment_name || '附件'
  link.click()
  window.URL.revokeObjectURL(url)
}

// ------- 导出 / 打印 -------
function exportOrder() {
  const columns = [
    { title: '工单号', key: 'work_no' },
    { title: '标题', key: 'title' },
    { title: '类型', key: 'work_type', exportValue: () => typeMeta.value.text },
    { title: '优先级', key: 'priority', exportValue: () => priorityMeta.value.text },
    { title: '状态', key: 'status', exportValue: () => statusMeta.value.text },
    { title: '客户', key: 'customer_name' },
    { title: '商品', key: 'goods_name' },
    { title: '门店', key: 'store_name' },
    { title: '创建人', key: 'creator_name' },
    { title: '处理人', key: 'assignee_name' },
    { title: '创建时间', key: 'created_at', exportValue: () => formatTime(order.value.created_at) },
    { title: '完成时间', key: 'finished_at', exportValue: () => formatTime(order.value.finished_at) },
    { title: '问题描述', key: 'content' },
  ]
  exportExcel({ columns, rows: [order.value], filename: `工单_${order.value.work_no}` })
  message.success('工单已导出')
}

function printOrder() {
  const flowHtml = flows.value
    .map(
      (flow) => `
        <div class="flow">
          <div class="flow-title">${actionText(flow.action)} · ${statusLabel(flow.from_status)} → ${statusLabel(flow.to_status)}</div>
          <div class="muted">${flow.operator_name || '系统'} · ${formatTime(flow.created_at)}</div>
          ${flow.remark ? `<div class="remark">${flow.remark}</div>` : ''}
        </div>`,
    )
    .join('')
  const commentHtml = comments.value
    .map(
      (item) => `
        <div class="comment">
          <div><b>${item.user_name || '同事'}</b> <span class="muted">${formatTime(item.created_at)}</span></div>
          <div>${item.content}</div>
        </div>`,
    )
    .join('')
  const html = `<!doctype html><html><head><meta charset="utf-8"><title>工单 ${order.value.work_no}</title>
    <style>
      body{font-family:"Microsoft YaHei",sans-serif;color:#1f2937;padding:32px;}
      h1{font-size:20px;margin-bottom:4px;} h2{font-size:15px;margin:24px 0 10px;border-left:4px solid #2563eb;padding-left:8px;}
      table{width:100%;border-collapse:collapse;font-size:13px;}
      td{border:1px solid #e5e7eb;padding:8px 10px;} td.label{background:#f8fafc;width:110px;color:#64748b;}
      .flow,.comment{border-bottom:1px dashed #e5e7eb;padding:8px 0;font-size:13px;}
      .flow-title{font-weight:600;} .muted{color:#94a3b8;font-size:12px;} .remark{margin-top:4px;color:#475569;}
      .badge{display:inline-block;padding:2px 10px;border-radius:999px;background:#eff6ff;color:#2563eb;font-size:12px;}
    </style></head><body>
      <h1>${order.value.title}</h1>
      <div class="muted">工单号 ${order.value.work_no} · <span class="badge">${statusMeta.value.text}</span></div>
      <h2>基本信息</h2>
      <table>
        <tr><td class="label">工单类型</td><td>${typeMeta.value.text}</td><td class="label">优先级</td><td>${priorityMeta.value.text}</td></tr>
        <tr><td class="label">客户</td><td>${order.value.customer_name || '-'}</td><td class="label">商品</td><td>${order.value.goods_name || '-'}</td></tr>
        <tr><td class="label">门店</td><td>${order.value.store_name || '-'}</td><td class="label">处理人</td><td>${order.value.assignee_name || '未指派'}</td></tr>
        <tr><td class="label">创建人</td><td>${order.value.creator_name || '-'}</td><td class="label">创建时间</td><td>${formatTime(order.value.created_at)}</td></tr>
      </table>
      <h2>问题描述</h2><div>${order.value.content || '暂无描述'}</div>
      <h2>流转记录</h2>${flowHtml || '<div class="muted">暂无记录</div>'}
      <h2>内部留言</h2>${commentHtml || '<div class="muted">暂无留言</div>'}
    </body></html>`
  const printWindow = window.open('', '_blank', 'width=900,height=700')
  if (!printWindow) {
    message.warning('浏览器拦截了打印窗口，请允许弹出窗口后重试')
    return
  }
  printWindow.document.write(html)
  printWindow.document.close()
  printWindow.focus()
  printWindow.print()
}

onMounted(() => {
  loadOrder()
  loadFlows()
  loadComments()
})
</script>

<style scoped>
.block-title {
  margin: 18px 0 8px;
  font-weight: 600;
  color: var(--rm-text);
}

.content-box {
  white-space: pre-wrap;
  line-height: 1.85;
  color: var(--rm-text-secondary);
  background: var(--rm-card-soft);
  border-radius: 10px;
  padding: 14px 16px;
}

.flow-timeline {
  padding-top: 8px;
}

.flow-dot {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 13px;
  box-shadow: 0 0 0 4px var(--rm-card);
}

.flow-card {
  background: var(--rm-card-soft);
  border-radius: 10px;
  padding: 10px 14px;
}

.flow-head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.flow-action {
  font-weight: 600;
  color: var(--rm-text);
}

.flow-status {
  margin: 0;
}

.flow-time {
  margin-left: auto;
}

.flow-meta {
  margin-top: 4px;
  font-size: 12px;
  color: var(--rm-text-secondary);
}

.flow-remark {
  margin-top: 6px;
  color: var(--rm-text-secondary);
  font-size: 13px;
}

.comment-item {
  display: flex;
  gap: 10px;
  padding: 12px 0;
  border-bottom: 1px dashed var(--rm-border-weak);
}

.comment-main {
  flex: 1;
  min-width: 0;
}

.comment-head {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.comment-head b {
  font-size: 13px;
  color: var(--rm-text);
}

.comment-time {
  margin-left: auto;
}

.comment-content {
  margin-top: 4px;
  white-space: pre-wrap;
  line-height: 1.7;
  color: var(--rm-text-secondary);
  font-size: 13px;
}

.comment-attach {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 6px;
  font-size: 12px;
  color: var(--rm-primary);
  background: var(--rm-primary-soft);
  border-radius: 999px;
  padding: 2px 10px;
}

.comment-editor {
  margin-top: 14px;
}

.editor-actions {
  margin-top: 10px;
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.attach-chip {
  font-size: 12px;
  color: var(--rm-text-secondary);
  background: var(--rm-card-soft);
  border-radius: 999px;
  padding: 3px 10px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.attach-remove {
  cursor: pointer;
  color: var(--rm-text-muted);
}

.status-steps {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.status-step {
  display: flex;
  gap: 10px;
  opacity: 0.55;
}

.status-step.done,
.status-step.current {
  opacity: 1;
}

.step-dot {
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: var(--rm-card-soft);
  color: var(--rm-text-muted);
}

.status-step.done .step-dot {
  background: rgba(22, 163, 74, 0.15);
  color: #16a34a;
}

.status-step.current .step-dot {
  background: linear-gradient(135deg, #2563eb, #60a5fa);
  color: #fff;
  box-shadow: 0 6px 16px rgba(37, 99, 235, 0.32);
}

.step-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--rm-text);
}

.step-desc {
  font-size: 12px;
  color: var(--rm-text-muted);
  margin-top: 2px;
}

.assignee-box {
  display: flex;
  align-items: center;
  gap: 12px;
}

.assignee-name {
  font-weight: 600;
  color: var(--rm-text);
}
</style>
