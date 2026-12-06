import axios from 'axios'
import { message } from 'ant-design-vue'

/**
 * axios 统一封装
 * - 自动带上登录 Token
 * - 统一提示错误
 * - 过期自动回登录页
 */
const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 30000,
})

const TOKEN_KEY = 'retailmind_token'

request.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem(TOKEN_KEY)
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error),
)

request.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail || error.message

    if (status === 401) {
      localStorage.removeItem(TOKEN_KEY)
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    message.error(typeof detail === 'string' ? detail : '请求失败')
    return Promise.reject(error)
  },
)

export { TOKEN_KEY }
export default request
