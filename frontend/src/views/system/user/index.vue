<template>
  <div class="system-page">
    <PageHeader
      title="用户管理"
      description="维护员工账号、所属部门和角色；角色决定能访问哪些菜单和接口。"
      :icon="TeamOutlined"
    >
      <template #extra>
        <a-button type="primary" @click="openCreate"><PlusOutlined /> 新增用户</a-button>
      </template>
    </PageHeader>

    <a-card>
      <a-form layout="inline" class="filter-bar">
        <a-form-item label="关键字">
          <a-input
            v-model:value="query.keyword"
            placeholder="账号 / 姓名 / 手机号"
            allow-clear
            @press-enter="search"
          />
        </a-form-item>
        <a-form-item label="状态">
          <a-select v-model:value="query.status" style="width: 120px" allow-clear placeholder="全部">
            <a-select-option :value="1">启用</a-select-option>
            <a-select-option :value="0">禁用</a-select-option>
          </a-select>
        </a-form-item>
        <a-form-item>
          <a-space>
            <a-button type="primary" @click="search"><SearchOutlined /> 查询</a-button>
            <a-button @click="resetQuery">重置</a-button>
          </a-space>
        </a-form-item>
      </a-form>

      <TableToolbar
        v-model:visibleKeys="visibleKeys"
        :columns="columns"
        :export-rows="rows"
        export-name="用户列表"
      >
        <template #right>
          <a-button size="small" @click="loadData"><ReloadOutlined /> 刷新</a-button>
        </template>
      </TableToolbar>

      <a-table
        :columns="filteredColumns"
        :data-source="rows"
        :loading="loading"
        :pagination="pagination"
        :scroll="{ x: 1150 }"
        row-key="id"
        size="middle"
        @change="onTableChange"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'real_name'">
            <div class="user-cell">
              <a-avatar :size="36" :style="{ background: avatarColor(record.real_name || record.username) }">
                {{ (record.real_name || record.username).slice(0, 1) }}
              </a-avatar>
              <div class="user-meta">
                <div class="user-name">{{ record.real_name || '未填写姓名' }}</div>
                <div class="muted">@{{ record.username }}</div>
              </div>
            </div>
          </template>
          <template v-else-if="column.key === 'role_codes'">
            <a-tag v-for="code in record.role_codes" :key="code" color="blue">{{ code }}</a-tag>
            <span v-if="!record.role_codes || !record.role_codes.length" class="muted">未分配</span>
          </template>
          <template v-else-if="column.key === 'department'">
            <a-tag v-if="record.department" color="purple">{{ record.department }}</a-tag>
            <span v-else class="muted">-</span>
          </template>
          <template v-else-if="column.key === 'status'">
            <a-switch
              :checked="record.status === 1"
              :disabled="record.username === 'admin'"
              checked-children="启用"
              un-checked-children="禁用"
              @change="(checked) => toggleStatus(record, checked)"
            />
          </template>
          <template v-else-if="column.key === 'last_login_at'">
            <span :class="{ muted: !record.last_login_at }">{{ formatTime(record.last_login_at) }}</span>
          </template>
          <template v-else-if="column.key === 'action'">
            <a-space>
              <a @click="openEdit(record)">编辑</a>
              <a @click="openReset(record)">重置密码</a>
              <a-popconfirm
                v-if="record.username !== 'admin'"
                title="确定删除该用户？（软删除，可保留数据）"
                ok-text="删除"
                cancel-text="取消"
                @confirm="handleDelete(record)"
              >
                <a class="danger">删除</a>
              </a-popconfirm>
              <span v-else class="muted">不可删除</span>
            </a-space>
          </template>
        </template>
      </a-table>
    </a-card>

    <!-- 新增 / 编辑用户 -->
    <a-modal
      v-model:open="modalOpen"
      :title="editing ? '编辑用户' : '新增用户'"
      :confirm-loading="saving"
      destroy-on-close
      @ok="submitForm"
    >
      <a-form ref="formRef" :model="form" :rules="rules" :label-col="{ span: 6 }" :wrapper-col="{ span: 17 }">
        <a-form-item label="登录账号" name="username">
          <a-input v-model:value="form.username" :disabled="Boolean(editing)" placeholder="3-64 个字符" />
        </a-form-item>
        <a-form-item v-if="!editing" label="初始密码" name="password">
          <a-input-password v-model:value="form.password" placeholder="至少 6 位" />
        </a-form-item>
        <a-form-item label="姓名" name="real_name">
          <a-input v-model:value="form.real_name" placeholder="员工姓名" />
        </a-form-item>
        <a-form-item label="手机号" name="phone">
          <a-input v-model:value="form.phone" placeholder="选填，11 位手机号" />
        </a-form-item>
        <a-form-item label="邮箱" name="email">
          <a-input v-model:value="form.email" placeholder="选填" />
        </a-form-item>
        <a-form-item label="部门" name="department">
          <a-input v-model:value="form.department" placeholder="如 售后部 / 门店运营部" />
        </a-form-item>
        <a-form-item label="角色" name="role_ids">
          <a-select
            v-model:value="form.role_ids"
            mode="multiple"
            placeholder="可多选，决定该用户能看哪些菜单"
            :options="roleOptions"
          />
        </a-form-item>
      </a-form>
    </a-modal>

    <!-- 重置密码 -->
    <a-modal v-model:open="resetOpen" title="重置密码" :confirm-loading="saving" destroy-on-close @ok="submitReset">
      <a-form layout="vertical">
        <a-form-item label="账号">
          <a-input :value="resetTarget ? resetTarget.username : ''" disabled />
        </a-form-item>
        <a-form-item label="新密码">
          <a-input-password v-model:value="newPassword" placeholder="至少 6 位" />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import {
  PlusOutlined,
  ReloadOutlined,
  SearchOutlined,
  TeamOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import TableToolbar from '@/components/TableToolbar.vue'
import {
  createUser,
  deleteUser,
  listRoles,
  listUsers,
  resetUserPassword,
  setUserStatus,
  updateUser,
} from '@/api/modules'
import { avatarColor, formatTime } from '@/utils/format'

const columns = [
  { title: '用户', key: 'real_name', width: 200 },
  { title: '角色', key: 'role_codes', width: 180 },
  { title: '部门', key: 'department', width: 110 },
  { title: '手机号', dataIndex: 'phone', key: 'phone', width: 125 },
  { title: '邮箱', dataIndex: 'email', key: 'email', width: 170, ellipsis: true },
  { title: '状态', key: 'status', width: 100 },
  { title: '最后登录', key: 'last_login_at', width: 155 },
  { title: '操作', key: 'action', width: 210, fixed: 'right' },
]

const visibleKeys = ref(columns.map((column) => column.key))
const filteredColumns = computed(() =>
  columns.filter((column) => column.key === 'action' || visibleKeys.value.includes(column.key)),
)

const loading = ref(false)
const saving = ref(false)
const rows = ref([])
const roleOptions = ref([])

const query = reactive({ keyword: '', status: undefined })
const pagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0,
  showSizeChanger: true,
  showTotal: (total) => `共 ${total} 条`,
})

