<template>
  <div class="page-header">
    <a-breadcrumb class="page-crumb">
      <a-breadcrumb-item v-for="(item, index) in crumbItems" :key="`${item.title}-${index}`">
        <router-link v-if="item.path && index < crumbItems.length - 1" :to="item.path">
          {{ item.title }}
        </router-link>
        <span v-else>{{ item.title }}</span>
      </a-breadcrumb-item>
    </a-breadcrumb>

    <div class="header-row">
      <div class="header-main">
        <div class="title-row">
          <a-button v-if="back" type="text" size="small" class="back-btn" @click="goBack">
            <ArrowLeftOutlined />
          </a-button>
          <span v-if="icon" class="title-icon"><component :is="icon" /></span>
          <h2 class="page-title">{{ title }}</h2>
          <slot name="tag" />
        </div>
        <p v-if="description" class="page-desc">{{ description }}</p>
      </div>
      <div class="header-extra">
        <slot name="extra" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeftOutlined } from '@ant-design/icons-vue'

const props = defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
  icon: { type: [Object, Function], default: null },
  back: { type: Boolean, default: false },
  // 手动指定面包屑： [{ title, path }]
  breadcrumb: { type: Array, default: null },
  homePath: { type: String, default: '/dashboard' },
})

const route = useRoute()
const router = useRouter()

// 二级页面没有独立菜单，用 activeMenu 找到父级菜单名，面包屑层级更清楚
const MENU_LABELS = {
  '/dashboard': '工作台',
  '/knowledge': '知识库',
  '/rag': 'AI 问答',
  '/workorder': '工单',
  '/goods': '商品',
  '/inventory': '库存',
  '/analysis': '经营分析',
  '/system': '系统管理',
  '/system/user': '用户管理',
  '/system/role': '角色权限',
}

const crumbItems = computed(() => {
  if (props.breadcrumb?.length) return props.breadcrumb
  const items = [{ title: '首页', path: props.homePath }]
  const activeMenu = route.meta.activeMenu
  if (activeMenu) {
    items.push({ title: MENU_LABELS[activeMenu] || activeMenu, path: activeMenu })
  }
  items.push({ title: props.title })
  return items
})

function goBack() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push(props.homePath)
  }
}
</script>

<style scoped>
.page-header {
  margin-bottom: 18px;
}

.page-crumb {
  margin-bottom: 10px;
  font-size: 13px;
}

.header-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.title-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.back-btn {
  margin-left: -8px;
}

.title-icon {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 17px;
  background: linear-gradient(135deg, #2563eb, #60a5fa);
  box-shadow: 0 6px 16px rgba(37, 99, 235, 0.28);
}

.page-title {
  margin: 0;
  font-size: 21px;
  font-weight: 650;
  color: var(--rm-text);
  letter-spacing: 0.2px;
}

.page-desc {
  margin: 8px 0 0;
  color: var(--rm-text-secondary);
  font-size: 13px;
  line-height: 1.7;
  max-width: 860px;
}

.header-extra {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
