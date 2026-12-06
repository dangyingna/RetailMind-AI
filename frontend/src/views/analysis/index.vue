<template>
  <div class="system-page">
    <PageHeader
      title="经营分析"
      description="商品、门店、工单、库存数据汇总在一屏；也可以直接用一句话查询经营数据。"
      :icon="BarChartOutlined"
    >
      <template #extra>
        <a-button size="small" :loading="summaryLoading" @click="loadAll">
          <ReloadOutlined /> 刷新数据
        </a-button>
      </template>
    </PageHeader>

    <a-tabs v-model:activeKey="activeTab" class="analysis-tabs">
      <!-- 经营看板 -->
      <a-tab-pane key="dashboard" tab="经营看板">
        <a-spin :spinning="summaryLoading">
          <a-row :gutter="[16, 16]">
            <a-col :xs="24" :sm="12" :xl="6">
              <StatCard title="商品总数" :value="summary.goods_count || 0" :hint="`在售 ${summary.goods_on_sale || 0} 个`" :icon="ShoppingOutlined" tone="blue" />
            </a-col>
            <a-col :xs="24" :sm="12" :xl="6">
              <StatCard title="售后工单" :value="summary.workorder_total || 0" :hint="`未结 ${summary.workorder_open || 0} 单`" :icon="CustomerServiceOutlined" tone="orange" />
            </a-col>
            <a-col :xs="24" :sm="12" :xl="6">
              <StatCard
                title="库存预警"
                :value="summary.inventory_below_safety || 0"
                :hint="`共 ${summary.inventory_records || 0} 条库存`"
                :icon="WarningOutlined"
                tone="red"
              />
            </a-col>
            <a-col :xs="24" :sm="12" :xl="6">
              <StatCard
                title="累计销售额"
                prefix="¥"
                :value="Number(summary.sales_amount || 0).toFixed(2)"
                :hint="`本月 ¥${Number(summary.month_sales || 0).toFixed(2)}`"
                :icon="FundOutlined"
                tone="green"
              />
            </a-col>
          </a-row>

          <a-row :gutter="[16, 16]" class="section-gap">
            <a-col :xs="24" :xl="13">
              <ChartCard
                title="商品销量排行（近 90 天）"
                :option="goodsRankOption"
                :height="300"
                :loading="summaryLoading"
                :empty="!charts.goods_ranking?.length"
              />
            </a-col>
            <a-col :xs="24" :xl="11">
              <ChartCard
                title="售后工单类型分布"
                :option="workorderTypeOption"
                :height="300"
                :loading="summaryLoading"
                :empty="!workorderTypeTotal"
              />
            </a-col>
          </a-row>

          <a-row :gutter="[16, 16]" class="section-gap">
            <a-col :xs="24" :xl="14">
              <ChartCard
                title="门店库存周转（近 30 天销量 / 当前库存）"
                :option="turnoverOption"
                :height="300"
                :loading="summaryLoading"
                :empty="!charts.store_turnover?.length"
              />
            </a-col>
            <a-col :xs="24" :xl="10">
              <a-card title="低库存预警" size="small" class="side-table-card">
                <a-table
                  :columns="lowStockColumns"
                  :data-source="summary.low_stock_items || []"
                  :pagination="false"
                  row-key="inventory_id"
                  size="small"
                >
                  <template #bodyCell="{ column, record }">
                    <template v-if="column.key === 'quantity'">
                      <span class="danger-text">
                        <BellOutlined /> {{ record.quantity }}
                      </span>
                    </template>
                  </template>
                </a-table>
              </a-card>
            </a-col>
          </a-row>

          <a-card title="最近工单" size="small" class="section-gap">
            <a-table
              :columns="recentColumns"
              :data-source="summary.recent_workorders || []"
              :pagination="false"
              row-key="id"
              size="small"
            >
              <template #bodyCell="{ column, record }">
                <template v-if="column.key === 'work_no'">
                  <a @click="router.push(`/workorder/${record.id}`)">{{ record.work_no }}</a>
                </template>
                <template v-else-if="column.key === 'priority'">
                  <a-tag :color="priorityMeta(record.priority).color">{{ priorityMeta(record.priority).text }}</a-tag>
                </template>
                <template v-else-if="column.key === 'status'">
                  <a-tag :color="statusMeta(record.status).color">{{ statusMeta(record.status).text }}</a-tag>
                </template>
                <template v-else-if="column.key === 'created_at'">
                  {{ formatTime(record.created_at) }}
                </template>
              </template>
            </a-table>
          </a-card>
        </a-spin>
      </a-tab-pane>

      <!-- 自然语言查数 -->
      <a-tab-pane key="nl2sql" tab="自然语言查数">
        <a-alert
          v-if="!canNl2sql"
          type="warning"
          show-icon
          message="当前账号没有自然语言查数权限（需要 analysis:nl2sql），可以查看经营看板。"
          class="block-gap"
        />

        <a-card title="用一句话查经营数据" size="small">
          <a-textarea
            v-model:value="question"
            :rows="3"
            :maxlength="500"
            :disabled="!canNl2sql"
            placeholder="例如：各门店的库存总量是多少？按库存从高到低排序"
          />
          <div class="example-list">
            <span class="muted">试试：</span>
            <a-tag
              v-for="example in examples"
              :key="example"
              class="example-tag"
              :class="{ disabled: !canNl2sql }"
              @click="canNl2sql && (question = example)"
            >
              {{ example }}
            </a-tag>
          </div>
          <div class="query-actions">
            <a-button type="primary" :loading="querying" :disabled="!canNl2sql || !question.trim()" @click="runQuery">
              <ThunderboltOutlined /> 生成 SQL 并查询
            </a-button>
            <span class="muted">模型只会生成只读 SELECT，结果最多返回 100 行</span>
          </div>
        </a-card>

        <a-alert v-if="errorMsg" type="error" show-icon :message="errorMsg" class="block-gap" />

        <a-card v-if="result" title="查询结果" size="small" class="block-gap">
          <a-descriptions :column="4" size="small" bordered>
            <a-descriptions-item label="说明" :span="2">{{ result.explanation || '-' }}</a-descriptions-item>
            <a-descriptions-item label="返回行数">{{ result.row_count }}</a-descriptions-item>
            <a-descriptions-item label="耗时">{{ result.latency_ms }} ms</a-descriptions-item>
            <a-descriptions-item label="模型">{{ result.model }}</a-descriptions-item>
            <a-descriptions-item label="tokens">{{ result.usage?.total_tokens || 0 }}</a-descriptions-item>
            <a-descriptions-item label="问题" :span="2">{{ result.question }}</a-descriptions-item>
          </a-descriptions>

          <a-collapse ghost class="sql-collapse">
            <a-collapse-panel key="sql" header="查看生成的 SQL">
              <pre class="sql-block">{{ result.sql }}</pre>
            </a-collapse-panel>
          </a-collapse>

          <div class="result-toolbar">
            <a-segmented v-model:value="resultView" :options="resultViewOptions" />
            <a-space>
              <a-button size="small" :disabled="!chartAvailable" @click="resultView = 'chart'">
                <PieChartOutlined /> 图表
              </a-button>
              <a-button size="small" @click="downloadResult"><DownloadOutlined /> 下载报表</a-button>
            </a-space>
          </div>

          <a-empty v-if="!result.rows.length" description="查询没有返回数据" />

          <template v-else>
            <a-table
              v-if="resultView === 'table'"
              :columns="resultColumns"
              :data-source="result.rows"
              :pagination="false"
              :scroll="{ x: 'max-content' }"
              row-key="__row_key"
              size="small"
            >
              <template #bodyCell="{ column, record }">
                <span>{{ formatCell(record[column.key]) }}</span>
              </template>
            </a-table>

            <div v-else class="result-chart">
              <ChartCard
                v-if="chartAvailable"
                title="查询结果可视化"
                :option="resultChartOption"
                :height="340"
                empty-text="当前结果没有可用于画图的数值列"
              />
              <a-empty v-else description="当前结果没有可用于画图的数值列，切换回表格查看" />
            </div>
          </template>
        </a-card>
      </a-tab-pane>
    </a-tabs>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import {
  BarChartOutlined,
  BellOutlined,
  CustomerServiceOutlined,
  DownloadOutlined,
  FundOutlined,
  PieChartOutlined,
  ReloadOutlined,
  ShoppingOutlined,
  ThunderboltOutlined,
  WarningOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import ChartCard from '@/components/ChartCard.vue'
import { useUserStore } from '@/stores/user'
import { getAnalysisCharts, getDashboardSummary, nl2sql } from '@/api/modules'
import { exportExcel } from '@/utils/exportExcel'
import { formatTime } from '@/utils/format'

const router = useRouter()
const userStore = useUserStore()
const canNl2sql = computed(() => userStore.hasPermission('analysis:nl2sql'))

const activeTab = ref('dashboard')
const summary = ref({})
const charts = ref({})
const summaryLoading = ref(false)

const STATUS_META = {
  pending: { text: '待处理', color: 'orange' },
  processing: { text: '处理中', color: 'blue' },
  resolved: { text: '已解决', color: 'green' },
  closed: { text: '已关闭', color: 'default' },
  cancelled: { text: '已取消', color: 'red' },
}
const PRIORITY_META = {
  low: { text: '低', color: 'default' },
  normal: { text: '普通', color: 'blue' },
  high: { text: '高', color: 'volcano' },
  urgent: { text: '紧急', color: 'red' },
}
const TYPE_LABELS = { return: '退货', exchange: '换货', repair: '维修', complaint: '投诉', other: '其他' }
const STATUS_COLORS = {
  pending: '#f59e0b',
  processing: '#2563eb',
  resolved: '#16a34a',
  closed: '#94a3b8',
  cancelled: '#ef4444',
}

function statusMeta(value) {
  return STATUS_META[value] || { text: value, color: 'default' }
}
function priorityMeta(value) {
  return PRIORITY_META[value] || { text: value, color: 'default' }
}

const lowStockColumns = [
  { title: '商品', dataIndex: 'goods_name', key: 'goods_name', ellipsis: true },
  { title: '门店', dataIndex: 'store_name', key: 'store_name', ellipsis: true },
  { title: '库存', key: 'quantity', width: 80 },
  { title: '安全线', dataIndex: 'safety_stock', key: 'safety_stock', width: 80 },
]
const recentColumns = [
  { title: '工单号', key: 'work_no', width: 170 },
  { title: '标题', dataIndex: 'title', key: 'title', ellipsis: true },
  { title: '优先级', key: 'priority', width: 90 },
  { title: '状态', key: 'status', width: 90 },
  { title: '创建时间', key: 'created_at', width: 150 },
]

const workorderTypeTotal = computed(() =>
  Object.values(charts.value.workorder_by_type || {}).reduce((total, value) => total + Number(value || 0), 0),
)

const goodsRankOption = computed(() => {
  const items = [...(charts.value.goods_ranking || [])].reverse()
  return {
    grid: { left: 16, right: 70, top: 16, bottom: 10, containLabel: true },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params) => {
        const item = items[params[0].dataIndex]
        return `${item.name}<br/>销售额 ¥${item.amount.toFixed(2)}<br/>销量 ${item.quantity}`
      },
    },
    xAxis: {
      type: 'value',
      splitLine: { lineStyle: { color: 'rgba(148,163,184,0.14)' } },
      axisLabel: { color: 'rgba(148,163,184,0.9)' },
    },
    yAxis: {
      type: 'category',
      data: items.map((item) => item.name),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: 'rgba(148,163,184,0.95)', width: 110, overflow: 'truncate' },
    },
    series: [
      {
        type: 'bar',
        barWidth: 15,
        data: items.map((item) => item.amount),
        itemStyle: {
          borderRadius: [0, 8, 8, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: '#2563eb' },
            { offset: 1, color: '#60a5fa' },
          ]),
        },
        label: {
          show: true,
          position: 'right',
          color: 'rgba(148,163,184,0.95)',
          fontSize: 11,
          formatter: (params) => `¥${Number(params.value).toFixed(0)}`,
        },
      },
    ],
  }
})

