import { createApp } from 'vue'
import Antd, { message, notification } from 'ant-design-vue'
import 'ant-design-vue/dist/reset.css'

import App from './App.vue'
import router from './router'
import pinia from './stores'
import './styles/index.css'

// 全局提示统一时长和最大数量，避免连续报错刷屏
message.config({ duration: 2.5, maxCount: 3, top: '72px' })
notification.config({ duration: 4, placement: 'topRight' })

const app = createApp(App)
app.use(pinia)
app.use(router)
app.use(Antd)
app.mount('#app')
