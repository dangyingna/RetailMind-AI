<template>
  <div class="system-page">
    <PageHeader
      title="知识库"
      description="按业务分类沉淀售后政策、门店 SOP 和商品资料，AI 回答时会从选中的知识库里检索依据。"
      :icon="BookOutlined"
    >
      <template #extra>
        <a-button v-if="canCreate" type="primary" @click="openCreate">
          <PlusOutlined /> 新建知识库
        </a-button>
      </template>
    </PageHeader>

    <a-spin :spinning="loading">
      <a-row v-if="bases.length" :gutter="[16, 16]">
        <a-col v-for="item in bases" :key="item.id" :xs="24" :sm="12" :xl="8">
          <a-card class="kb-card" :body-style="{ padding: 0 }" hoverable>
            <div class="kb-cover" :style="{ background: coverMeta(item.kb_type).gradient }">
              <span class="cover-icon"><component :is="coverMeta(item.kb_type).icon" /></span>
              <span class="cover-code">{{ item.kb_code }}</span>
              <a-tag class="cover-status" :color="item.status === 1 ? 'green' : 'default'">
                {{ item.status === 1 ? '启用' : '停用' }}
              </a-tag>
            </div>

            <div class="kb-body">
              <div class="kb-title-row">
                <span class="kb-name">{{ item.name }}</span>
                <a-tag color="blue">{{ typeLabel(item.kb_type) }}</a-tag>
              </div>
              <p class="kb-desc">{{ item.description || '暂无说明，进入文档管理上传资料吧。' }}</p>

              <div class="kb-stats">
                <div class="kb-stat">
                  <FileTextOutlined />
                  <b>{{ item.doc_count }}</b>
                  <span>篇文档</span>
                </div>
                <div class="kb-stat">
                  <PartitionOutlined />
                  <b>{{ item.chunk_count }}</b>
                  <span>个片段</span>
                </div>
              </div>

              <div class="kb-actions">
                <a-button type="primary" size="small" @click="goDocuments(item)">
                  <FolderOpenOutlined /> 文档管理
                </a-button>
                <a-button v-if="canCreate" size="small" @click="openEdit(item)">
                  <EditOutlined /> 编辑
                </a-button>
                <a-popconfirm
                  v-if="canCreate"
                  title="确定删除该知识库？库内还有文档时不能删除"
                  ok-text="删除"
                  cancel-text="取消"
                  @confirm="handleDelete(item)"
                >
                  <a-button size="small" danger>
                    <DeleteOutlined />
                  </a-button>
                </a-popconfirm>
              </div>
            </div>
          </a-card>
        </a-col>
      </a-row>
      <a-empty v-else description="还没有知识库，先新建一个吧" />
    </a-spin>

    <a-modal
      v-model:open="modalOpen"
      :title="editing ? '编辑知识库' : '新建知识库'"
      :confirm-loading="saving"
      destroy-on-close
      @ok="submitForm"
    >
      <a-form ref="formRef" :model="form" :rules="rules" :label-col="{ span: 6 }" :wrapper-col="{ span: 17 }">
        <a-form-item label="知识库编码" name="kb_code">
          <a-input v-model:value="form.kb_code" :disabled="Boolean(editing)" placeholder="如 after_sale_policy，创建后不可改" />
        </a-form-item>
        <a-form-item label="名称" name="name">
          <a-input v-model:value="form.name" placeholder="如 售后政策库" />
        </a-form-item>
        <a-form-item label="类型" name="kb_type">
          <a-select v-model:value="form.kb_type" :options="typeOptions" />
        </a-form-item>
        <a-form-item label="说明" name="description">
          <a-textarea v-model:value="form.description" :rows="3" :maxlength="200" show-count placeholder="这个知识库放什么内容" />
        </a-form-item>
        <a-form-item v-if="editing" label="状态">
          <a-switch v-model:checked="form.enabled" checked-children="启用" un-checked-children="停用" />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import { useRouter } from 'vue-router'
import {
  BookOutlined,
  CustomerServiceOutlined,
  DeleteOutlined,
  EditOutlined,
  FileTextOutlined,
  FolderOpenOutlined,
  FolderOutlined,
  PartitionOutlined,
  PlusOutlined,
  ShoppingOutlined,
  ShopOutlined,
} from '@ant-design/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { useUserStore } from '@/stores/user'
import {
  createKnowledgeBase,
  deleteKnowledgeBase,
  listKnowledgeBases,
  updateKnowledgeBase,
} from '@/api/modules'

const router = useRouter()
const userStore = useUserStore()
const canCreate = computed(() => userStore.hasPermission('knowledge:create'))

