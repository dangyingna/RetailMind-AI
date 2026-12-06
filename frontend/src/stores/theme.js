import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { theme } from 'ant-design-vue'

const THEME_KEY = 'retailmind_theme'

/**
 * 全局主题：亮色 / 暗黑。
 * 选择结果存 localStorage，刷新后保持；同时给 html 挂 data-theme，方便普通 CSS 适配。
 */
export const useThemeStore = defineStore('theme', () => {
  const saved = localStorage.getItem(THEME_KEY)
  const mode = ref(saved === 'dark' ? 'dark' : 'light')

  const isDark = computed(() => mode.value === 'dark')
  const algorithm = computed(() => (isDark.value ? theme.darkAlgorithm : theme.defaultAlgorithm))

  function apply() {
    document.documentElement.setAttribute('data-theme', mode.value)
  }

  function setMode(value) {
    mode.value = value === 'dark' ? 'dark' : 'light'
    localStorage.setItem(THEME_KEY, mode.value)
    apply()
  }

  function toggle() {
    setMode(isDark.value ? 'light' : 'dark')
  }

  apply()

  return { mode, isDark, algorithm, setMode, toggle }
})
