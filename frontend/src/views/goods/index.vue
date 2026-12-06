<template>
  <div class="system-page">
    <PageHeader
      title="商品管理"
      description="维护商品主数据，支持卡片/表格两种视图，批量上下架、批量改价和 Excel 导入。"
      :icon="ShoppingOutlined"
    >
      <template #extra>
        <a-space>
          <a-segmented v-model:value="viewMode" :options="viewOptions" />
          <a-button v-if="canEdit" type="primary" @click="openCreate">
            <PlusOutlined /> 新增商品
          </a-button>
        </a-space>
      </template>
    </PageHeader>

    <a-card>
      <a-form layout="inline" class="filter-bar">
        <a-form-item label="关键字">
          <a-input v-model:value="query.keyword" placeholder="商品名称 / 编码" allow-clear @press-enter="search" />
        </a-form-item>
        <a-form-item label="状态">
          <a-select v-model:value="query.status" style="width: 120px" allow-clear placeholder="全部">
            <a-select-option :value="1">在售</a-select-option>
            <a-select-option :value="0">已下架</a-select-option>
          </a-select>
        </a-form-item>
        <a-form-item>
          <a-space>
            <a-button type="primary" @click="search"><SearchOutlined /> 查询</a-button>
            <a-button @click="resetQuery">重置</a-button>
          </a-space>
        </a-form-item>
        <a-form-item v-if="canEdit">
          <a-space>
            <a-button @click="openImport"><UploadOutlined /> 批量导入</a-button>
          </a-space>
        </a-form-item>
      </a-form>

      <div class="batch-bar">
        <span class="muted">
          {{ selectedRowKeys.length ? `已选 ${selectedRowKeys.length} 个商品` : `当前共 ${pagination.total} 个商品` }}
        </span>
        <a-space v-if="canEdit && selectedRowKeys.length">
          <a-button size="small" @click="batchStatus(1)"><CheckCircleOutlined /> 批量上架</a-button>
          <a-button size="small" @click="batchStatus(0)"><StopOutlined /> 批量下架</a-button>
          <a-button size="small" @click="openBatchPrice"><DollarOutlined /> 批量改价</a-button>
          <a-button size="small" @click="exportSelected"><DownloadOutlined /> 导出选中</a-button>
          <a-button size="small" type="text" @click="selectedRowKeys = []">清空</a-button>
        </a-space>
        <a-space v-else>
          <a-button size="small" @click="exportSelected"><DownloadOutlined /> 导出</a-button>
          <a-button size="small" @click="loadData"><ReloadOutlined /> 刷新</a-button>
        </a-space>
      </div>

      <!-- 表格视图 -->
      <template v-if="viewMode === 'table'">
        <TableToolbar
          v-model:visibleKeys="visibleKeys"
          :columns="columns"
          :selected-count="selectedRowKeys.length"
          :export-rows="rows"
          export-name="商品列表"
          :show-column-setting="true"
        />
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
            <template v-if="column.key === 'goods_code'">
              <a-space>
                <span class="thumb">
                  <img v-if="record.image_url" :src="record.image_url" alt="" />
                  <span v-else>{{ record.name.slice(0, 1) }}</span>
                </span>
                <a @click="openDetail(record)">{{ record.goods_code }}</a>
              </a-space>
            </template>
            <template v-else-if="column.key === 'purchase_price'">
              {{ formatPrice(record.purchase_price) }}
            </template>
            <template v-else-if="column.key === 'sale_price'">
              <span class="sale-price">{{ formatPrice(record.sale_price) }}</span>
            </template>
            <template v-else-if="column.key === 'status'">
              <a-tag :color="record.status === 1 ? 'green' : 'default'">
                <CheckCircleOutlined v-if="record.status === 1" />
                <StopOutlined v-else />
                {{ record.status === 1 ? '在售' : '已下架' }}
              </a-tag>
            </template>
            <template v-else-if="column.key === 'trend'">
              <Sparkline :data="trendData(record.id)" :height="34" />
            </template>
            <template v-else-if="column.key === 'created_at'">
              {{ formatTime(record.created_at) }}
            </template>
            <template v-else-if="column.key === 'action'">
              <a-space>
                <a @click="openDetail(record)">详情</a>
                <a v-if="canEdit" @click="openEdit(record)">编辑</a>
              </a-space>
            </template>
          </template>
        </a-table>
      </template>

      <!-- 卡片视图 -->
      <template v-else>
        <a-spin :spinning="loading">
          <a-row :gutter="[16, 16]">
            <a-col v-for="record in rows" :key="record.id" :xs="24" :sm="12" :lg="8" :xl="6">
              <a-card class="goods-card" :body-style="{ padding: 0 }" hoverable>
                <div class="goods-cover" @click="openDetail(record)">
                  <img v-if="record.image_url" :src="record.image_url" :alt="record.name" />
                  <div v-else class="cover-placeholder" :style="{ background: coverGradient(record.id) }">
                    <ShoppingOutlined />
                    <span>{{ record.name.slice(0, 1) }}</span>
                  </div>
                  <a-checkbox
                    class="card-check"
                    :checked="selectedRowKeys.includes(record.id)"
                    @click.stop
                    @change="toggleSelect(record.id)"
                  />
                  <a-tag class="cover-status" :color="record.status === 1 ? 'green' : 'default'">
                    {{ record.status === 1 ? '在售' : '已下架' }}
                  </a-tag>
                </div>
                <div class="goods-body">
                  <div class="goods-name" :title="record.name">{{ record.name }}</div>
                  <div class="goods-code">{{ record.goods_code }} · {{ record.spec || '无规格' }}</div>
                  <div class="goods-tags">
                    <a-tag v-if="record.category" color="blue">{{ record.category }}</a-tag>
                    <a-tag v-if="record.brand">{{ record.brand }}</a-tag>
                  </div>
                  <div class="price-row">
                    <span class="sale-price">{{ formatPrice(record.sale_price) }}</span>
                    <span class="muted">进价 {{ formatPrice(record.purchase_price) }}</span>
                  </div>
                  <div class="trend-box">
                    <div class="trend-head">
                      <span class="muted">近 14 天库存</span>
                      <span class="muted">{{ trendCurrent(record.id) }}</span>
                    </div>
                    <Sparkline :data="trendData(record.id)" :height="42" />
                  </div>
                  <div class="goods-actions">
                    <a-button size="small" @click="openDetail(record)">详情</a-button>
                    <a-button v-if="canEdit" size="small" type="primary" ghost @click="openEdit(record)">编辑</a-button>
                  </div>
                </div>
              </a-card>
            </a-col>
          </a-row>
          <a-empty v-if="!rows.length && !loading" description="没有符合条件的商品" />
        </a-spin>
        <div class="card-pagination">
          <a-pagination
            v-model:current="pagination.current"
            v-model:page-size="pagination.pageSize"
            :total="pagination.total"
            :show-size-changer="true"
            :show-total="(total) => `共 ${total} 条`"
            @change="loadData"
          />
        </div>
      </template>
    </a-card>

    <!-- 详情抽屉 -->
    <a-drawer v-model:open="detailOpen" title="商品详情" width="540">
      <a-spin :spinning="detailLoading">
        <template v-if="detail">
          <div class="detail-cover">
            <img v-if="detail.image_url" :src="detail.image_url" :alt="detail.name" />
            <div v-else class="cover-placeholder" :style="{ background: coverGradient(detail.id) }">
              <ShoppingOutlined />
              <span>{{ detail.name.slice(0, 1) }}</span>
            </div>
          </div>
          <a-descriptions bordered :column="1" size="middle">
            <a-descriptions-item label="商品编码">{{ detail.goods_code }}</a-descriptions-item>
            <a-descriptions-item label="商品名称">{{ detail.name }}</a-descriptions-item>
            <a-descriptions-item label="分类">{{ detail.category || '-' }}</a-descriptions-item>
            <a-descriptions-item label="品牌">{{ detail.brand || '-' }}</a-descriptions-item>
            <a-descriptions-item label="规格">{{ detail.spec || '-' }}</a-descriptions-item>
            <a-descriptions-item label="单位">{{ detail.unit }}</a-descriptions-item>
            <a-descriptions-item label="进货价">{{ formatPrice(detail.purchase_price) }}</a-descriptions-item>
            <a-descriptions-item label="销售价">{{ formatPrice(detail.sale_price) }}</a-descriptions-item>
            <a-descriptions-item label="状态">
              <a-tag :color="detail.status === 1 ? 'green' : 'default'">
                {{ detail.status === 1 ? '在售' : '已下架' }}
              </a-tag>
            </a-descriptions-item>
            <a-descriptions-item label="备注">{{ detail.remark || '-' }}</a-descriptions-item>
            <a-descriptions-item label="创建时间">{{ formatTime(detail.created_at) }}</a-descriptions-item>
          </a-descriptions>
          <div class="section-gap">
            <div class="muted">近 14 天库存趋势</div>
            <Sparkline :data="trendData(detail.id)" :height="70" />
          </div>
        </template>
      </a-spin>
    </a-drawer>

    <!-- 新增 / 编辑弹窗 -->
    <a-modal
      v-model:open="modalOpen"
      :title="editing ? '编辑商品' : '新增商品'"
      :confirm-loading="saving"
      width="640px"
      destroy-on-close
      @ok="submitForm"
    >
      <a-form ref="formRef" :model="form" :rules="rules" :label-col="{ span: 5 }" :wrapper-col="{ span: 18 }">
        <a-form-item label="商品编码" name="goods_code">
          <a-input v-model:value="form.goods_code" placeholder="SKU 编码，如 G0009" />
        </a-form-item>
        <a-form-item label="商品名称" name="name">
          <a-input v-model:value="form.name" placeholder="商品名称" />
        </a-form-item>
        <a-form-item label="预览图" name="image_url">
          <a-input v-model:value="form.image_url" placeholder="图片地址 https://…" allow-clear />
          <div v-if="form.image_url" class="image-preview">
            <img :src="form.image_url" alt="预览" />
          </div>
        </a-form-item>
        <a-form-item label="分类" name="category">
          <a-input v-model:value="form.category" placeholder="如 乳制品 / 日化" />
        </a-form-item>
        <a-form-item label="品牌" name="brand">
          <a-input v-model:value="form.brand" placeholder="品牌名称" />
        </a-form-item>
        <a-form-item label="规格" name="spec">
          <a-input v-model:value="form.spec" placeholder="如 250ml*12" />
        </a-form-item>
        <a-form-item label="单位" name="unit">
          <a-input v-model:value="form.unit" placeholder="件 / 箱 / 瓶" />
        </a-form-item>
        <a-form-item label="进货价" name="purchase_price">
          <a-input-number v-model:value="form.purchase_price" :min="0" :precision="2" style="width: 100%" />
        </a-form-item>
        <a-form-item label="销售价" name="sale_price">
          <a-input-number v-model:value="form.sale_price" :min="0" :precision="2" style="width: 100%" />
        </a-form-item>
        <a-form-item label="状态" name="status">
          <a-switch v-model:checked="form.enabled" checked-children="在售" un-checked-children="下架" />
        </a-form-item>
        <a-form-item label="备注" name="remark">
          <a-textarea v-model:value="form.remark" :rows="3" :maxlength="255" show-count placeholder="选填" />
        </a-form-item>
      </a-form>
    </a-modal>

    <!-- 批量改价 -->
    <a-modal v-model:open="priceOpen" title="批量修改售价" :confirm-loading="saving" @ok="submitBatchPrice">
      <a-alert
        type="info"
        show-icon
        :message="`将对选中的 ${selectedRowKeys.length} 个商品生效`"
        class="price-tip"
      />
      <a-form layout="vertical">
        <a-form-item label="调整方式">
          <a-radio-group v-model:value="priceForm.mode">
            <a-radio-button value="set">直接设为</a-radio-button>
            <a-radio-button value="percent">按百分比调整</a-radio-button>
          </a-radio-group>
        </a-form-item>
        <a-form-item :label="priceForm.mode === 'set' ? '新售价（元）' : '涨跌幅（%）'">
          <a-input-number
            v-model:value="priceForm.value"
            :precision="2"
            :min="priceForm.mode === 'set' ? 0 : -99"
            style="width: 100%"
            :placeholder="priceForm.mode === 'set' ? '例如 19.90' : '例如 10 表示涨 10%，-5 表示降 5%'"
          />
        </a-form-item>
      </a-form>
    </a-modal>

    <!-- 批量导入 -->
    <a-modal v-model:open="importOpen" title="批量导入商品" width="760px" :confirm-loading="saving" @ok="submitImport">
      <a-alert
        type="info"
        show-icon
        class="import-tip"
        message="支持 .xlsx / .xls / .csv，表头需包含：商品编码、商品名称、分类、品牌、规格、单位、进货价、销售价。"
      />
      <div class="import-actions">
        <a-upload :before-upload="parseImportFile" accept=".xlsx,.xls,.csv" :show-upload-list="false">
          <a-button><UploadOutlined /> 选择文件</a-button>
        </a-upload>
        <a-button type="link" @click="downloadTemplate"><DownloadOutlined /> 下载模板</a-button>
        <span v-if="importFileName" class="muted">{{ importFileName }} · {{ importRows.length }} 行</span>
      </div>

      <a-table
        v-if="importRows.length"
        :columns="importColumns"
        :data-source="importRows.slice(0, 8)"
        :pagination="false"
        row-key="_row"
        size="small"
        :scroll="{ x: 640 }"
      />
      <div v-if="importRows.length > 8" class="muted">仅预览前 8 行，共 {{ importRows.length }} 行</div>
    </a-modal>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { message, Modal } from 'ant-design-vue'
