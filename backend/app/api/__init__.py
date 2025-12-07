"""API 路由"""
from .papers import router as papers_router
from .tasks import router as tasks_router
from .ws import router as ws_router
from .figures import router as figures_router
from .tables import router as tables_router

__all__ = ["papers_router", "tasks_router", "ws_router", "figures_router", "tables_router"]
