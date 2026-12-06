<template>
  <div class="system-page">
    <PageHeader
      title="售后工单"
      description="从受理、派单到解决全程留痕，支持按「我的待办 / 紧急 / 超时」快速筛选。"
      :icon="CustomerServiceOutlined"
    >
      <template #extra>
        <a-button v-if="canCreate" type="primary" @click="openCreate">
          <PlusOutlined /> 新建工单
        </a-button>
      </template>
    </PageHeader>

    <a-card>
      <div class="quick-filter">
        <span class="filter-label">快捷筛选</span>
        <a-space wrap>
          <a-button
            v-for="item in quickFilters"
            :key="item.key"
            size="small"
            :type="quick === item.key ? 'primary' : 'default'"
            @click="applyQuick(item.key)"
          >
            <component :is="item.icon" />
            {{ item.label }}
          </a-button>
        </a-space>
      </div>

      <a-form layout="inline" class="filter-bar">
        <a-form-item label="关键字">
          <a-input v-model:value="query.keyword" placeholder="工单号 / 标题" allow-clear @press-enter="search" />
        </a-form-item>
        <a-form-item label="状态">
          <a-select v-model:value="query.status" style="width: 120px" allow-clear placeholder="全部" :options="STATUS_OPTIONS" />
        </a-form-item>
        <a-form-item label="类型">
          <a-select v-model:value="query.work_type" style="width: 120px" allow-clear placeholder="全部" :options="TYPE_OPTIONS" />
        </a-form-item>
        <a-form-item label="优先级">
          <a-select v-model:value="query.priority" style="width: 110px" allow-clear placeholder="全部" :options="PRIORITY_OPTIONS" />
        </a-form-item>
        <a-form-item>
          <a-space>
            <a-button type="primary" @click="search"><SearchOutlined /> 查询</a-button>
            <a-button @click="resetQuery">重置</a-button>
          </a-space>
        </a-form-item>
      </a-form>

      <TableToolbar
        v-model:visibleKeys="visibleKeys"
        :columns="columns"
        :selected-count="selectedRowKeys.length"
        :export-rows="exportRows"
        export-name="售后工单"
      >
        <template #batch>
          <a-button v-if="selectedRowKeys.length" size="small" @click="clearSelection">
            清空选择
          </a-button>
        </template>
        <template #right>
          <a-button size="small" @click="loadData"><ReloadOutlined /> 刷新</a-button>
        </template>
      </TableToolbar>

      <a-table
        :columns="filteredColumns"
        :data-source="rows"
        :loading="loading"
        :pagination="pagination"
        :row-selection="{ selectedRowKeys, onChange: onSelectChange }"
        :scroll="{ x: 1250 }"
        row-key="id"
        size="middle"
        @change="onTableChange"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'work_no'">
            <a @click="goDetail(record)">{{ record.work_no }}</a>
          </template>
          <template v-else-if="column.key === 'work_type'">
            <a-tag :color="typeMeta(record.work_type).color">{{ typeMeta(record.work_type).text }}</a-tag>
          </template>
          <template v-else-if="column.key === 'priority'">
            <a-tag :color="priorityMeta(record.priority).color">
              <component :is="priorityMeta(record.priority).icon" />
              {{ priorityMeta(record.priority).text }}
            </a-tag>
          </template>
          <template v-else-if="column.key === 'status'">
            <a-tag :color="statusMeta(record.status).color">
              <component :is="statusMeta(record.status).icon" />
              {{ statusMeta(record.status).text }}
            </a-tag>
          </template>
          <template v-else-if="column.key === 'overdue'">
            <a-tag v-if="isOverdue(record)" color="red"><ClockCircleOutlined /> 已超时</a-tag>
            <span v-else class="muted">-</span>
          </template>
          <template v-else-if="column.key === 'created_at'">
            {{ formatTime(record.created_at) }}
          </template>
          <template v-else-if="column.key === 'action'">
            <a-space>
              <a @click="goDetail(record)">详情</a>
            </a-space>
          </template>
        </template>
      </a-table>
    </a-card>

    <a-modal
      v-model:open="modalOpen"
      title="新建售后工单"
      :confirm-loading="saving"
      width="640px"
      destroy-on-close
      @ok="submitForm"
    >
      <a-form ref="formRef" :model="form" :rules="rules" :label-col="{ span: 5 }" :wrapper-col="{ span: 18 }">
        <a-form-item label="工单标题" name="title">
          <a-input v-model:value="form.title" placeholder="一句话描述顾客问题" />
        </a-form-item>
        <a-form-item label="工单类型" name="work_type">
          <a-select v-model:value="form.work_type" :options="TYPE_OPTIONS" />
        </a-form-item>
        <a-form-item label="优先级" name="priority">
          <a-select v-model:value="form.priority" :options="PRIORITY_OPTIONS" />
        </a-form-item>
        <a-form-item label="客户" name="customer_id">
          <a-select
            v-model:value="form.customer_id"
            show-search
            allow-clear
            option-filter-prop="label"
            placeholder="搜索客户姓名/手机号"
            :options="customerOptions"
            @change="onCustomerChange"
          />
        </a-form-item>
        <a-form-item label="关联商品" name="goods_id">
          <a-select
            v-model:value="form.goods_id"
            show-search
            allow-clear
            option-filter-prop="label"
            placeholder="搜索商品名称/编码"
            :options="goodsOptions"
          />
        </a-form-item>
        <a-form-item label="门店" name="store_id">
          <a-select v-model:value="form.store_id" allow-clear placeholder="默认取客户归属门店" :options="storeOptions" />
        </a-form-item>
        <a-form-item label="处理人" name="assignee_id">
          <a-select v-model:value="form.assignee_id" allow-clear placeholder="可稍后指派" :options="userOptions" />
        </a-form-item>
        <a-form-item label="问题描述" name="content">
          <a-textarea v-model:value="form.content" :rows="4" :maxlength="500" show-count placeholder="顾客诉求、商品情况、凭证等" />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowUpOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CustomerServiceOutlined,
  ExclamationCircleOutlined,
  FireOutlined,
  MinusOutlined,
  PlusOutlined,
  ReloadOutlined,
  SearchOutlined,
  SyncOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import TableToolbar from '@/components/TableToolbar.vue'
