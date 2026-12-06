<template>
  <div class="system-page">
    <PageHeader
      title="工作台"
      description="一屏掌握今天的工单、库存预警和知识库情况，常用操作放在手边。"
      :icon="DashboardOutlined"
    >
      <template #extra>
        <a-space>
          <a-tag :color="health.status === 'ok' ? 'green' : 'red'">
            <ApiOutlined /> 后端{{ health.status === 'ok' ? '正常' : '异常' }}
          </a-tag>
          <a-tag :color="health.database?.connected ? 'blue' : 'red'">
            <DatabaseOutlined /> 数据库{{ health.database?.connected ? '已连接' : '未连接' }}
          </a-tag>
          <a-tag :color="health.llm?.configured ? 'purple' : 'orange'">
            <RobotOutlined /> 大模型{{ health.llm?.configured ? '已配置' : '未配置' }}
          </a-tag>
          <a-button size="small" :loading="loading" @click="loadData">
            <ReloadOutlined /> 刷新
          </a-button>
        </a-space>
      </template>
    </PageHeader>

    <a-row :gutter="[16, 16]">
      <a-col :xs="24" :sm="12" :xl="6">
        <StatCard
          title="待处理工单"
          :value="summary.workorder_open || 0"
          suffix="单"
          hint="含处理中工单，尽快响应顾客"
          :icon="ClockCircleOutlined"
          tone="orange"
          clickable
          @click="router.push('/workorder')"
        />
      </a-col>
      <a-col :xs="24" :sm="12" :xl="6">
        <StatCard
          title="今日新增工单"
          :value="summary.workorder_today || 0"
          suffix="单"
          :hint="`累计工单 ${summary.workorder_total || 0} 单`"
          :icon="PlusCircleOutlined"
          tone="blue"
          clickable
          @click="router.push('/workorder')"
        />
      </a-col>
      <a-col :xs="24" :sm="12" :xl="6">
        <StatCard
          title="库存预警"
          :value="summary.inventory_below_safety || 0"
          suffix="项"
          :hint="`库存总量 ${summary.inventory_total_quantity || 0}`"
          :icon="AlertOutlined"
          tone="red"
          clickable
          @click="router.push('/inventory')"
        />
      </a-col>
      <a-col :xs="24" :sm="12" :xl="6">
        <StatCard
          title="知识库文档"
          :value="summary.kb_document_count || 0"
          suffix="篇"
          :hint="`已切分 ${summary.kb_chunk_count || 0} 个知识片段`"
          :icon="FileTextOutlined"
          tone="purple"
          clickable
          @click="router.push('/knowledge')"
        />
      </a-col>
    </a-row>

    <a-row :gutter="[16, 16]" class="section-gap">
      <a-col :xs="24" :xl="15">
        <ChartCard
          title="近 7 天工单趋势"
          :option="trendOption"
          :height="280"
          :loading="loading"
          :empty="!summary.workorder_trend_7d?.length"
        />
      </a-col>
      <a-col :xs="24" :xl="9">
        <ChartCard
          title="工单状态分布"
          :option="statusOption"
          :height="280"
          :loading="loading"
          :empty="!workorderTotal"
        />
      </a-col>
    </a-row>

    <a-row :gutter="[16, 16]" class="section-gap">
      <a-col :xs="24" :xl="14">
        <ChartCard
          title="门店库存预警分布"
          :option="storeOption"
          :height="270"
          :loading="loading"
          :empty="!summary.store_low_stock?.length"
          empty-text="所有门店库存都高于安全线"
        />
      </a-col>
      <a-col :xs="24" :xl="10">
        <a-card title="快捷操作" size="small" class="quick-card">
          <div class="quick-grid">
            <div v-for="action in quickActions" :key="action.key" class="quick-item" @click="router.push(action.path)">
              <span class="quick-icon" :style="{ background: action.color }">
                <component :is="action.icon" />
              </span>
              <span class="quick-label">{{ action.label }}</span>
            </div>
          </div>
          <a-divider class="quick-divider" />
          <div class="quick-summary">
            <div><span class="muted">门店数</span><b>{{ summary.store_count || 0 }}</b></div>
            <div><span class="muted">商品数</span><b>{{ summary.goods_count || 0 }}</b></div>
            <div><span class="muted">在售</span><b>{{ summary.goods_on_sale || 0 }}</b></div>
            <div><span class="muted">本月销售额</span><b>¥{{ Number(summary.month_sales || 0).toFixed(2) }}</b></div>
          </div>
        </a-card>
      </a-col>
    </a-row>

    <a-row :gutter="[16, 16]" class="section-gap">
      <a-col :xs="24" :xl="14">
        <a-card title="最近工单" size="small">
          <template #extra>
            <a @click="router.push('/workorder')">查看全部</a>
          </template>
          <a-table
            :columns="workorderColumns"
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
                <a-tag :color="priorityMeta(record.priority).color">
                  <component :is="priorityMeta(record.priority).icon" />
                  {{ priorityMeta(record.priority).text }}
                </a-tag>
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
      </a-col>
      <a-col :xs="24" :xl="10">
        <a-card title="最近问答" size="small">
          <template #extra>
            <a @click="router.push('/rag')">去提问</a>
          </template>
          <a-empty
            v-if="!summary.recent_chats?.length"
            description="还没有提问记录，去 AI 问答试试"
            :image-style="{ height: '48px' }"
          />
          <div
            v-for="item in summary.recent_chats"
            :key="item.id"
            class="chat-item"
            @click="router.push(`/rag?session=${item.session_id}`)"
          >
            <span class="chat-avatar"><MessageOutlined /></span>
            <div class="chat-main">
              <div class="chat-question">{{ item.question }}</div>
              <div class="chat-answer">{{ item.answer || '暂无回答' }}</div>
              <div class="chat-time">{{ formatTime(item.created_at) }}</div>
            </div>
          </div>
        </a-card>
      </a-col>
    </a-row>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import {
  AlertOutlined,
  ApiOutlined,
  ArrowUpOutlined,
  ClockCircleOutlined,
  DashboardOutlined,
  DatabaseOutlined,
  DatabaseFilled,
  FileTextOutlined,
  FileAddOutlined,
  MessageOutlined,
  MinusOutlined,
  PlusCircleOutlined,
  ReloadOutlined,
  RobotOutlined,
  ShoppingCartOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import ChartCard from '@/components/ChartCard.vue'
import { getDashboardSummary, getHealth } from '@/api/modules'
import { useUserStore } from '@/stores/user'
import { formatTime } from '@/utils/format'

const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)
const health = reactive({})
const summary = reactive({})