async function loadData() {
  loading.value = true
  try {
    const data = await listUsers({
      page: pagination.current,
      size: pagination.pageSize,
      keyword: query.keyword || undefined,
      status: query.status ?? undefined,
    })
    rows.value = data.items
    pagination.total = data.total
  } finally {
    loading.value = false
  }
}

async function loadRoles() {
  const roles = await listRoles()
  roleOptions.value = roles.map((role) => ({
    label: `${role.role_name}（${role.role_code}）`,
    value: role.id,
  }))
}

function search() {
  pagination.current = 1
  loadData()
}

function resetQuery() {
  query.keyword = ''
  query.status = undefined
  search()
}

function onTableChange(pg) {
  pagination.current = pg.current
  pagination.pageSize = pg.pageSize
  loadData()
}

// ------- 新增 / 编辑 -------
const modalOpen = ref(false)
const editing = ref(null)
const formRef = ref(null)
const form = reactive({
  username: '',
  password: '',
  real_name: '',
  phone: '',
  email: '',
  department: '',
  role_ids: [],
})

const rules = {
  username: [
    { required: true, message: '请输入登录账号' },
    { min: 3, max: 64, message: '账号长度为 3-64 个字符' },
  ],
  password: [
    { required: true, message: '请输入初始密码' },
    { min: 6, max: 64, message: '密码至少 6 位' },
  ],
  real_name: [{ required: true, message: '请输入员工姓名' }],
  phone: [{ pattern: /^1?\d{10,11}$/, message: '手机号格式不正确', trigger: 'blur' }],
  email: [{ type: 'email', message: '邮箱格式不正确', trigger: 'blur' }],
  role_ids: [{ required: true, type: 'array', min: 1, message: '请至少选择一个角色' }],
}

function resetForm() {
  Object.assign(form, {
    username: '',
    password: '',
    real_name: '',
    phone: '',
    email: '',
    department: '',
    role_ids: [],
  })
}

function openCreate() {
  editing.value = null
  resetForm()
  modalOpen.value = true
}

function openEdit(record) {
  editing.value = record
  Object.assign(form, {
    username: record.username,
    password: '',
    real_name: record.real_name || '',
    phone: record.phone || '',
    email: record.email || '',
    department: record.department || '',
    role_ids: [...(record.role_ids || [])],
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
      await updateUser(editing.value.id, {
        real_name: form.real_name,
        phone: form.phone || null,
        email: form.email || null,
        department: form.department || null,
        role_ids: form.role_ids,
      })
      message.success('用户已更新')
    } else {
      await createUser({
        username: form.username,
        password: form.password,
        real_name: form.real_name,
        phone: form.phone || null,
        email: form.email || null,
        department: form.department || null,
        role_ids: form.role_ids,
      })
      message.success('用户已创建')
    }
    modalOpen.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

// ------- 启用 / 禁用 -------
async function toggleStatus(record, checked) {
  try {
    await setUserStatus(record.id, checked ? 1 : 0)
    record.status = checked ? 1 : 0
    message.success(checked ? '账号已启用' : '账号已禁用')
  } catch (error) {
    loadData()
  }
}

// ------- 重置密码 -------
const resetOpen = ref(false)
const resetTarget = ref(null)
const newPassword = ref('')

function openReset(record) {
  resetTarget.value = record
  newPassword.value = ''
  resetOpen.value = true
}

async function submitReset() {
  if (!newPassword.value || newPassword.value.length < 6) {
    message.warning('新密码至少 6 位')
    return
  }
  saving.value = true
  try {
    await resetUserPassword(resetTarget.value.id, newPassword.value)
    message.success('密码已重置')
    resetOpen.value = false
  } finally {
    saving.value = false
  }
}

// ------- 删除 -------
async function handleDelete(record) {
  await deleteUser(record.id)
  message.success('用户已删除')
  if (rows.value.length === 1 && pagination.current > 1) {
    pagination.current -= 1
  }
  loadData()
}

onMounted(() => {
  loadData()
  loadRoles().catch(() => {})
})
</script>

<style scoped>
.user-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.user-meta {
  min-width: 0;
}

.user-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--rm-text);
}

.muted {
  color: var(--rm-text-muted);
  font-size: 12px;
}
</style>
