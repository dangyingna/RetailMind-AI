<template>
  <a-config-provider :theme="themeConfig" :locale="zhCN">
    <router-view />
  </a-config-provider>
</template>

<script setup>
import { computed } from 'vue'
import zhCN from 'ant-design-vue/es/locale/zh_CN'
import { useThemeStore } from '@/stores/theme'

const themeStore = useThemeStore()

// 商务蓝主色 + 圆角，亮暗模式共用
const themeConfig = computed(() => ({
  algorithm: themeStore.algorithm,
  token: {
    colorPrimary: '#2563eb',
    colorInfo: '#2563eb',
    colorSuccess: '#16a34a',
    colorWarning: '#f59e0b',
    colorError: '#ef4444',
    borderRadius: 10,
    wireframe: false,
    fontFamily:
      "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif",
  },
  components: {
    Card: { borderRadiusLG: 14 },
    Button: { borderRadius: 8, controlHeight: 34 },
    Table: { headerBg: themeStore.isDark ? '#1b2437' : '#f4f7ff', borderColor: 'transparent' },
  },
}))
</script>
