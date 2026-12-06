"""路由总入口：新增模块时在这里挂一次即可。"""

from fastapi import APIRouter

from api import analysis, auth, goods, inventory, knowledge, rag, role, user, workorder

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(user.router)
api_router.include_router(role.router)
api_router.include_router(knowledge.router)
api_router.include_router(rag.router)
api_router.include_router(workorder.router)
api_router.include_router(goods.router)
api_router.include_router(inventory.router)
api_router.include_router(analysis.router)
