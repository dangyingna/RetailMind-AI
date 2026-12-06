<template>
  <a-layout class="layout">
    <a-layout-sider v-model:collapsed="collapsed" collapsible width="224" class="sider">
      <div class="logo">
        <span class="logo-badge"><ShopOutlined /></span>
        <span v-if="!collapsed" class="logo-text">
          RetailMind
          <em>AI</em>
        </span>
      </div>
      <a-menu
        v-model:selectedKeys="selectedKeys"
        v-model:openKeys="openKeys"
        theme="dark"
        mode="inline"
        :items="menuItems"
        class="side-menu"
        @click="onMenuClick"
      />
    </a-layout-sider>

    <a-layout>
      <a-layout-header class="header">
        <div class="header-left">
          <div class="header-title">{{ currentTitle }}</div>
          <span class="header-sub">零售智能运营协作平台</span>
        </div>
        <div class="header-right">
          <a-tooltip :title="themeStore.isDark ? '切换到亮色模式' : '切换到暗黑模式'">
            <a-button type="text" class="theme-btn" @click="themeStore.toggle()">
              <BulbOutlined v-if="!themeStore.isDark" />
              <BulbFilled v-else />
            </a-button>
          </a-tooltip>

          <a-dropdown>
            <a class="user-entry">
              <a-avatar :size="30" :style="{ background: avatarBg }">
                {{ avatarText }}
              </a-avatar>
              <span class="user-name">{{ displayName }}</span>
              <DownOutlined class="user-arrow" />
            </a>
            <template #overlay>
              <a-menu>
                <a-menu-item key="roles" disabled>
                  角色：{{ userStore.roleCodes.join('、') || '无' }}
                </a-menu-item>
                <a-menu-item key="theme" @click="themeStore.toggle()">
                  {{ themeStore.isDark ? '切换到亮色模式' : '切换到暗黑模式' }}
                </a-menu-item>
                <a-menu-divider />
                <a-menu-item key="logout" @click="handleLogout">退出登录</a-menu-item>
              </a-menu>
            </template>
          </a-dropdown>
        </div>
      </a-layout-header>

      <a-layout-content class="content">
        <router-view v-slot="{ Component }">
          <transition name="fade-slide" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </a-layout-content>

      <a-layout-footer class="footer">RetailMind AI · 零售智能运营协作平台</a-layout-footer>
    </a-layout>
  </a-layout>
</template>

<script setup>
import { computed, h, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  BarChartOutlined,
  BookOutlined,
  BulbFilled,
  BulbOutlined,
  CustomerServiceOutlined,
  DashboardOutlined,
  DatabaseOutlined,
  DownOutlined,
  MessageOutlined,
  SafetyCertificateOutlined,
  SettingOutlined,
  ShopOutlined,
  ShoppingOutlined,
  TeamOutlined,
} from '@ant-design/icons-vue'
import { useUserStore } from '@/stores/user'
import { useThemeStore } from '@/stores/theme'
import { avatarColor } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const themeStore = useThemeStore()

const collapsed = ref(false)
const selectedKeys = ref([route.meta.activeMenu || route.path])
const openKeys = ref(route.path.startsWith('/system') ? ['system'] : [])

// 完整菜单配置：permission 为空表示登录就能看
const allMenus = [
  { key: '/dashboard', label: '工作台', icon: h(DashboardOutlined) },
  { key: '/knowledge', label: '知识库', permission: 'knowledge:view', icon: h(BookOutlined) },
  { key: '/rag', label: 'AI 问答', permission: 'rag:view', icon: h(MessageOutlined) },
  { key: '/workorder', label: '工单', permission: 'workorder:view', icon: h(CustomerServiceOutlined) },
  { key: '/goods', label: '商品', permission: 'goods:view', icon: h(ShoppingOutlined) },
  { key: '/inventory', label: '库存', permission: 'inventory:view', icon: h(DatabaseOutlined) },
  { key: '/analysis', label: '经营分析', permission: 'analysis:view', icon: h(BarChartOutlined) },
  {
    key: 'system',
    label: '系统管理',
    permission: 'system:view',
    icon: h(SettingOutlined),
    children: [
      { key: '/system/user', label: '用户管理', permission: 'system:user', icon: h(TeamOutlined) },
      { key: '/system/role', label: '角色权限', permission: 'system:role', icon: h(SafetyCertificateOutlined) },
    ],
  },
]

