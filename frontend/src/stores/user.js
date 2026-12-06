import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { login as loginApi, getCurrentUser } from '@/api/auth'
import { TOKEN_KEY } from '@/api/request'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const userInfo = ref(null)
  // 当前用户拥有的权限编码，如 ['goods:view', 'goods:create']
  const permissions = ref([])

  const roleCodes = computed(() => userInfo.value?.role_codes || [])
  // 超管直接放行，避免后端权限数据没配全时管理员被自己拦住
  const isAdmin = computed(() => roleCodes.value.includes('admin'))

  function hasPermission(code) {
    if (!code) return true
    if (isAdmin.value) return true
    return permissions.value.includes(code)
  }

  function setUser(data) {
    userInfo.value = data
    permissions.value = data?.permissions || []
  }

  async function login(payload) {
    const data = await loginApi(payload)
    token.value = data.access_token
    setUser(data.user)
    localStorage.setItem(TOKEN_KEY, data.access_token)
    return data
  }

  async function fetchUserInfo() {
    const data = await getCurrentUser()
    setUser(data)
    return data
  }

  function logout() {
    token.value = ''
    userInfo.value = null
    permissions.value = []
    localStorage.removeItem(TOKEN_KEY)
  }

  return { token, userInfo, permissions, roleCodes, isAdmin, hasPermission, login, fetchUserInfo, logout }
})
