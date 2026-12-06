<template>
  <div class="table-toolbar">
    <div class="toolbar-left">
      <slot name="left" />
      <span v-if="selectedCount" class="selected-tip">已选 {{ selectedCount }} 项</span>
      <slot name="batch" />
    </div>

    <div class="toolbar-right">
      <slot name="right" />
      <a-popover v-if="showColumnSetting" trigger="click" placement="bottomRight">
        <template #content>
          <div class="column-panel">
            <div class="column-head">
              <span>显示列</span>
              <a @click="resetColumns">恢复默认</a>
            </div>
            <a-checkbox-group
              :value="visibleKeys"
              :options="columnOptions"
              class="column-options"
              @change="onColumnChange"
            />
          </div>
        </template>
        <a-button size="small">
          <SettingOutlined />
          列设置
        </a-button>
      </a-popover>

      <a-button v-if="showExport" size="small" :disabled="!exportRows.length" @click="handleExport">
        <DownloadOutlined />
        导出 Excel
      </a-button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { message } from 'ant-design-vue'
import { DownloadOutlined, SettingOutlined } from '@ant-design/icons-vue'
import { exportExcel } from '@/utils/exportExcel'

const props = defineProps({
  columns: { type: Array, default: () => [] },
  visibleKeys: { type: Array, default: () => [] },
  selectedCount: { type: Number, default: 0 },
  exportRows: { type: Array, default: () => [] },
  exportColumns: { type: Array, default: null },
  exportName: { type: String, default: '导出数据' },
  showExport: { type: Boolean, default: true },
  showColumnSetting: { type: Boolean, default: true },
})

const emit = defineEmits(['update:visibleKeys', 'export'])

// 操作列不参与配置，避免用户把操作按钮藏掉
const configurableColumns = computed(() => props.columns.filter((column) => column.key !== 'action'))

const columnOptions = computed(() =>
  configurableColumns.value.map((column) => ({
    label: column.title,
    value: column.key,
  })),
)

function onColumnChange(keys) {
  if (!keys.length) {
    message.warning('至少要保留一列')
    return
  }
  emit('update:visibleKeys', keys)
}

function resetColumns() {
  emit(
    'update:visibleKeys',
    configurableColumns.value.map((column) => column.key),
  )
}

function handleExport() {
  if (!props.exportRows.length) return
  const columns = props.exportColumns || props.columns
  exportExcel({ columns, rows: props.exportRows, filename: props.exportName })
  message.success(`已导出 ${props.exportRows.length} 条数据`)
  emit('export')
}
</script>

<style scoped>
.table-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.toolbar-left,
.toolbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.selected-tip {
  color: var(--rm-primary);
  font-size: 12px;
  background: var(--rm-primary-soft);
  border-radius: 999px;
  padding: 3px 10px;
}

.column-panel {
  width: 220px;
}

.column-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 13px;
  margin-bottom: 8px;
}

.column-options {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
</style>
