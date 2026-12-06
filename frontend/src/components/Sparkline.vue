<template>
  <div ref="chartRef" class="sparkline" :style="{ height: `${height}px` }" />
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import { useThemeStore } from '@/stores/theme'

const props = defineProps({
  data: { type: Array, default: () => [] },
  labels: { type: Array, default: () => [] },
  color: { type: String, default: '#2563eb' },
  height: { type: Number, default: 46 },
})

const chartRef = ref(null)
const themeStore = useThemeStore()
let chart = null

function render() {
  if (!chartRef.value) return
  if (!chart) chart = echarts.init(chartRef.value, themeStore.isDark ? 'dark' : undefined)
  chart.setOption(
    {
      backgroundColor: 'transparent',
      grid: { left: 2, right: 2, top: 4, bottom: 2 },
      xAxis: { type: 'category', show: false, boundaryGap: false, data: props.labels },
      yAxis: { type: 'value', show: false },
      tooltip: { trigger: 'axis', formatter: (items) => `${items[0].axisValue}<br/>库存 ${items[0].value}` },
      series: [
        {
          type: 'line',
          data: props.data,
          smooth: true,
          symbol: 'none',
          lineStyle: { width: 2, color: props.color },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: `${props.color}55` },
              { offset: 1, color: `${props.color}00` },
            ]),
          },
        },
      ],
    },
    true,
  )
}

onMounted(render)
watch(() => props.data, render, { deep: true })
watch(() => themeStore.isDark, () => {
  chart?.dispose()
  chart = null
  render()
})

onBeforeUnmount(() => {
  chart?.dispose()
  chart = null
})
</script>

<style scoped>
.sparkline {
  width: 100%;
}
</style>