import * as XLSX from 'xlsx'
import { useRoute } from 'vue-router'
import {
  CheckCircleOutlined,
  DollarOutlined,
  DownloadOutlined,
  PlusOutlined,
  ReloadOutlined,
  SearchOutlined,
  ShoppingOutlined,
  StopOutlined,
  UploadOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import TableToolbar from '@/components/TableToolbar.vue'
import Sparkline from '@/components/Sparkline.vue'
import { useUserStore } from '@/stores/user'
import {
  batchCreateGoods,
  batchUpdateGoodsPrice,
  batchUpdateGoodsStatus,
  createGoods,
  getGoods,
  getInventoryTrend,
  listGoods,
  updateGoods,
} from '@/api/modules'
import { exportExcel } from '@/utils/exportExcel'
import { formatPrice, formatTime } from '@/utils/format'

const route = useRoute()
const userStore = useUserStore()
const canEdit = computed(() => userStore.hasPermission('goods:create'))

const viewOptions = [
  { label: '表格', value: 'table' },
  { label: '卡片', value: 'card' },
]
const viewMode = ref('table')

const columns = [
  { title: '商品编码', key: 'goods_code', width: 190 },
  { title: '商品名称', dataIndex: 'name', key: 'name', width: 190, ellipsis: true },
  { title: '分类', dataIndex: 'category', key: 'category', width: 100 },
  { title: '品牌', dataIndex: 'brand', key: 'brand', width: 100 },
  { title: '规格', dataIndex: 'spec', key: 'spec', width: 120 },
  { title: '单位', dataIndex: 'unit', key: 'unit', width: 65 },
  { title: '进货价', key: 'purchase_price', width: 95 },
  { title: '销售价', key: 'sale_price', width: 95 },
  { title: '库存趋势', key: 'trend', width: 130 },
  { title: '状态', key: 'status', width: 95 },
  { title: '创建时间', key: 'created_at', width: 150 },
  { title: '操作', key: 'action', width: 110, fixed: 'right' },
]

const visibleKeys = ref(columns.map((column) => column.key))
const filteredColumns = computed(() =>
  columns.filter((column) => column.key === 'action' || visibleKeys.value.includes(column.key)),
)

const loading = ref(false)
const saving = ref(false)
const rows = ref([])
const query = reactive({ keyword: '', status: undefined })
const pagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0,
  showSizeChanger: true,
  showTotal: (total) => `共 ${total} 条`,
})