const typeOptions = [
  { value: 'after_sale', label: '售后政策' },
  { value: 'store_sop', label: '门店 SOP' },
  { value: 'goods', label: '商品知识' },
  { value: 'general', label: '通用' },
]

const COVER_META = {
  after_sale: {
    icon: CustomerServiceOutlined,
    gradient: 'linear-gradient(135deg, #2563eb 0%, #60a5fa 100%)',
  },
  store_sop: {
    icon: ShopOutlined,
    gradient: 'linear-gradient(135deg, #059669 0%, #34d399 100%)',
  },
  goods: {
    icon: ShoppingOutlined,
    gradient: 'linear-gradient(135deg, #7c3aed 0%, #c084fc 100%)',
  },
  general: {
    icon: FolderOutlined,
    gradient: 'linear-gradient(135deg, #0f172a 0%, #475569 100%)',
  },
}

function coverMeta(type) {
  return COVER_META[type] || COVER_META.general
}

function typeLabel(value) {
  return typeOptions.find((item) => item.value === value)?.label || value
}

const loading = ref(false)
const saving = ref(false)
const bases = ref([])

async function loadBases() {
  loading.value = true
  try {
    bases.value = await listKnowledgeBases()
  } finally {
    loading.value = false
  }
}

function goDocuments(item) {
  router.push(`/knowledge/${item.id}/documents`)
}

// ------- 新建 / 编辑 -------
const modalOpen = ref(false)
const editing = ref(null)
const formRef = ref(null)
const form = reactive({ kb_code: '', name: '', kb_type: 'general', description: '', enabled: true })

const rules = {
  kb_code: [
    { required: true, message: '请输入知识库编码' },
    { pattern: /^[a-zA-Z0-9_-]+$/, message: '只能包含字母、数字、下划线和中划线' },
  ],
  name: [{ required: true, message: '请输入知识库名称' }],
}

function openCreate() {
  editing.value = null
  Object.assign(form, { kb_code: '', name: '', kb_type: 'general', description: '', enabled: true })
  modalOpen.value = true
}

function openEdit(item) {
  editing.value = item
  Object.assign(form, {
    kb_code: item.kb_code,
    name: item.name,
    kb_type: item.kb_type,
    description: item.description || '',
    enabled: item.status === 1,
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
      await updateKnowledgeBase(editing.value.id, {
        name: form.name,
        kb_type: form.kb_type,
        description: form.description || null,
        status: form.enabled ? 1 : 0,
      })
      message.success('知识库已更新')
    } else {
      await createKnowledgeBase({
        kb_code: form.kb_code,
        name: form.name,
        kb_type: form.kb_type,
        description: form.description || null,
      })
      message.success('知识库已创建，可以进去上传文档了')
    }
    modalOpen.value = false
    loadBases()
  } finally {
    saving.value = false
  }
}

async function handleDelete(item) {
  await deleteKnowledgeBase(item.id)
  message.success('知识库已删除')
  loadBases()
}

onMounted(loadBases)
</script>

<style scoped>
.kb-card {
  overflow: hidden;
  height: 100%;
}

.kb-cover {
  position: relative;
  height: 92px;
  padding: 16px 18px;
  color: #fff;
  display: flex;
  align-items: flex-end;
  overflow: hidden;
}

.kb-cover::after {
  content: '';
  position: absolute;
  right: -30px;
  top: -40px;
  width: 130px;
  height: 130px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.16);
}

.cover-icon {
  position: absolute;
  left: 18px;
  top: 16px;
  font-size: 24px;
  opacity: 0.95;
}

.cover-code {
  font-size: 12px;
  opacity: 0.9;
  letter-spacing: 0.4px;
}

.cover-status {
  position: absolute;
  right: 14px;
  bottom: 14px;
  margin: 0;
}

.kb-body {
  padding: 16px 18px 18px;
}

.kb-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  justify-content: space-between;
}

.kb-name {
  font-size: 16px;
  font-weight: 650;
  color: var(--rm-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.kb-desc {
  margin: 10px 0 12px;
  min-height: 40px;
  font-size: 13px;
  line-height: 1.6;
  color: var(--rm-text-secondary);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.kb-stats {
  display: flex;
  gap: 20px;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--rm-card-soft);
  color: var(--rm-text-secondary);
  font-size: 12px;
}

.kb-stat {
  display: flex;
  align-items: center;
  gap: 5px;
}

.kb-stat b {
  color: var(--rm-text);
  font-size: 14px;
}

.kb-actions {
  margin-top: 14px;
  display: flex;
  gap: 8px;
}
</style>