const STATUS_META = {
  pending: { text: '待处理', color: 'orange' },
  processing: { text: '处理中', color: 'blue' },
  resolved: { text: '已解决', color: 'green' },
  closed: { text: '已关闭', color: 'default' },
  cancelled: { text: '已取消', color: 'red' },
}
const PRIORITY_META = {
  low: { text: '低', color: 'default', icon: 'ArrowDownOutlined' },
  normal: { text: '普通', color: 'blue', icon: 'MinusOutlined' },
  high: { text: '高', color: 'volcano', icon: 'ArrowUpOutlined' },
  urgent: { text: '紧急', color: 'red', icon: 'ThunderboltOutlined' },
}

function statusMeta(value) {
  return STATUS_META[value] || { text: value, color: 'default' }
}
function priorityMeta(value) {
  return {
    text: PRIORITY_META[value]?.text || value,
    color: PRIORITY_META[value]?.color || 'default',
    icon: PriorityIconMap[value] || ThunderboltOutlined,
  }
}

const PriorityIconMap = {
  low: MinusOutlined,
  normal: MinusOutlined,
  high: ArrowUpOutlined,
  urgent: ThunderboltOutlined,
}

const workorderColumns = [
  { title: '工单号', key: 'work_no', width: 165 },
  { title: '标题', dataIndex: 'title', key: 'title', ellipsis: true },
  { title: '优先级', key: 'priority', width: 92 },
  { title: '状态', key: 'status', width: 90 },
  { title: '创建时间', key: 'created_at', width: 140 },
]

const quickActions = computed(() => {
  const list = []
  if (userStore.hasPermission('workorder:create')) {
    list.push({ key: 'workorder', label: '新建工单', path: '/workorder?create=1', icon: FileAddOutlined, color: 'linear-gradient(135deg,#2563eb,#60a5fa)' })
  }
  list.push(
    { key: 'rag', label: 'AI 问答', path: '/rag', icon: MessageOutlined, color: 'linear-gradient(135deg,#7c3aed,#c084fc)' },
    { key: 'knowledge', label: '知识库', path: '/knowledge', icon: FileTextOutlined, color: 'linear-gradient(135deg,#0ea5e9,#38bdf8)' },
    { key: 'inventory', label: '库存调整', path: '/inventory', icon: DatabaseFilled, color: 'linear-gradient(135deg,#059669,#34d399)' },
    { key: 'goods', label: '商品管理', path: '/goods', icon: ShoppingCartOutlined, color: 'linear-gradient(135deg,#ea580c,#fbbf24)' },
    { key: 'analysis', label: '经营分析', path: '/analysis', icon: ThunderboltOutlined, color: 'linear-gradient(135deg,#db2777,#f472b6)' },
  )
  return list
})

const workorderTotal = computed(() =>
  Object.values(summary.workorder_by_status || {}).reduce((total, value) => total + Number(value || 0), 0),
)