const selectedRowKeys = ref([])
const trends = reactive({})

function onSelectChange(keys) {
  selectedRowKeys.value = keys
}

function toggleSelect(id) {
  const index = selectedRowKeys.value.indexOf(id)
  if (index >= 0) selectedRowKeys.value.splice(index, 1)
  else selectedRowKeys.value.push(id)
}

function coverGradient(id) {
  const gradients = [
    'linear-gradient(135deg,#2563eb,#60a5fa)',
    'linear-gradient(135deg,#059669,#34d399)',
    'linear-gradient(135deg,#7c3aed,#c084fc)',
    'linear-gradient(135deg,#ea580c,#fbbf24)',
    'linear-gradient(135deg,#0ea5e9,#38bdf8)',
    'linear-gradient(135deg,#db2777,#f472b6)',
  ]
  return gradients[Number(id || 0) % gradients.length]
}

function trendData(id) {
  return (trends[id]?.points || []).map((item) => item.quantity)
}
function trendCurrent(id) {
  const points = trends[id]?.points || []
  return points.length ? `当前 ${points[points.length - 1].quantity}` : ''
}

async function loadTrends(items) {
  await Promise.allSettled(
    items.map(async (item) => {
      if (trends[item.id]) return
      const data = await getInventoryTrend({ goods_id: item.id, days: 14 })
      trends[item.id] = data
    }),
  )
}

