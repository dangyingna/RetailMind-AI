<template>
  <div class="system-page">
    <PageHeader
      title="角色权限"
      description="角色决定用户能看到哪些菜单、能调用哪些接口；分配权限时可以先在「勾选预览」里确认效果。"
      :icon="SafetyCertificateOutlined"
    >
      <template #extra>
        <a-button type="primary" @click="openCreate"><PlusOutlined /> 新增角色</a-button>
      </template>
    </PageHeader>

    <a-card>
      <a-alert
        class="tip"
        type="info"
        show-icon
        message="删除角色前需要先解除该角色下的用户绑定。"
      />

      <a-table
        :columns="columns"
        :data-source="rows"
        :loading="loading"
        :pagination="false"
        row-key="id"
        size="middle"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'role_code'">
            <a-tag color="geekblue">{{ record.role_code }}</a-tag>
          </template>
          <template v-else-if="column.key === 'user_count'">
            <a-tag :color="record.user_count > 0 ? 'blue' : 'default'">
              <TeamOutlined /> {{ record.user_count }} 人
            </a-tag>
          </template>
          <template v-else-if="column.key === 'status'">
            <a-badge
              :status="record.status === 1 ? 'success' : 'default'"
              :text="record.status === 1 ? '启用' : '禁用'"
            />
          </template>
          <template v-else-if="column.key === 'action'">
            <a-space>
              <a @click="openEdit(record)">编辑</a>
              <a @click="openPermissions(record)">分配权限</a>
              <a-popconfirm
                v-if="record.role_code !== 'admin' && record.user_count === 0"
                title="确定删除该角色？"
                ok-text="删除"
                cancel-text="取消"
                @confirm="handleDelete(record)"
              >
                <a class="danger">删除</a>
              </a-popconfirm>
              <span v-else class="muted">{{ record.role_code === 'admin' ? '内置角色' : '有用户绑定' }}</span>
            </a-space>
          </template>
        </template>
      </a-table>
    </a-card>

    <!-- 新增 / 编辑角色 -->
    <a-modal
      v-model:open="modalOpen"
      :title="editing ? '编辑角色' : '新增角色'"
      :confirm-loading="saving"
      destroy-on-close
      @ok="submitForm"
    >
      <a-form ref="formRef" :model="form" :rules="rules" :label-col="{ span: 6 }" :wrapper-col="{ span: 17 }">
        <a-form-item label="角色编码" name="role_code">
          <a-input v-model:value="form.role_code" :disabled="Boolean(editing)" placeholder="如 shop_manager，创建后不可修改" />
        </a-form-item>
        <a-form-item label="角色名称" name="role_name">
          <a-input v-model:value="form.role_name" placeholder="如 门店店长" />
        </a-form-item>
        <a-form-item label="角色描述" name="description">
          <a-textarea v-model:value="form.description" :rows="3" placeholder="这个角色负责什么" />
        </a-form-item>
        <a-form-item label="排序" name="sort">
          <a-input-number v-model:value="form.sort" :min="0" :max="999" style="width: 100%" />
        </a-form-item>
        <a-form-item v-if="editing" label="状态">
          <a-switch v-model:checked="form.enabled" checked-children="启用" un-checked-children="禁用" />
        </a-form-item>
      </a-form>
    </a-modal>

    <!-- 分配权限 -->
    <a-drawer v-model:open="permOpen" :title="permTitle" width="620" :body-style="{ paddingBottom: '80px' }">
      <a-tabs v-model:activeKey="permTab">
        <a-tab-pane key="tree" tab="权限树">
          <a-space class="perm-toolbar" wrap>
            <a-button size="small" @click="checkAll">全选</a-button>
            <a-button size="small" @click="clearAll">清空</a-button>
            <a-button size="small" @click="expandAll">展开全部</a-button>
            <a-button size="small" @click="collapseAll">收起</a-button>
            <a-tag color="blue">已选 {{ checkedKeys.length }} 项</a-tag>
          </a-space>
          <div class="perm-hint">勾选是精确授权：勾了父级菜单不会自动勾选子按钮，请按需逐项勾选。</div>
          <a-tree
            v-model:expandedKeys="expandedKeys"
            :checked-keys="checkedKeys"
            :check-strictly="true"
            :tree-data="treeData"
            checkable
            default-expand-all
            @check="onCheck"
          />
        </a-tab-pane>

        <a-tab-pane key="preview" tab="勾选预览">
          <a-empty v-if="!checkedKeys.length" description="还没有勾选任何权限" />
          <div v-else class="preview-list">
            <a-card v-for="group in previewGroups" :key="group.name" size="small" class="preview-card">
              <template #title>
                <a-space>
                  <component :is="group.icon" />
                  {{ group.name }}
                  <a-tag color="blue">{{ group.items.length }}</a-tag>
                </a-space>
              </template>
              <a-space wrap>
                <a-tag v-for="item in group.items" :key="item.id" :color="item.perm_type === 'menu' ? 'blue' : 'default'">
                  {{ item.perm_name }}
                </a-tag>
              </a-space>
            </a-card>
          </div>
          <a-alert
            type="success"
            show-icon
            class="preview-tip"
            message="保存后，该角色下的用户重新登录即可看到对应菜单和按钮。"
          />
        </a-tab-pane>
      </a-tabs>

      <template #footer>
        <a-space style="float: right">
          <a-button @click="permOpen = false">取消</a-button>
          <a-button type="primary" :loading="saving" @click="savePermissions">保存权限</a-button>
        </a-space>
      </template>
    </a-drawer>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import {
  AppstoreOutlined,
  BarChartOutlined,
  BookOutlined,
  CustomerServiceOutlined,
  DashboardOutlined,
  DatabaseOutlined,
  MessageOutlined,
  PlusOutlined,
  SafetyCertificateOutlined,
  SettingOutlined,
  ShoppingOutlined,
  TeamOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import {
  bindRolePermissions,
  createRole,
  deleteRole,
  getPermissionTree,
  listRoles,
  updateRole,
} from '@/api/modules'

const columns = [
  { title: '角色编码', key: 'role_code', width: 160 },
  { title: '角色名称', dataIndex: 'role_name', key: 'role_name', width: 140 },
  { title: '角色描述', dataIndex: 'description', key: 'description' },
  { title: '绑定用户', key: 'user_count', width: 110 },
  { title: '状态', key: 'status', width: 100 },
  { title: '操作', key: 'action', width: 230 },
]

const loading = ref(false)
const saving = ref(false)
const rows = ref([])

async function loadRoles() {
  loading.value = true
  try {
    rows.value = await listRoles()
  } finally {
    loading.value = false
  }
}

// ------- 新增 / 编辑 -------
const modalOpen = ref(false)
const editing = ref(null)
const formRef = ref(null)
const form = reactive({ role_code: '', role_name: '', description: '', sort: 0, enabled: true })

const rules = {
  role_code: [
    { required: true, message: '请输入角色编码' },
    { min: 2, max: 64, message: '角色编码长度为 2-64 个字符' },
  ],
  role_name: [{ required: true, message: '请输入角色名称' }],
}

function openCreate() {
  editing.value = null
  Object.assign(form, { role_code: '', role_name: '', description: '', sort: 0, enabled: true })
  modalOpen.value = true
}

function openEdit(record) {
  editing.value = record
  Object.assign(form, {
    role_code: record.role_code,
    role_name: record.role_name,
    description: record.description || '',
    sort: record.sort ?? 0,
    enabled: record.status === 1,
  })
  modalOpen.value = true
}

async function submitForm() {
  try {
    await formRef.value.validate()
  } catch (error) {
    return
  }
  saving.value = true
  try {
    if (editing.value) {
      await updateRole(editing.value.id, {
        role_name: form.role_name,
        description: form.description || null,
        sort: form.sort,
        status: form.enabled ? 1 : 0,
      })
      message.success('角色已更新')
    } else {
      await createRole({
        role_code: form.role_code,
        role_name: form.role_name,
        description: form.description || null,
        sort: form.sort,
      })
      message.success('角色已创建，记得再分配权限')
    }
    modalOpen.value = false
    loadRoles()
  } finally {
    saving.value = false
  }
}

// ------- 删除 -------
async function handleDelete(record) {
  await deleteRole(record.id)
  message.success('角色已删除')
  loadRoles()
}

// ------- 分配权限 -------
const permOpen = ref(false)
const permTab = ref('tree')
const permRole = ref(null)
const permissionTree = ref([])
const checkedKeys = ref([])
const expandedKeys = ref([])

const permTitle = computed(() =>
  permRole.value ? `分配权限 - ${permRole.value.role_name}（${permRole.value.role_code}）` : '分配权限',
)

const NODE_ICONS = {
  dashboard: DashboardOutlined,
  knowledge: BookOutlined,
  rag: MessageOutlined,
  workorder: CustomerServiceOutlined,
  goods: ShoppingOutlined,
  inventory: DatabaseOutlined,
  analysis: BarChartOutlined,
  system: SettingOutlined,
  default: AppstoreOutlined,
}

function iconForNode(node) {
  const code = node.perm_code || ''
  const prefix = code.split(':')[0]
  return NODE_ICONS[prefix] || NODE_ICONS.default
}

function mapTree(nodes) {
  return nodes.map((node) => ({
    key: node.id,
    title: `${node.perm_name}（${node.perm_code}）`,
    children: node.children && node.children.length ? mapTree(node.children) : undefined,
  }))
}

const treeData = computed(() => mapTree(permissionTree.value))

async function loadPermissionTree() {
  if (permissionTree.value.length) return
  permissionTree.value = await getPermissionTree()
}

async function openPermissions(record) {
  permRole.value = record
  permTab.value = 'tree'
  checkedKeys.value = [...(record.permission_ids || [])]
  permOpen.value = true
  await loadPermissionTree()
  expandedKeys.value = collectParentIds(permissionTree.value)
}

function onCheck(keys) {
  checkedKeys.value = Array.isArray(keys) ? keys : keys.checked || []
}

function flattenIds(nodes) {
  return nodes.flatMap((node) => [node.id, ...(node.children ? flattenIds(node.children) : [])])
}

function collectParentIds(nodes) {
  const result = []
  const walk = (items) => {
    items.forEach((item) => {
      if (item.children && item.children.length) {
        result.push(item.id)
        walk(item.children)
      }
    })
  }
  walk(nodes)
  return result
}

function checkAll() {
  checkedKeys.value = flattenIds(permissionTree.value)
}

function clearAll() {
  checkedKeys.value = []
}

function expandAll() {
  expandedKeys.value = collectParentIds(permissionTree.value)
}

function collapseAll() {
  expandedKeys.value = []
}

// 勾选预览：把选中的权限按顶级菜单分组，方便确认授权范围
const previewGroups = computed(() => {
  const selected = new Set(checkedKeys.value)
  const groups = []
  permissionTree.value.forEach((root) => {
    const items = []
    const walk = (node) => {
      if (selected.has(node.id)) items.push(node)
      ;(node.children || []).forEach(walk)
    }
    walk(root)
    if (items.length) {
      groups.push({ name: root.perm_name, icon: iconForNode(root), items })
    }
  })
  return groups
})

async function savePermissions() {
  saving.value = true
  try {
    await bindRolePermissions(permRole.value.id, checkedKeys.value)
    message.success('权限已保存，用户重新登录后生效')
    permOpen.value = false
    loadRoles()
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadRoles()
  loadPermissionTree().catch(() => {})
})
</script>

<style scoped>
.tip {
  margin-bottom: 16px;
}

.perm-toolbar {
  margin-bottom: 8px;
}

.perm-hint {
  margin-bottom: 12px;
  color: var(--rm-text-muted);
  font-size: 12px;
}

.preview-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.preview-card {
  border-radius: 12px;
}

.preview-tip {
  margin-top: 16px;
}
</style>
