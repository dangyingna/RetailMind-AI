import request from './request'

// 健康检查（数据库 + 大模型状态）
export const getHealth = () => request.get('/health')

// 知识库
export const listKnowledgeBases = () => request.get('/knowledge/bases')
export const getKnowledgeBase = (id) => request.get(`/knowledge/bases/${id}`)
export const createKnowledgeBase = (data) => request.post('/knowledge/bases', data)
export const updateKnowledgeBase = (id, data) => request.put(`/knowledge/bases/${id}`, data)
export const deleteKnowledgeBase = (id) => request.delete(`/knowledge/bases/${id}`)

// 文档
export const listKnowledgeDocuments = (params) => request.get('/knowledge/documents', { params })
export const uploadKnowledgeDocument = (formData) =>
  request.post('/knowledge/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000,
  })
export const deleteKnowledgeDocument = (id) => request.delete(`/knowledge/documents/${id}`)
export const reindexKnowledgeDocument = (id) => request.post(`/knowledge/documents/${id}/reindex`)
export const listKnowledgeChunks = (id) => request.get(`/knowledge/documents/${id}/chunks`)
export const previewKnowledgeDocument = (id) => request.get(`/knowledge/documents/${id}/preview`)

// RAG
export const ragIngest = (data) => request.post('/rag/ingest', data)
export const ragSearch = (data) => request.post('/rag/search', data)
export const ragChat = (data) => request.post('/rag/chat', data, { timeout: 120000 })
export const getRagHistory = (params) => request.get('/rag/history', { params })
export const listRagSessions = (params) => request.get('/rag/sessions', { params })
export const renameRagSession = (sessionId, title) =>
  request.patch(`/rag/sessions/${sessionId}`, { title })
export const deleteRagSession = (sessionId) => request.delete(`/rag/sessions/${sessionId}`)

// 工单
export const listWorkOrders = (params) => request.get('/workorder', { params })
export const getWorkOrderOptions = () => request.get('/workorder/options')
export const getWorkOrder = (id) => request.get(`/workorder/${id}`)
export const createWorkOrder = (data) => request.post('/workorder', data)
export const updateWorkOrderStatus = (id, data) => request.patch(`/workorder/${id}/status`, data)
export const assignWorkOrder = (id, data) => request.patch(`/workorder/${id}/assign`, data)
export const getWorkOrderFlows = (id) => request.get(`/workorder/${id}/flows`)
export const listWorkOrderComments = (id) => request.get(`/workorder/${id}/comments`)
export const createWorkOrderComment = (id, formData) =>
  request.post(`/workorder/${id}/comments`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
  })

// 商品
export const listGoods = (params) => request.get('/goods', { params })
export const getGoods = (id) => request.get(`/goods/${id}`)
export const createGoods = (data) => request.post('/goods', data)
export const updateGoods = (id, data) => request.put(`/goods/${id}`, data)
export const batchUpdateGoodsStatus = (data) => request.post('/goods/batch-status', data)
export const batchUpdateGoodsPrice = (data) => request.post('/goods/batch-price', data)
export const batchCreateGoods = (data) => request.post('/goods/batch-create', data)

// 库存
export const listInventory = (params) => request.get('/inventory', { params })
export const getInventoryOptions = () => request.get('/inventory/options')
export const createInventory = (data) => request.post('/inventory', data)
export const adjustInventory = (data) => request.post('/inventory/adjust', data)
export const listInventoryFlows = (params) => request.get('/inventory/flows', { params })
export const getInventoryStoreSummary = () => request.get('/inventory/store-summary')
export const getInventoryTrend = (params) => request.get('/inventory/trend', { params })

// 经营分析
export const getDashboardSummary = () => request.get('/analysis/dashboard/summary')
export const getAnalysisCharts = () => request.get('/analysis/charts')
export const nl2sql = (data) => request.post('/analysis/nl2sql', data)

// 系统管理 - 用户
export const listUsers = (params) => request.get('/system/users', { params })
export const createUser = (data) => request.post('/system/users', data)
export const updateUser = (id, data) => request.put(`/system/users/${id}`, data)
export const deleteUser = (id) => request.delete(`/system/users/${id}`)
export const setUserStatus = (id, status) => request.patch(`/system/users/${id}/status`, { status })
export const resetUserPassword = (id, newPassword) =>
  request.post(`/system/users/${id}/reset-password`, { new_password: newPassword })
export const assignUserRoles = (id, roleIds) => request.put(`/system/users/${id}/roles`, { role_ids: roleIds })

// 系统管理 - 角色与权限
export const listRoles = () => request.get('/system/roles')
export const createRole = (data) => request.post('/system/roles', data)
export const updateRole = (id, data) => request.put(`/system/roles/${id}`, data)
export const deleteRole = (id) => request.delete(`/system/roles/${id}`)
export const bindRolePermissions = (id, permissionIds) =>
  request.put(`/system/roles/${id}/permissions`, { permission_ids: permissionIds })
export const getPermissionTree = () => request.get('/system/permissions/tree')
