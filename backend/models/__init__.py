"""模型统一出口：导入本模块即完成全部表注册（建表 SQL 依赖这个行为）。

表清单（17 张业务表 + 1 张库存表）：
    sys_user / sys_role / sys_permission / user_role / role_permission
    knowledge_base / knowledge_document / knowledge_chunk / chat_history
    customer / store / goods / orders / order_item
    work_order / work_order_flow / ai_call_log / inventory
"""

from models.ai_log import AiCallLog, AiCallLogOut
from models.chat import ChatHistory, ChatHistoryOut
from models.customer import Customer, CustomerCreate, CustomerOut
from models.goods import Goods, GoodsCreate, GoodsOut
from models.inventory import (
    Inventory,
    InventoryAdjust,
    InventoryCreate,
    InventoryFlow,
    InventoryFlowOut,
    InventoryOut,
)
from models.knowledge import (
    KnowledgeBase,
    KnowledgeBaseCreate,
    KnowledgeBaseOut,
    KnowledgeChunk,
    KnowledgeChunkOut,
    KnowledgeDocument,
    KnowledgeDocumentCreate,
    KnowledgeDocumentOut,
)
from models.order import Order, OrderCreate, OrderItem, OrderItemCreate, OrderItemOut, OrderOut
from models.rbac import (
    RolePermission,
    SysPermission,
    SysRole,
    SysUser,
    TokenOut,
    UserCreate,
    UserLogin,
    UserOut,
    UserRole,
)
from models.store import Store, StoreCreate, StoreOut
from models.workorder import (
    WorkOrder,
    WorkOrderComment,
    WorkOrderCommentOut,
    WorkOrderCreate,
    WorkOrderFlow,
    WorkOrderFlowOut,
    WorkOrderOut,
)

__all__ = [
    # RBAC
    "SysUser",
    "SysRole",
    "SysPermission",
    "UserRole",
    "RolePermission",
    "UserCreate",
    "UserLogin",
    "UserOut",
    "TokenOut",
    # 知识库
    "KnowledgeBase",
    "KnowledgeDocument",
    "KnowledgeChunk",
    "KnowledgeBaseCreate",
    "KnowledgeBaseOut",
    "KnowledgeDocumentCreate",
    "KnowledgeDocumentOut",
    "KnowledgeChunkOut",
    "ChatHistory",
    "ChatHistoryOut",
    # 客户 / 门店 / 商品
    "Customer",
    "CustomerCreate",
    "CustomerOut",
    "Store",
    "StoreCreate",
    "StoreOut",
    "Goods",
    "GoodsCreate",
    "GoodsOut",
    # 订单
    "Order",
    "OrderItem",
    "OrderCreate",
    "OrderItemCreate",
    "OrderOut",
    "OrderItemOut",
    # 工单
    "WorkOrder",
    "WorkOrderFlow",
    "WorkOrderComment",
    "WorkOrderCommentOut",
    "WorkOrderCreate",
    "WorkOrderOut",
    "WorkOrderFlowOut",
    # 日志 / 库存
    "AiCallLog",
    "AiCallLogOut",
    "Inventory",
    "InventoryCreate",
    "InventoryAdjust",
    "InventoryOut",
    "InventoryFlow",
    "InventoryFlowOut",
]
