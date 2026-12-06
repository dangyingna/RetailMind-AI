<template>
  <a-card :title="title" size="small" class="chart-card">
    <template #extra>
      <slot name="extra" />
    </template>
    <a-spin :spinning="loading">
      <div class="chart-wrap">
        <div ref="chartRef" class="chart-body" :style="{ height: `${height}px` }" />
        <div v-if="empty" class="chart-empty">
          <a-empty :description="emptyText" :image-style="{ height: '48px' }" />
        </div>
      </div>
    </a-spin>
  </a-card>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import { useThemeStore } from '@/stores/theme'

const props = defineProps({
  title: { type: String, default: '' },
  option: { type: Object, default: () => ({}) },
  height: { type: Number, default: 280 },
  loading: { type: Boolean, default: false },
  empty: { type: Boolean, default: false },
  emptyText: { type: String, default: '暂无数据' },
})

const chartRef = ref(null)
const themeStore = useThemeStore()
let chart = null
let observer = null

function render() {
  if (!chartRef.value) return
  if (!chart) {
    chart = echarts.init(chartRef.value, themeStore.isDark ? 'dark' : undefined, {
      renderer: 'canvas',
    })
  }
  chart.setOption({ backgroundColor: 'transparent', ...props.option }, true)
}

function initChart() {
  dispose()
  render()
}

function dispose() {
  if (chart) {
    chart.dispose()
    chart = null
  }
}

onMounted(() => {
  render()
  observer = new ResizeObserver(() => {
    window.requestAnimationFrame(() => chart?.resize())
  })
  if (chartRef.value) observer.observe(chartRef.value)
})

watch(() => props.option, render, { deep: true })
watch(
  () => themeStore.isDark,
  () => initChart(),
)

onBeforeUnmount(() => {
  observer?.disconnect()
  dispose()
})
</script>

<style scoped>
.chart-card {
  height: 100%;
}

.chart-wrap {
  position: relative;
}

.chart-body {
  width: 100%;
}

.chart-empty {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--rm-card);
  opacity: 0.94;
}
</style>