const workorderTypeOption = computed(() => {
  const data = Object.entries(charts.value.workorder_by_type || {}).map(([key, value]) => ({
    name: TYPE_LABELS[key] || key,
    value,
  }))
  return {
    tooltip: { trigger: 'item', formatter: '{b}：{c} 单（{d}%）' },
    legend: { bottom: 0, icon: 'circle', textStyle: { fontSize: 12 } },
    color: ['#2563eb', '#0ea5e9', '#7c3aed', '#f59e0b', '#94a3b8'],
    series: [
      {
        type: 'pie',
        radius: ['45%', '68%'],
        center: ['50%', '44%'],
        itemStyle: { borderRadius: 8, borderColor: 'transparent', borderWidth: 2 },
        label: { show: false },
        emphasis: { label: { show: true, fontSize: 16, fontWeight: 'bold' } },
        data,
      },
    ],
  }
})

const turnoverOption = computed(() => {
  const items = charts.value.store_turnover || []
  return {
    grid: { left: 16, right: 24, top: 36, bottom: 10, containLabel: true },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { top: 0, icon: 'roundRect', itemWidth: 12, itemHeight: 8 },
    xAxis: {
      type: 'category',
      data: items.map((item) => item.store_name),
      axisLabel: { interval: 0, rotate: items.length > 6 ? 20 : 0, color: 'rgba(148,163,184,0.95)' },
      axisLine: { lineStyle: { color: 'rgba(148,163,184,0.3)' } },
    },
    yAxis: [
      {
        type: 'value',
        name: '销量',
        splitLine: { lineStyle: { color: 'rgba(148,163,184,0.14)' } },
        axisLabel: { color: 'rgba(148,163,184,0.9)' },
        nameTextStyle: { color: 'rgba(148,163,184,0.9)' },
      },
      {
        type: 'value',
        name: '周转率',
        splitLine: { show: false },
        axisLabel: { color: 'rgba(148,163,184,0.9)' },
        nameTextStyle: { color: 'rgba(148,163,184,0.9)' },
      },
    ],
    series: [
      {
        name: '近 30 天销量',
        type: 'bar',
        barWidth: 22,
        data: items.map((item) => item.sold_30d),
        itemStyle: {
          borderRadius: [8, 8, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#059669' },
            { offset: 1, color: '#6ee7b7' },
          ]),
        },
      },
      {
        name: '周转率',
        type: 'line',
        yAxisIndex: 1,
        smooth: true,
        symbolSize: 7,
        data: items.map((item) => item.turnover),
        lineStyle: { color: '#f59e0b', width: 2 },
        itemStyle: { color: '#f59e0b' },
      },
    ],
  }
})

