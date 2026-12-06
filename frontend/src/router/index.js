import { createRouter, createWebHistory } from 'vue-router'
import { message } from 'ant-design-vue'
import { TOKEN_KEY } from '@/api/request'
import { useUserStore } from '@/stores/user'
import BasicLayout from '@/layouts/BasicLayout.vue'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/login/index.vue'),
    meta: { title: '登录', public: true },
  },
  {
    path: '/',
    component: BasicLayout,
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/dashboard/index.vue'),
        meta: { title: '工作台' },
      },
      {
        path: 'knowledge',
        name: 'Knowledge',
        component: () => import('@/views/knowledge/index.vue'),
        meta: { title: '知识库', permission: 'knowledge:view' },
      },
      {
        path: 'knowledge/:kbId/documents',
        name: 'KnowledgeDocuments',
        component: () => import('@/views/knowledge/documents.vue'),
        meta: { title: '文档管理', permission: 'knowledge:view', activeMenu: '/knowledge' },
      },
      {
        path: 'rag',
        name: 'Rag',
        component: () => import('@/views/rag/index.vue'),
        meta: { title: 'AI 问答', permission: 'rag:view' },
      },
      {
        path: 'workorder',
        name: 'WorkOrder',
        component: () => import('@/views/workorder/index.vue'),
        meta: { title: '工单', permission: 'workorder:view' },
      },
      {
        path: 'workorder/:id',
        name: 'WorkOrderDetail',
        component: () => import('@/views/workorder/detail.vue'),
        meta: { title: '工单详情', permission: 'workorder:view', activeMenu: '/workorder' },
      },
      {
        path: 'goods',
        name: 'Goods',
        component: () => import('@/views/goods/index.vue'),
        meta: { title: '商品', permission: 'goods:view' },
      },
      {
        path: 'inventory',
        name: 'Inventory',
        component: () => import('@/views/inventory/index.vue'),
        meta: { title: '库存', permission: 'inventory:view' },
      },
      {
        path: 'analysis',
        name: 'Analysis',
        component: () => import('@/views/analysis/index.vue'),
        meta: { title: '经营分析', permission: 'analysis:view' },
      },
      {
        path: 'system/user',
        name: 'SystemUser',
        component: () => import('@/views/system/user/index.vue'),
        meta: { title: '用户管理', permission: 'system:user' },
      },
      {
        path: 'system/role',
        name: 'SystemRole',
        component: () => import('@/views/system/role/index.vue'),
        meta: { title: '角色权限', permission: 'system:role' },
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const hasToken = Boolean(localStorage.getItem(TOKEN_KEY))

  // 1. 没登录，一律回登录页（公开页面除外）
  if (!to.meta.public && !hasToken) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  // 2. 已登录还想去登录页，直接进工作台
  if (to.path === '/login' && hasToken) {
    return { path: '/dashboard' }
  }

  // 3. 有 token 但内存里没有用户信息（比如刷新页面），先拉一次
  if (hasToken) {
    const userStore = useUserStore()
    if (!userStore.userInfo) {
      try {
        await userStore.fetchUserInfo()
      } catch (error) {
        userStore.logout()
        return { path: '/login', query: { redirect: to.fullPath } }
      }
    }
    // 4. 页面级权限校验：没权限就回工作台
    if (to.meta.permission && !userStore.hasPermission(to.meta.permission)) {
      message.warning('当前账号没有访问该页面的权限')
      return { path: '/dashboard' }
    }
  }

  document.title = to.meta.title
    ? `${to.meta.title} - ${import.meta.env.VITE_APP_TITLE || 'RetailMind AI'}`
    : 'RetailMind AI'
})

export default router
