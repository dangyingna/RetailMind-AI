<template>
  <div class="system-page">
    <PageHeader
      title="库存管理"
      description="按门店跟踪商品库存，低于安全库存会自动标红预警；每次入库/出库都会留下流水。"
      :icon="DatabaseOutlined"
    >
      <template #extra>
        <a-space>
          <a-button size="small" @click="exportStocktake"><FileExcelOutlined /> 导出盘点单</a-button>
          <a-button v-if="canAdjust" type="primary" @click="openCreate"><PlusOutlined /> 新增库存记录</a-button>
        </a-space>
      </template>
    </PageHeader>

    <a-row :gutter="[16, 16]">
      <a-col :xs="12" :sm="6">
        <StatCard title="库存总量" :value="storeSummary.total_quantity || 0" suffix="件" :icon="DatabaseOutlined" tone="blue" />
      </a-col>
      <a-col :xs="12" :sm="6">
        <StatCard title="门店数" :value="storeSummary.store_count || 0" suffix="家" :icon="ShopOutlined" tone="green" />
      </a-col>
      <a-col :xs="12" :sm="6">
        <StatCard
          title="预警商品"
          :value="storeSummary.low_count || 0"
          suffix="项"
          hint="低于安全库存"
          :icon="BellOutlined"
          tone="red"
          clickable
          @click="onlyLow = true"
        />
      </a-col>
      <a-col :xs="12" :sm="6">
        <StatCard title="库存记录" :value="pagination.total || 0" suffix="条" :icon="ProfileOutlined" tone="purple" />
      </a-col>
    </a-row>

    <ChartCard
      title="门店库存对比"
      class="section-gap"
      :option="storeChartOption"
      :height="260"
      :loading="summaryLoading"
      :empty="!storeSummary.stores?.length"
    />

    <a-card class="section-gap">
      <a-tabs v-model:activeKey="activeTab">
        <a-tab-pane key="list" tab="库存列表">
          <a-form layout="inline" class="filter-bar">
            <a-form-item label="关键字">
              <a-input v-model:value="query.keyword" placeholder="商品名称 / 编码" allow-clear @press-enter="search" />
            </a-form-item>
            <a-form-item label="门店">
              <a-select
                v-model:value="query.store_id"
                style="width: 170px"
                allow-clear
                placeholder="全部门店"
                :options="storeOptions"
              />
            </a-form-item>
            <a-form-item>
              <a-space>
                <a-button type="primary" @click="search"><SearchOutlined /> 查询</a-button>
                <a-button @click="resetQuery">重置</a-button>
                <a-checkbox v-model:checked="onlyLow" @change="search">
                  <BellOutlined class="bell" /> 只看预警
                </a-checkbox>
              </a-space>
            </a-form-item>
          </a-form>

          <TableToolbar
            v-model:visibleKeys="visibleKeys"
            :columns="columns"
            :selected-count="selectedRowKeys.length"
            :export-rows="exportRows"
            export-name="库存列表"
          >
            <template #batch>
              <a-button v-if="selectedRowKeys.length" size="small" @click="selectedRowKeys = []">清空选择</a-button>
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
            :row-class-name="rowClassName"
            row-key="id"
            size="middle"
            @change="onTableChange"
          >
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'goods_code'">
                {{ record.goods_code || '-' }}
              </template>
              <template v-else-if="column.key === 'quantity'">
                <span :class="{ 'stock-low': record.quantity < record.safety_stock }">
                  {{ record.quantity }}
                  <BellOutlined v-if="record.quantity < record.safety_stock" class="bell" />
                </span>
              </template>
              <template v-else-if="column.key === 'stock_status'">
                <a-tag :color="record.quantity < record.safety_stock ? 'red' : 'green'">
                  <WarningOutlined v-if="record.quantity < record.safety_stock" />
                  <CheckCircleOutlined v-else />
                  {{ record.quantity < record.safety_stock ? '低于安全库存' : '正常' }}
                </a-tag>
              </template>
              <template v-else-if="column.key === 'updated_at'">
                {{ formatTime(record.updated_at) }}
              </template>
              <template v-else-if="column.key === 'action'">
                <a-space>
                  <a v-if="canAdjust" @click="openAdjust(record)">调整</a>
                  <a @click="goFlows(record)">流水</a>
                </a-space>
              </template>
            </template>
          </a-table>
        </a-tab-pane>

        <a-tab-pane key="flows" tab="变动流水">
          <a-form layout="inline" class="filter-bar">
            <a-form-item label="商品">
              <a-input v-model:value="flowQuery.keyword" placeholder="商品名称 / 编码" allow-clear @press-enter="searchFlows" />
            </a-form-item>
            <a-form-item label="门店">
              <a-select
                v-model:value="flowQuery.store_id"
                style="width: 170px"
                allow-clear
                placeholder="全部门店"
                :options="storeOptions"
              />
            </a-form-item>
            <a-form-item>
              <a-space>
                <a-button type="primary" @click="searchFlows">查询</a-button>
                <a-button @click="resetFlowQuery">重置</a-button>
              </a-space>
            </a-form-item>
          </a-form>

          <TableToolbar
            v-model:visibleKeys="flowVisibleKeys"
            :columns="flowColumns"
            :export-rows="flows"
            export-name="库存变动流水"
            :show-column-setting="true"
          />

          <a-table
            :columns="flowFilteredColumns"
            :data-source="flows"
            :loading="flowLoading"
            :pagination="flowPagination"
            row-key="id"
            size="middle"
            @change="onFlowTableChange"
          >
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'change'">
                <span :class="record.change >= 0 ? 'change-in' : 'change-out'">
                  {{ record.change > 0 ? '+' : '' }}{{ record.change }}
                </span>
              </template>
              <template v-else-if="column.key === 'reason'">
                {{ record.reason || '-' }}
              </template>
              <template v-else-if="column.key === 'created_at'">
                {{ formatTime(record.created_at) }}
              </template>
            </template>
          </a-table>
        </a-tab-pane>
      </a-tabs>
    </a-card>

    <!-- 新增库存记录 -->
    <a-modal
      v-model:open="createOpen"
      title="新增库存记录"
      :confirm-loading="saving"
      width="560px"
      destroy-on-close
      @ok="submitCreate"
    >
      <a-form ref="formRef" :model="form" :rules="rules" :label-col="{ span: 6 }" :wrapper-col="{ span: 16 }">
        <a-form-item label="商品" name="goods_id">
          <a-select
            v-model:value="form.goods_id"
            show-search
            option-filter-prop="label"
            placeholder="搜索商品名称/编码"
            :options="goodsOptions"
          />
        </a-form-item>
        <a-form-item label="门店" name="store_id">
          <a-select v-model:value="form.store_id" placeholder="选择门店" :options="storeOptions" />
        </a-form-item>
        <a-form-item label="入库数量" name="quantity">
          <a-input-number v-model:value="form.quantity" :min="0" :precision="0" style="width: 100%" />
          <div class="hint">正数入库；同一门店同一商品只能建一条记录，之后用「调整」增减</div>
        </a-form-item>
        <a-form-item label="安全库存" name="safety_stock">
          <a-input-number v-model:value="form.safety_stock" :min="0" :precision="0" style="width: 100%" />
          <div class="hint">库存低于这个值时列表会标红并显示铃铛预警</div>
        </a-form-item>
      </a-form>
    </a-modal>

    <!-- 库存调整 -->
    <a-modal
      v-model:open="adjustOpen"
      title="库存调整"
      :confirm-loading="saving"
      width="560px"
      destroy-on-close
      @ok="submitAdjust"
    >
      <a-descriptions bordered :column="2" size="small" class="adjust-info">
        <a-descriptions-item label="商品">{{ adjustTarget?.goods_name || '-' }}</a-descriptions-item>
        <a-descriptions-item label="门店">{{ adjustTarget?.store_name || '-' }}</a-descriptions-item>
        <a-descriptions-item label="当前库存">{{ adjustTarget?.quantity ?? 0 }}</a-descriptions-item>
        <a-descriptions-item label="安全库存">{{ adjustTarget?.safety_stock ?? 0 }}</a-descriptions-item>
      </a-descriptions>

      <a-form :label-col="{ span: 6 }" :wrapper-col="{ span: 16 }">
        <a-form-item label="调整数量">
          <a-input-number v-model:value="adjustForm.change" :precision="0" style="width: 100%" placeholder="正数入库，负数出库" />
          <div class="hint">例如填 20 表示入库 20 件，填 -5 表示出库 5 件</div>
        </a-form-item>
        <a-form-item label="调整后库存">
          <span :class="{ 'stock-low': adjustPreview < 0 }">{{ adjustPreview }}</span>
          <a-tag v-if="adjustPreview < (adjustTarget?.safety_stock || 0)" color="orange" class="preview-tag">
            将低于安全库存
          </a-tag>
        </a-form-item>
        <a-form-item label="调整原因">
          <a-textarea v-model:value="adjustForm.reason" :rows="3" :maxlength="100" placeholder="选填，如 采购入库 / 盘点修正 / 门店调拨" />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import * as echarts from 'echarts'