async function loadAll() {
  summaryLoading.value = true
  try {
    const [summaryData, chartData] = await Promise.all([getDashboardSummary(), getAnalysisCharts()])
    summary.value = summaryData
    charts.value = chartData
  } finally {
    summaryLoading.value = false
  }
}

// ------- NL2SQL -------
const examples = [
  '各门店的库存总量是多少？按库存从高到低排序',
  '当前低于安全库存的商品有哪些？',
  '销售额最高的前 5 个商品',
  '待处理的售后工单有多少？按优先级分组',
  '最近 30 天各门店的订单数和销售额',
]
const question = ref(examples[0])
const querying = ref(false)
const result = ref(null)
const errorMsg = ref('')
const resultView = ref('table')
const resultViewOptions = [
  { label: '表格', value: 'table' },
  { label: '图表', value: 'chart' },
]

const resultColumns = computed(() =>
  (result.value?.columns || []).map((name) => ({
    title: name,
    key: name,
    dataIndex: name,
    ellipsis: true,
  })),
)

function formatCell(value) {
  if (value === null || value === undefined) return '-'
  if (typeof value === 'object') return JSON.stringify(value)
  return value
}

function isNumeric(value) {
  if (value === null || value === undefined || value === '') return false
  return !Number.isNaN(Number(value))
}