const trendOption = computed(() => {
  const points = summary.workorder_trend_7d || []
  return {
    grid: { left: 16, right: 20, top: 28, bottom: 10, containLabel: true },
    tooltip: { trigger: 'axis' },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: points.map((item) => item.date),
      axisLine: { lineStyle: { color: 'rgba(148,163,184,0.35)' } },
      axisLabel: { color: 'rgba(148,163,184,0.9)' },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      splitLine: { lineStyle: { color: 'rgba(148,163,184,0.14)' } },
      axisLabel: { color: 'rgba(148,163,184,0.9)' },
    },
    series: [
      {
        name: '新增工单',
        type: 'line',
        smooth: true,
        symbolSize: 7,
        data: points.map((item) => item.count),
        lineStyle: { width: 3, color: '#2563eb' },
        itemStyle: { color: '#2563eb' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(37,99,235,0.35)' },
            { offset: 1, color: 'rgba(37,99,235,0.02)' },
          ]),
        },
      },
    ],
  }
})

const statusOption = computed(() => {
  const data = Object.keys(STATUS_META).map((key) => ({
    name: STATUS_META[key].text,
    value: Number(summary.workorder_by_status?.[key] || 0),
    itemStyle: { color: STATUS_COLOR_MAP[key] },
  }))
  return {
    tooltip: { trigger: 'item', formatter: '{b}：{c} 单（{d}%）' },
    legend: { bottom: 0, icon: 'circle', textStyle: { fontSize: 12 } },
    series: [
      {
        type: 'pie',
        radius: ['48%', '70%'],
        center: ['50%', '45%'],
        avoidLabelOverlap: true,
        itemStyle: { borderRadius: 8, borderColor: 'transparent', borderWidth: 2 },
        label: { show: false },
        emphasis: { label: { show: true, fontSize: 16, fontWeight: 'bold', formatter: '{c}' } },
        data,
      },
    ],
  }
})

const STATUS_COLOR_MAP = {
  pending: '#f59e0b',
  processing: '#2563eb',
  resolved: '#16a34a',
  closed: '#94a3b8',
  cancelled: '#ef4444',
}

const storeOption = computed(() => {
  const points = [...(summary.store_low_stock || [])].slice(0, 8).reverse()
  return {
    grid: { left: 16, right: 28, top: 16, bottom: 10, containLabel: true },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    xAxis: {
      type: 'value',
      minInterval: 1,
      splitLine: { lineStyle: { color: 'rgba(148,163,184,0.14)' } },
      axisLabel: { color: 'rgba(148,163,184,0.9)' },
    },
    yAxis: {
      type: 'category',
      data: points.map((item) => item.store_name),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: 'rgba(148,163,184,0.95)' },
    },
    series: [
      {
        name: '预警商品数',
        type: 'bar',
        barWidth: 14,
        data: points.map((item) => item.low_count),
        itemStyle: {
          borderRadius: [0, 8, 8, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: '#f97316' },
            { offset: 1, color: '#ef4444' },
          ]),
        },
        label: { show: true, position: 'right', color: '#ef4444', fontSize: 12 },
      },
    ],
  }
})

async function loadData() {
  loading.value = true
  try {
    const [healthData, summaryData] = await Promise.allSettled([getHealth(), getDashboardSummary()])
    if (healthData.status === 'fulfilled') Object.assign(health, healthData.value)
    if (summaryData.status === 'fulfilled') Object.assign(summary, summaryData.value)
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.quick-card {
  height: 100%;
}

.quick-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
}

.quick-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 12px 6px;
  border-radius: 12px;
  cursor: pointer;
  transition: transform 0.2s ease, background 0.2s ease;
}

.quick-item:hover {
  background: var(--rm-card-soft);
  transform: translateY(-3px);
}

.quick-icon {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 19px;
  box-shadow: 0 8px 18px rgba(37, 99, 235, 0.22);
}

.quick-label {
  font-size: 12px;
  color: var(--rm-text-secondary);
}

.quick-divider {
  margin: 14px 0;
}

.quick-summary {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px 16px;
  font-size: 12px;
}

.quick-summary b {
  float: right;
  color: var(--rm-text);
  font-size: 13px;
}

.chat-item {
  display: flex;
  gap: 10px;
  padding: 10px;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.2s ease;
}

.chat-item:hover {
  background: var(--rm-hover);
}

.chat-avatar {
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  border-radius: 9px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  background: linear-gradient(135deg, #7c3aed, #c084fc);
}

.chat-main {
  min-width: 0;
}

.chat-question {
  font-size: 13px;
  color: var(--rm-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-answer {
  margin-top: 2px;
  font-size: 12px;
  color: var(--rm-text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-time {
  margin-top: 3px;
  font-size: 11px;
  color: var(--rm-text-muted);
  opacity: 0.8;
}
</style>