import { useUserStore } from '@/stores/user'
import { createWorkOrder, getWorkOrderOptions, listWorkOrders } from '@/api/modules'
import { formatTime } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const canCreate = computed(() => userStore.hasPermission('workorder:create'))

const STATUS_OPTIONS = [
  { value: 'pending', label: '待处理' },
  { value: 'processing', label: '处理中' },
  { value: 'resolved', label: '已解决' },
  { value: 'closed', label: '已关闭' },
  { value: 'cancelled', label: '已取消' },
]
const TYPE_OPTIONS = [
  { value: 'return', label: '退货' },
  { value: 'exchange', label: '换货' },
  { value: 'repair', label: '维修' },
  { value: 'complaint', label: '投诉' },
  { value: 'other', label: '其他' },
]
const PRIORITY_OPTIONS = [
  { value: 'low', label: '低' },
  { value: 'normal', label: '普通' },
  { value: 'high', label: '高' },
  { value: 'urgent', label: '紧急' },
]

const STATUS_META = {
  pending: { color: 'orange', icon: ClockCircleOutlined },
  processing: { color: 'blue', icon: SyncOutlined },
  resolved: { color: 'green', icon: CheckCircleOutlined },
  closed: { color: 'default', icon: MinusOutlined },
  cancelled: { color: 'red', icon: ExclamationCircleOutlined },
}
const TYPE_COLOR = {
  return: 'purple',
  exchange: 'cyan',
  repair: 'geekblue',
  complaint: 'magenta',
  other: 'default',
}
const PRIORITY_META = {
  low: { color: 'default', icon: MinusOutlined },
  normal: { color: 'blue', icon: MinusOutlined },
  high: { color: 'volcano', icon: ArrowUpOutlined },
  urgent: { color: 'red', icon: ThunderboltOutlined },
}

function statusMeta(value) {
  const item = STATUS_OPTIONS.find((option) => option.value === value)
  return { text: item?.label || value, ...(STATUS_META[value] || { color: 'default', icon: MinusOutlined }) }
}
function typeMeta(value) {
  const item = TYPE_OPTIONS.find((option) => option.value === value)
  return { text: item?.label || value, color: TYPE_COLOR[value] || 'default' }
}
function priorityMeta(value) {
  const item = PRIORITY_OPTIONS.find((option) => option.value === value)
  return { text: item?.label || value, ...(PRIORITY_META[value] || { color: 'default', icon: MinusOutlined }) }
}

function isOverdue(record) {
  if (!record.expect_at) return false
  if (!['pending', 'processing'].includes(record.status)) return false
  return new Date(record.expect_at).getTime() < Date.now()
}

const quickFilters = [
  { key: '', label: '全部工单', icon: CustomerServiceOutlined },
  { key: 'mine', label: '我的待办', icon: CheckCircleOutlined },
  { key: 'urgent', label: '紧急工单', icon: FireOutlined },
  { key: 'overdue', label: '超时工单', icon: ClockCircleOutlined },
]
const quick = ref('')

const columns = [
  { title: '工单号', key: 'work_no', width: 180 },
  { title: '标题', dataIndex: 'title', key: 'title', width: 210, ellipsis: true },
  { title: '类型', key: 'work_type', width: 90 },
  { title: '优先级', key: 'priority', width: 100 },
  { title: '客户', dataIndex: 'customer_name', key: 'customer_name', width: 100 },
  { title: '商品', dataIndex: 'goods_name', key: 'goods_name', width: 130, ellipsis: true },
  { title: '状态', key: 'status', width: 110 },
  { title: '超时', key: 'overdue', width: 95 },
  { title: '处理人', dataIndex: 'assignee_name', key: 'assignee_name', width: 100 },
  { title: '创建时间', key: 'created_at', width: 150 },
  { title: '操作', key: 'action', width: 80, fixed: 'right' },
]