// 自动识别「分类列 + 数值列」：分类列放 X 轴，数值列画柱/折线
const chartConfig = computed(() => {
  if (!result.value?.rows?.length) return { available: false }
  const columns = result.value.columns || []
  const rows = result.value.rows || []
  const categoryColumn = columns.find((column) => {
    const values = rows.map((row) => row[column]).filter((value) => value !== null && value !== '')
    return values.length && values.some((value) => !isNumeric(value))
  })
  const numericColumns = columns.filter((column) => {
    const values = rows.map((row) => row[column]).filter((value) => value !== null && value !== '')
    return values.length && values.every((value) => isNumeric(value))
  })
  if (!categoryColumn || !numericColumns.length) return { available: false }
  return {
    available: true,
    categoryColumn,
    numericColumns: numericColumns.slice(0, 2),
    rows,
  }
})

const chartAvailable = computed(() => chartConfig.value.available)

const resultChartOption = computed(() => {
  const config = chartConfig.value
  if (!config.available) return {}
  const categories = config.rows.map((row) => String(row[config.categoryColumn]))
  const isDateLike = categories.every((item) => /\d{4}[-/年]\d{1,2}/.test(item))
  return {
    grid: { left: 16, right: 24, top: 36, bottom: 20, containLabel: true },
    tooltip: { trigger: 'axis' },
    legend: { top: 0, icon: 'roundRect', itemWidth: 12, itemHeight: 8 },
    xAxis: {
      type: 'category',
      data: categories,
      axisLabel: { interval: 0, rotate: categories.length > 8 ? 30 : 0, color: 'rgba(148,163,184,0.95)' },
      axisLine: { lineStyle: { color: 'rgba(148,163,184,0.3)' } },
    },
    yAxis: {
      type: 'value',
      splitLine: { lineStyle: { color: 'rgba(148,163,184,0.14)' } },
      axisLabel: { color: 'rgba(148,163,184,0.9)' },
    },
    series: config.numericColumns.map((column, index) => ({
      name: column,
      type: isDateLike ? 'line' : 'bar',
      smooth: true,
      symbolSize: 6,
      barWidth: 22,
      itemStyle: { borderRadius: [6, 6, 0, 0], color: ['#2563eb', '#f59e0b'][index] },
      data: config.rows.map((row) => Number(row[column])),
    })),
  }
})