import {
  BellOutlined,
  CheckCircleOutlined,
  DatabaseOutlined,
  FileExcelOutlined,
  PlusOutlined,
  ProfileOutlined,
  ReloadOutlined,
  SearchOutlined,
  ShopOutlined,
  WarningOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import ChartCard from '@/components/ChartCard.vue'
import TableToolbar from '@/components/TableToolbar.vue'
import { useUserStore } from '@/stores/user'
import {
  adjustInventory,
  createInventory,
  getInventoryOptions,
  getInventoryStoreSummary,
  listInventory,
  listInventoryFlows,
} from '@/api/modules'
import { exportExcel } from '@/utils/exportExcel'
import { formatTime } from '@/utils/format'

const userStore = useUserStore()
const canAdjust = computed(() => userStore.hasPermission('inventory:adjust'))

const activeTab = ref('list')
const onlyLow = ref(false)

const columns = [
  { title: '商品编码', key: 'goods_code', width: 130 },
  { title: '商品名称', dataIndex: 'goods_name', key: 'goods_name', width: 190, ellipsis: true },
  { title: '门店', dataIndex: 'store_name', key: 'store_name', width: 180 },
  { title: '当前库存', key: 'quantity', width: 110 },
  { title: '安全库存', dataIndex: 'safety_stock', key: 'safety_stock', width: 100 },
  { title: '库存状态', key: 'stock_status', width: 140 },
  { title: '更新时间', key: 'updated_at', width: 155 },
  { title: '操作', key: 'action', width: 100, fixed: 'right' },
]

const flowColumns = [
  { title: '商品编码', dataIndex: 'goods_code', key: 'goods_code', width: 120 },
  { title: '商品名称', dataIndex: 'goods_name', key: 'goods_name', width: 180, ellipsis: true },
  { title: '门店', dataIndex: 'store_name', key: 'store_name', width: 160 },
  { title: '变动数量', key: 'change', width: 100 },
  { title: '变动前', dataIndex: 'before_quantity', key: 'before_quantity', width: 90 },
  { title: '变动后', dataIndex: 'after_quantity', key: 'after_quantity', width: 90 },
  { title: '原因', key: 'reason', width: 160, ellipsis: true },
  { title: '操作人', dataIndex: 'operator_name', key: 'operator_name', width: 100 },
  { title: '时间', key: 'created_at', width: 155 },
]

const visibleKeys = ref(columns.map((column) => column.key))
const flowVisibleKeys = ref(flowColumns.map((column) => column.key))
const filteredColumns = computed(() =>
  columns.filter((column) => column.key === 'action' || visibleKeys.value.includes(column.key)),
)
const flowFilteredColumns = computed(() =>
  flowColumns.filter((column) => flowVisibleKeys.value.includes(column.key)),
)

const loading = ref(false)
const flowLoading = ref(false)
const saving = ref(false)
const summaryLoading = ref(false)
const rows = ref([])
const flows = ref([])
const storeSummary = reactive({ stores: [], total_quantity: 0, store_count: 0, low_count: 0 })

const query = reactive({ keyword: '', store_id: undefined })
const flowQuery = reactive({ keyword: '', store_id: undefined })
const pagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0,
  showSizeChanger: true,
  showTotal: (total) => `共 ${total} 条`,
})
const flowPagination = reactive({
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

function rowClassName(record) {
  return record.quantity < record.safety_stock ? 'row-warning' : ''
}

const storeChartOption = computed(() => {
  const stores = storeSummary.stores || []
  return {
    grid: { left: 16, right: 24, top: 30, bottom: 10, containLabel: true },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { top: 0, icon: 'roundRect', itemWidth: 12, itemHeight: 8 },
    xAxis: {
      type: 'category',
      data: stores.map((item) => item.store_name),
      axisLabel: { interval: 0, rotate: stores.length > 6 ? 20 : 0, color: 'rgba(148,163,184,0.95)' },
      axisLine: { lineStyle: { color: 'rgba(148,163,184,0.3)' } },
    },
    yAxis: [
      {
        type: 'value',
        name: '库存总量',
        splitLine: { lineStyle: { color: 'rgba(148,163,184,0.14)' } },
        axisLabel: { color: 'rgba(148,163,184,0.9)' },
        nameTextStyle: { color: 'rgba(148,163,184,0.9)' },
      },
      {
        type: 'value',
        name: '预警数',
        splitLine: { show: false },
        axisLabel: { color: 'rgba(148,163,184,0.9)' },
        nameTextStyle: { color: 'rgba(148,163,184,0.9)' },
      },
    ],
    series: [
      {
        name: '库存总量',
        type: 'bar',
        barWidth: 22,
        data: stores.map((item) => item.total_quantity),
        itemStyle: {
          borderRadius: [8, 8, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#2563eb' },
            { offset: 1, color: '#93c5fd' },
          ]),
        },
      },
      {
        name: '预警数',
        type: 'line',
        yAxisIndex: 1,
        smooth: true,
        symbolSize: 7,
        data: stores.map((item) => item.low_count),
        lineStyle: { color: '#ef4444', width: 2 },
        itemStyle: { color: '#ef4444' },
      },
    ],
  }
})

const storeOptions = ref([])
const goodsOptions = ref([])

async function loadOptions() {
  const data = await getInventoryOptions()
  storeOptions.value = (data.stores || []).map((item) => ({ value: item.id, label: item.name }))
  goodsOptions.value = (data.goods || []).map((item) => ({
    value: item.id,
    label: `${item.name}（${item.goods_code}）`,
  }))
}

async function loadSummary() {
  summaryLoading.value = true
  try {
    Object.assign(storeSummary, await getInventoryStoreSummary())
  } finally {
    summaryLoading.value = false
  }
}

async function loadData() {
  loading.value = true
  try {
    const data = await listInventory({
      page: pagination.current,
      size: pagination.pageSize,
      keyword: query.keyword || undefined,
      store_id: query.store_id || undefined,
      only_low: onlyLow.value || undefined,
    })
    rows.value = data.items
    pagination.total = data.total
    selectedRowKeys.value = []
  } finally {
    loading.value = false
  }
}

async function loadFlows() {
  flowLoading.value = true
  try {
    const data = await listInventoryFlows({
      page: flowPagination.current,
      size: flowPagination.pageSize,
      keyword: flowQuery.keyword || undefined,
      store_id: flowQuery.store_id || undefined,
    })
    flows.value = data.items
    flowPagination.total = data.total
  } finally {
    flowLoading.value = false
  }
}

function search() {
  pagination.current = 1
  loadData()
}

function resetQuery() {
  query.keyword = ''
  query.store_id = undefined
  onlyLow.value = false
  search()
}

function searchFlows() {
  flowPagination.current = 1
  loadFlows()
}

function resetFlowQuery() {
  flowQuery.keyword = ''
  flowQuery.store_id = undefined
  searchFlows()
}

function onTableChange(pg) {
  pagination.current = pg.current
  pagination.pageSize = pg.pageSize
  loadData()
}

function onFlowTableChange(pg) {
  flowPagination.current = pg.current
  flowPagination.pageSize = pg.pageSize
  loadFlows()
}

function goFlows(record) {
  activeTab.value = 'flows'
  flowQuery.keyword = record.goods_code || record.goods_name || ''
  flowQuery.store_id = record.store_id
  flowPagination.current = 1
  loadFlows()
}

function exportStocktake() {
  const data = selectedRowKeys.value.length
    ? rows.value.filter((row) => selectedRowKeys.value.includes(row.id))
    : rows.value
  const stocktakeColumns = [
    { title: '商品编码', key: 'goods_code' },
    { title: '商品名称', key: 'goods_name' },
    { title: '门店', key: 'store_name' },
    { title: '账面库存', key: 'quantity' },
    { title: '安全库存', key: 'safety_stock' },
    {
      title: '库存状态',
      key: 'status',
      exportValue: (row) => (row.quantity < row.safety_stock ? '低于安全库存' : '正常'),
    },
    { title: '盘点数量', key: 'check_quantity', exportValue: () => '' },
    { title: '差异', key: 'diff', exportValue: () => '' },
    { title: '盘点人', key: 'checker', exportValue: () => '' },
  ]
  exportExcel({ columns: stocktakeColumns, rows: data, filename: '库存盘点单', sheetName: '盘点单' })
  message.success(`已导出 ${data.length} 条盘点记录`)
}

// ------- 新增库存 -------
const createOpen = ref(false)
const formRef = ref(null)
const form = reactive({ goods_id: undefined, store_id: undefined, quantity: 0, safety_stock: 0 })

const rules = {
  goods_id: [{ required: true, message: '请选择商品' }],
  store_id: [{ required: true, message: '请选择门店' }],
  quantity: [{ required: true, message: '请填写入库数量' }],
}

function openCreate() {
  Object.assign(form, { goods_id: undefined, store_id: undefined, quantity: 0, safety_stock: 0 })
  createOpen.value = true
}

async function submitCreate() {
  try {
    await formRef.value.validate()
  } catch (error) {
    return
  }
  saving.value = true
  try {
    await createInventory({
      goods_id: form.goods_id,
      store_id: form.store_id,
      quantity: form.quantity ?? 0,
      safety_stock: form.safety_stock ?? 0,
    })
    message.success('库存记录已创建')
    createOpen.value = false
    refreshAll()
  } finally {
    saving.value = false
  }
}

// ------- 库存调整 -------
const adjustOpen = ref(false)
const adjustTarget = ref(null)
const adjustForm = reactive({ change: undefined, reason: '' })

const adjustPreview = computed(() => (adjustTarget.value?.quantity || 0) + (adjustForm.change || 0))

function openAdjust(record) {
  adjustTarget.value = record
  adjustForm.change = undefined
  adjustForm.reason = ''
  adjustOpen.value = true
}

async function submitAdjust() {
  const change = adjustForm.change
  if (!change) {
    message.warning('请填写调整数量，正数入库、负数出库')
    return
  }
  if (adjustPreview.value < 0) {
    message.warning('出库数量超过当前库存，请检查')
    return
  }
  saving.value = true
  try {
    const result = await adjustInventory({
      goods_id: adjustTarget.value.goods_id,
      store_id: adjustTarget.value.store_id,
      change,
      reason: adjustForm.reason || null,
    })
    message.success(`调整成功，当前库存 ${result.quantity}`)
    adjustOpen.value = false
    refreshAll()
  } finally {
    saving.value = false
  }
}

function refreshAll() {
  loadData()
  loadSummary()
  if (activeTab.value === 'flows') loadFlows()
}

onMounted(() => {
  loadData()
  loadSummary()
  loadFlows()
  loadOptions().catch(() => {})
})
</script>

<style scoped>
.stock-low {
  color: #ef4444;
  font-weight: 700;
}

.bell {
  color: #f59e0b;
  margin-left: 3px;
  animation: rm-pulse 1.6s infinite;
}

.change-in {
  color: #16a34a;
  font-weight: 600;
}

.change-out {
  color: #ef4444;
  font-weight: 600;
}

.adjust-info {
  margin-bottom: 16px;
}

.preview-tag {
  margin-left: 8px;
}

:deep(.row-warning) > td {
  background: rgba(239, 68, 68, 0.06) !important;
}

:deep(.row-warning:hover) > td {
  background: rgba(239, 68, 68, 0.12) !important;
}
</style>