async function loadData() {
  loading.value = true
  try {
    const data = await listGoods({
      page: pagination.current,
      size: pagination.pageSize,
      keyword: query.keyword || undefined,
      status: query.status ?? undefined,
    })
    rows.value = data.items
    pagination.total = data.total
    selectedRowKeys.value = []
    loadTrends(data.items).catch(() => {})
  } finally {
    loading.value = false
  }
}

function search() {
  pagination.current = 1
  loadData()
}

function resetQuery() {
  query.keyword = ''
  query.status = undefined
  search()
}

function onTableChange(pg) {
  pagination.current = pg.current
  pagination.pageSize = pg.pageSize
  loadData()
}

// ------- 详情 -------
const detailOpen = ref(false)
const detailLoading = ref(false)
const detail = ref(null)

async function openDetail(record) {
  detail.value = record
  detailOpen.value = true
  detailLoading.value = true
  try {
    detail.value = await getGoods(record.id)
    loadTrends([detail.value]).catch(() => {})
  } finally {
    detailLoading.value = false
  }
}

// ------- 新增 / 编辑 -------
const modalOpen = ref(false)
const editing = ref(null)
const formRef = ref(null)
const form = reactive({
  goods_code: '',
  name: '',
  category: '',
  brand: '',
  spec: '',
  unit: '件',
  purchase_price: 0,
  sale_price: 0,
  image_url: '',
  enabled: true,
  remark: '',
})