// 按权限过滤：子菜单全被过滤掉时，父菜单也一起隐藏
function filterMenus(items) {
  return items
    .map((item) => {
      if (item.children) {
        const children = filterMenus(item.children)
        return children.length ? { ...item, children } : null
      }
      return userStore.hasPermission(item.permission) ? item : null
    })
    .filter(Boolean)
}

const menuItems = computed(() => filterMenus(allMenus))

const currentTitle = computed(() => route.meta.title || '')

const displayName = computed(() => {
  const info = userStore.userInfo
  if (!info) return '未登录用户'
  return info.real_name || info.username
})

const avatarText = computed(() => (displayName.value || 'U').slice(0, 1).toUpperCase())
const avatarBg = computed(() => avatarColor(displayName.value))

watch(
  () => route.path,
  (path) => {
    selectedKeys.value = [route.meta.activeMenu || path]
    if (path.startsWith('/system') && !openKeys.value.includes('system')) {
      openKeys.value = [...openKeys.value, 'system']
    }
  },
)

function onMenuClick({ key }) {
  if (!key.startsWith('/')) return
  selectedKeys.value = [key]
  router.push(key)
}

function handleLogout() {
  userStore.logout()
  router.push('/login')
}

onMounted(() => {
  // 刷新页面后内存里的用户信息会丢，这里补拉一次
  if (!userStore.userInfo && userStore.token) {
    userStore.fetchUserInfo().catch(() => {})
  }
})
</script>

<style scoped>
.layout {
  min-height: 100vh;
}

.sider {
  background: linear-gradient(180deg, #0b1220 0%, #101d3a 55%, #13254a 100%) !important;
  box-shadow: 4px 0 24px rgba(2, 6, 23, 0.25);
  z-index: 10;
}

.logo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: #fff;
  font-weight: 700;
  letter-spacing: 0.4px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.14);
}

.logo-badge {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  background: linear-gradient(135deg, #2563eb, #60a5fa);
  box-shadow: 0 6px 16px rgba(37, 99, 235, 0.4);
}

.logo-text {
  font-size: 17px;
}

.logo-text em {
  font-style: normal;
  color: #7dd3fc;
  margin-left: 2px;
}

.side-menu {
  background: transparent;
  border-inline-end: none !important;
  padding-top: 8px;
}

.side-menu :deep(.ant-menu-item),
.side-menu :deep(.ant-menu-submenu-title) {
  border-radius: 9px;
  margin-inline: 8px;
  width: calc(100% - 16px);
}

.side-menu :deep(.ant-menu-item-selected) {
  background: linear-gradient(90deg, rgba(37, 99, 235, 0.9), rgba(59, 130, 246, 0.55)) !important;
  box-shadow: 0 6px 16px rgba(37, 99, 235, 0.35);
}

.header {
  position: sticky;
  top: 0;
  z-index: 9;
  height: 64px;
  line-height: normal;
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: color-mix(in srgb, var(--rm-card) 86%, transparent);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--rm-border);
}

.header-left {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.header-title {
  font-size: 16px;
  font-weight: 650;
  color: var(--rm-text);
}

.header-sub {
  font-size: 12px;
  color: var(--rm-text-muted);
}

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.theme-btn {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  color: var(--rm-text-secondary);
  background: var(--rm-card-soft);
}

.theme-btn:hover {
  color: var(--rm-primary) !important;
  background: var(--rm-primary-soft) !important;
}

.user-entry {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--rm-text-secondary);
  padding: 4px 8px;
  border-radius: 10px;
  transition: background 0.2s ease;
}

.user-entry:hover {
  background: var(--rm-card-soft);
  color: var(--rm-text);
}

.user-name {
  font-size: 13px;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-arrow {
  font-size: 11px;
}

.content {
  margin: 18px;
  padding: 0;
}

.footer {
  text-align: center;
  color: var(--rm-text-muted);
  background: transparent;
  font-size: 12px;
}
</style>