function downloadResult() {
  if (!result.value?.rows?.length) return
  exportExcel({
    columns: resultColumns.value,
    rows: result.value.rows,
    filename: '查询报表',
    sheetName: '查询结果',
  })
}

async function runQuery() {
  const text = question.value.trim()
  if (!text || querying.value) return
  querying.value = true
  errorMsg.value = ''
  result.value = null
  try {
    result.value = await nl2sql({ question: text })
    resultView.value = chartAvailable.value ? 'chart' : 'table'
  } catch (error) {
    errorMsg.value = error.response?.data?.detail || '查询失败，请稍后重试'
  } finally {
    querying.value = false
  }
}

onMounted(loadAll)
</script>

<style scoped>
.analysis-tabs :deep(.ant-tabs-nav) {
  margin-bottom: 16px;
}

.block-gap {
  margin-top: 16px;
}

.side-table-card {
  height: 100%;
}

.danger-text {
  color: #ef4444;
  font-weight: 600;
}

.example-list {
  margin-top: 10px;
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.example-tag {
  cursor: pointer;
}

.example-tag.disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.query-actions {
  margin-top: 12px;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.sql-collapse {
  margin-top: 10px;
}

.sql-block {
  margin: 0;
  padding: 12px 14px;
  border-radius: 10px;
  background: var(--rm-card-soft);
  color: var(--rm-text-secondary);
  font-size: 12px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-all;
}

.result-toolbar {
  margin: 12px 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.result-chart {
  margin-top: 8px;
}
</style>