const rules = {
  goods_code: [{ required: true, message: '请输入商品编码' }],
  name: [{ required: true, message: '请输入商品名称' }],
  unit: [{ required: true, message: '请输入单位' }],
  sale_price: [
    { required: true, message: '请输入销售价' },
    { type: 'number', min: 0, message: '销售价不能为负数' },
  ],
  image_url: [{ type: 'url', message: '图片地址格式不正确', trigger: 'blur' }],
}

function openCreate() {
  editing.value = null
  Object.assign(form, {
    goods_code: '',
    name: '',
    category: '',
    brand: '',
    spec: '',
    unit: '件',
    purchase_price: 0,
    sale_price: 0,
    image_url: '',
    enabled: true,
    remark: '',
  })
  modalOpen.value = true
}

function openEdit(record) {
  editing.value = record
  Object.assign(form, {
    goods_code: record.goods_code,
    name: record.name,
    category: record.category || '',
    brand: record.brand || '',
    spec: record.spec || '',
    unit: record.unit || '件',
    purchase_price: Number(record.purchase_price || 0),
    sale_price: Number(record.sale_price || 0),
    image_url: record.image_url || '',
    enabled: record.status === 1,
    remark: record.remark || '',
  })
  modalOpen.value = true
}

async function submitForm() {
  try {
    await formRef.value.validate()
  } catch (error) {
    return
  }
  saving.value = true
  try {
    const payload = {
      goods_code: form.goods_code,
      name: form.name,
      category: form.category || null,
      brand: form.brand || null,
      spec: form.spec || null,
      unit: form.unit,
      purchase_price: form.purchase_price ?? 0,
      sale_price: form.sale_price ?? 0,
      image_url: form.image_url || null,
      status: form.enabled ? 1 : 0,
      remark: form.remark || null,
    }
    if (editing.value) {
      await updateGoods(editing.value.id, payload)
      message.success('商品已更新')
    } else {
      await createGoods(payload)
      message.success('商品已创建')
    }
    modalOpen.value = false
    delete trends[editing.value?.id]
    loadData()
  } finally {
    saving.value = false
  }
}