const visibleKeys = ref(columns.map((column) => column.key))
const filteredColumns = computed(() =>
  columns.filter((column) => column.key === 'action' || visibleKeys.value.includes(column.key)),
)

const loading = ref(false)
const rows = ref([])
const query = reactive({ keyword: '', status: undefined, work_type: undefined, priority: undefined })
const pagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0,
  showSizeChanger: true,
  showTotal: (total) => `共 ${total} 条`,
})

const selectedRowKeys = ref([])
const exportRows = computed(() =>
  selectedRowKeys.value.length ? rows.value.filter((row) => selectedRowKeys.value.includes(row.id)) : rows.value,
)

function onSelectChange(keys) {
  selectedRowKeys.value = keys
}

function clearSelection() {
  selectedRowKeys.value = []
}

async function loadData() {
  loading.value = true
  try {
    const data = await listWorkOrders({
      page: pagination.current,
      size: pagination.pageSize,
      keyword: query.keyword || undefined,
      status: query.status || undefined,
      work_type: query.work_type || undefined,
      priority: query.priority || undefined,
      mine: quick.value === 'mine' || undefined,
      urgent: quick.value === 'urgent' || undefined,
      overdue: quick.value === 'overdue' || undefined,
    })
    rows.value = data.items
    pagination.total = data.total
    selectedRowKeys.value = []
  } finally {
    loading.value = false
  }
}

function search() {
  pagination.current = 1
  loadData()
}

function applyQuick(key) {
  quick.value = key
  search()
}

function resetQuery() {
  query.keyword = ''
  query.status = undefined
  query.work_type = undefined
  query.priority = undefined
  quick.value = ''
  search()
}

function onTableChange(pg) {
  pagination.current = pg.current
  pagination.pageSize = pg.pageSize
  loadData()
}

function goDetail(record) {
  router.push(`/workorder/${record.id}`)
}

// ------- 新建工单 -------
const modalOpen = ref(false)
const saving = ref(false)
const formRef = ref(null)
const form = reactive({
  title: '',
  work_type: 'return',
  priority: 'normal',
  customer_id: undefined,
  goods_id: undefined,
  store_id: undefined,
  assignee_id: undefined,
  content: '',
})

const rules = {
  title: [
    { required: true, message: '请输入工单标题' },
    { min: 2, max: 200, message: '标题长度 2-200 个字符' },
  ],
  work_type: [{ required: true, message: '请选择工单类型' }],
}

const customers = ref([])
const customerOptions = computed(() =>
  customers.value.map((item) => ({
    value: item.id,
    label: `${item.name}（${item.phone || item.customer_no}）`,
  })),
)
const goodsOptions = ref([])
const storeOptions = ref([])
const userOptions = ref([])

async function loadOptions() {
  const data = await getWorkOrderOptions()
  customers.value = data.customers || []
  goodsOptions.value = (data.goods || []).map((item) => ({
    value: item.id,
    label: `${item.name}（${item.goods_code}）`,
  }))
  storeOptions.value = (data.stores || []).map((item) => ({ value: item.id, label: item.name }))
  userOptions.value = (data.users || []).map((item) => ({
    value: item.id,
    label: `${item.name}（${item.username}）`,
  }))
}

function onCustomerChange(customerId) {
  const customer = customers.value.find((item) => item.id === customerId)
  if (customer && customer.store_id && !form.store_id) {
    form.store_id = customer.store_id
  }
}

function openCreate() {
  Object.assign(form, {
    title: '',
    work_type: 'return',
    priority: 'normal',
    customer_id: undefined,
    goods_id: undefined,
    store_id: undefined,
    assignee_id: undefined,
    content: '',
  })
  modalOpen.value = true
  loadOptions().catch(() => {})
}

async function submitForm() {
  try {
    await formRef.value.validate()
  } catch (error) {
    return
  }
  saving.value = true
  try {
    await createWorkOrder({
      title: form.title,
      work_type: form.work_type,
      priority: form.priority,
      customer_id: form.customer_id || null,
      goods_id: form.goods_id || null,
      store_id: form.store_id || null,
      assignee_id: form.assignee_id || null,
      content: form.content || null,
    })
    message.success('工单已创建')
    modalOpen.value = false
    search()
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadData()
  loadOptions().catch(() => {})
  if (route.query.create) openCreate()
})
</script>

<style scoped>
.quick-filter {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding: 10px 14px;
  margin-bottom: 14px;
  border-radius: 12px;
  background: var(--rm-card-soft);
}

.filter-label {
  font-size: 12px;
  color: var(--rm-text-muted);
}
</style>
