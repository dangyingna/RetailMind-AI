<template>
  <div class="login-page">
    <a-button class="theme-toggle" type="text" @click="themeStore.toggle()">
      <BulbOutlined v-if="!themeStore.isDark" />
      <BulbFilled v-else />
    </a-button>

    <div class="brand-panel">
      <div class="brand-logo">
        <span class="logo-badge"><ShopOutlined /></span>
        <span>RetailMind <em>AI</em></span>
      </div>
      <h1>让零售运营<br />更聪明一点</h1>
      <p class="brand-desc">知识库、智能问答、售后工单、商品库存和经营分析，集中在一个平台里完成。</p>
      <div class="feature-list">
        <div v-for="item in features" :key="item.title" class="feature-item">
          <span class="feature-icon"><component :is="item.icon" /></span>
          <div>
            <div class="feature-title">{{ item.title }}</div>
            <div class="feature-desc">{{ item.desc }}</div>
          </div>
        </div>
      </div>
    </div>

    <a-card class="login-card" :body-style="{ padding: '36px 34px' }">
      <div class="login-head">
        <h2>欢迎回来</h2>
        <p class="muted">登录后开始今天的运营工作</p>
      </div>

      <a-form ref="formRef" :model="form" :rules="rules" layout="vertical" @finish="handleLogin">
        <a-form-item label="账号" name="username">
          <a-input v-model:value="form.username" size="large" placeholder="请输入账号" allow-clear>
            <template #prefix><UserOutlined /></template>
          </a-input>
        </a-form-item>
        <a-form-item label="密码" name="password">
          <a-input-password v-model:value="form.password" size="large" placeholder="请输入密码">
            <template #prefix><LockOutlined /></template>
          </a-input-password>
        </a-form-item>
        <a-button type="primary" html-type="submit" size="large" block :loading="loading">
          <LoginOutlined /> 登 录
        </a-button>
      </a-form>

      <a-divider class="login-divider">演示账号</a-divider>
      <div class="demo-list">
        <div v-for="account in demoAccounts" :key="account.username" class="demo-item" @click="fill(account)">
          <a-tag color="blue">{{ account.role }}</a-tag>
          <span class="demo-name">{{ account.username }}</span>
          <span class="muted">{{ account.password }}</span>
        </div>
      </div>
      <div class="hint">点击账号可快速填入</div>
    </a-card>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import { useRoute, useRouter } from 'vue-router'
import {
  BulbFilled,
  BulbOutlined,
  CustomerServiceOutlined,
  DashboardOutlined,
  LockOutlined,
  LoginOutlined,
  MessageOutlined,
  ShopOutlined,
  UserOutlined,
} from '@ant-design/icons-vue'
import { useUserStore } from '@/stores/user'
import { useThemeStore } from '@/stores/theme'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const themeStore = useThemeStore()

const loading = ref(false)
const formRef = ref(null)
const form = reactive({ username: '', password: '' })

const rules = {
  username: [{ required: true, message: '请输入账号' }],
  password: [{ required: true, message: '请输入密码' }],
}

const features = [
  { title: '知识库 + RAG', desc: '售后政策、门店 SOP 一次沉淀', icon: MessageOutlined },
  { title: '售后工单闭环', desc: '受理、派单、处理全程留痕', icon: CustomerServiceOutlined },
  { title: '经营数据看板', desc: '销售、库存、工单趋势一屏掌握', icon: DashboardOutlined },
]

const demoAccounts = [
  { role: '管理员', username: 'admin', password: 'admin123456' },
  { role: '店长', username: 'manager01', password: 'manager123' },
  { role: '店员', username: 'staff01', password: 'staff123' },
  { role: '售后', username: 'sale01', password: 'sale123' },
]

function fill(account) {
  form.username = account.username
  form.password = account.password
}

async function handleLogin() {
  loading.value = true
  try {
    await userStore.login({ ...form })
    message.success('登录成功，祝你今天顺利')
    router.push(route.query.redirect || '/dashboard')
  } catch (error) {
    // 错误提示已在 axios 拦截器统一处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 64px;
  padding: 32px;
  background: radial-gradient(circle at 15% 15%, rgba(37, 99, 235, 0.16), transparent 42%),
    radial-gradient(circle at 85% 80%, rgba(124, 58, 237, 0.14), transparent 40%),
    var(--rm-bg);
  position: relative;
  overflow: hidden;
}

.theme-toggle {
  position: absolute;
  top: 20px;
  right: 24px;
  width: 38px;
  height: 38px;
  border-radius: 12px;
  color: var(--rm-text-secondary);
  background: var(--rm-card);
  box-shadow: var(--rm-shadow);
}

.brand-panel {
  max-width: 440px;
}

.brand-logo {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 18px;
  font-weight: 700;
  color: var(--rm-text);
}

.logo-badge {
  width: 38px;
  height: 38px;
  border-radius: 12px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 20px;
  background: linear-gradient(135deg, #2563eb, #60a5fa);
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.35);
}

.brand-logo em {
  font-style: normal;
  color: var(--rm-primary);
}

.brand-panel h1 {
  margin: 26px 0 14px;
  font-size: 38px;
  line-height: 1.25;
  color: var(--rm-text);
  letter-spacing: 0.5px;
}

.brand-desc {
  color: var(--rm-text-secondary);
  line-height: 1.8;
  margin-bottom: 28px;
}

.feature-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.feature-icon {
  width: 38px;
  height: 38px;
  flex: 0 0 38px;
  border-radius: 11px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--rm-primary);
  background: var(--rm-primary-soft);
  font-size: 17px;
}

.feature-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--rm-text);
}

.feature-desc {
  font-size: 12px;
  color: var(--rm-text-muted);
  margin-top: 2px;
}

.login-card {
  width: 400px;
  border-radius: 20px !important;
  box-shadow: 0 24px 60px rgba(15, 23, 42, 0.14);
  animation: rm-fade-up 0.5s ease both;
}

.login-head {
  margin-bottom: 22px;
}

.login-head h2 {
  margin: 0 0 6px;
  font-size: 23px;
  color: var(--rm-text);
}

.login-divider {
  margin: 22px 0 14px;
  font-size: 12px;
  color: var(--rm-text-muted);
}

.demo-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.demo-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 9px;
  cursor: pointer;
  font-size: 12px;
  transition: background 0.2s ease;
}

.demo-item:hover {
  background: var(--rm-hover);
}

.demo-name {
  color: var(--rm-text);
  font-weight: 600;
}

.hint {
  margin-top: 10px;
  font-size: 11px;
  color: var(--rm-text-muted);
  text-align: center;
}

@media (max-width: 960px) {
  .brand-panel {
    display: none;
  }
  .login-page {
    padding: 20px;
  }
  .login-card {
    width: 100%;
    max-width: 420px;
  }
}
</style>