// ------- 批量操作 -------
async function batchStatus(status) {
  const result = await batchUpdateGoodsStatus({ ids: selectedRowKeys.value, status })
  message.success(`已${status === 1 ? '上架' : '下架'} ${result.updated} 个商品`)
  loadData()
}

const priceOpen = ref(false)
const priceForm = reactive({ mode: 'percent', value: 0 })

function openBatchPrice() {
  priceForm.mode = 'percent'
  priceForm.value = 0
  priceOpen.value = true
}

async function submitBatchPrice() {
  if (priceForm.value === 0 && priceForm.mode === 'percent') {
    message.warning('请输入调整比例')
    return
  }
  saving.value = true
  try {
    const result = await batchUpdateGoodsPrice({
      ids: selectedRowKeys.value,
      mode: priceForm.mode,
      value: priceForm.value,
    })
    message.success(`已调整 ${result.updated} 个商品的售价`)
    priceOpen.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

function exportSelected() {
  const data = selectedRowKeys.value.length
    ? rows.value.filter((row) => selectedRowKeys.value.includes(row.id))
    : rows.value
  exportExcel({ columns, rows: data, filename: '商品列表' })
  message.success(`已导出 ${data.length} 条商品`)
}

// ------- 批量导入 -------
const importOpen = ref(false)
const importRows = ref([])
const importFileName = ref('')
const importColumns = [
  { title: '商品编码', dataIndex: 'goods_code', key: 'goods_code', width: 110 },
  { title: '商品名称', dataIndex: 'name', key: 'name', ellipsis: true },
  { title: '分类', dataIndex: 'category', key: 'category', width: 90 },
  { title: '品牌', dataIndex: 'brand', key: 'brand', width: 90 },
  { title: '单位', dataIndex: 'unit', key: 'unit', width: 70 },
  { title: '进货价', dataIndex: 'purchase_price', key: 'purchase_price', width: 90 },
  { title: '销售价', dataIndex: 'sale_price', key: 'sale_price', width: 90 },
]

function openImport() {
  importRows.value = []
  importFileName.value = ''
  importOpen.value = true
}

function pick(row, keys) {
  for (const key of keys) {
    if (row[key] !== undefined && row[key] !== null && row[key] !== '') return row[key]
  }
  return ''
}

async function parseImportFile(file) {
  importFileName.value = file.name
  try {
    const buffer = await file.arrayBuffer()
    const workbook = XLSX.read(buffer)
    const sheet = workbook.Sheets[workbook.SheetNames[0]]
    const rawRows = XLSX.utils.sheet_to_json(sheet, { defval: '' })
    importRows.value = rawRows.map((row, index) => ({
      _row: index + 1,
      goods_code: String(pick(row, ['商品编码', '编码', 'goods_code'])).trim(),
      name: String(pick(row, ['商品名称', '名称', 'name'])).trim(),
      category: String(pick(row, ['分类', 'category'])).trim(),
      brand: String(pick(row, ['品牌', 'brand'])).trim(),
      spec: String(pick(row, ['规格', 'spec'])).trim(),
      unit: String(pick(row, ['单位', 'unit']) || '件').trim(),
      purchase_price: Number(pick(row, ['进货价', 'purchase_price']) || 0),
      sale_price: Number(pick(row, ['销售价', 'sale_price']) || 0),
      status: 1,
    }))
    message.success(`已读取 ${importRows.value.length} 行数据`)
  } catch (error) {
    message.error('文件解析失败，请检查格式')
  }
  return false
}

function downloadTemplate() {
  const sheet = XLSX.utils.aoa_to_sheet([
    ['商品编码', '商品名称', '分类', '品牌', '规格', '单位', '进货价', '销售价'],
    ['G9001', '示例商品', '乳制品', '示例品牌', '250ml*12', '箱', 35, 49.9],
  ])
  const workbook = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(workbook, sheet, '商品导入模板')
  XLSX.writeFile(workbook, '商品导入模板.xlsx')
}

async function submitImport() {
  if (!importRows.value.length) {
    message.warning('请先选择要导入的文件')
    return
  }
  saving.value = true
  try {
    const result = await batchCreateGoods({
      items: importRows.value.map(({ _row, ...item }) => item),
    })
    message.success(`成功导入 ${result.created} 个商品${result.skipped.length ? `，跳过 ${result.skipped.length} 行` : ''}`)
    importOpen.value = false
    search()
    if (result.skipped.length) {
      Modal.warning({
        title: '部分数据被跳过',
        content: result.skipped.map((item) => `第 ${item.row} 行：${item.reason}`).join('；'),
      })
    }
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadData()
  if (route.query.create && canEdit.value) openCreate()
})
</script>

<style scoped>
.batch-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 10px 14px;
  margin-bottom: 12px;
  border-radius: 12px;
  background: var(--rm-card-soft);
}

.thumb {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  overflow: hidden;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 14px;
  background: linear-gradient(135deg, #2563eb, #60a5fa);
  vertical-align: middle;
}

.thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.sale-price {
  color: #ef4444;
  font-weight: 600;
}

.goods-card {
  overflow: hidden;
  height: 100%;
}

.goods-cover {
  position: relative;
  height: 132px;
  cursor: pointer;
  background: var(--rm-card-soft);
}

.goods-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.cover-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  color: #fff;
  font-size: 26px;
}

.cover-placeholder span {
  font-size: 14px;
  opacity: 0.9;
}

.card-check {
  position: absolute;
  top: 10px;
  left: 10px;
  background: rgba(255, 255, 255, 0.9);
  border-radius: 6px;
  padding: 2px 4px;
}

.cover-status {
  position: absolute;
  top: 10px;
  right: 10px;
  margin: 0;
}

.goods-body {
  padding: 14px 16px 16px;
}

.goods-name {
  font-size: 15px;
  font-weight: 650;
  color: var(--rm-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.goods-code {
  margin-top: 4px;
  font-size: 12px;
  color: var(--rm-text-muted);
}

.goods-tags {
  margin-top: 8px;
  min-height: 24px;
}

.price-row {
  margin-top: 8px;
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.price-row .sale-price {
  font-size: 18px;
}

.trend-box {
  margin-top: 10px;
  padding: 8px 10px 0;
  border-radius: 10px;
  background: var(--rm-card-soft);
}

.trend-head {
  display: flex;
  justify-content: space-between;
}

.goods-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.card-pagination {
  margin-top: 18px;
  display: flex;
  justify-content: flex-end;
}

.detail-cover {
  height: 180px;
  border-radius: 12px;
  overflow: hidden;
  margin-bottom: 16px;
  background: var(--rm-card-soft);
}

.detail-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.image-preview {
  margin-top: 8px;
  width: 100px;
  height: 100px;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid var(--rm-border);
}

.image-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.price-tip,
.import-tip {
  margin-bottom: 14px;
}

.import-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 14px;
}
</style>
