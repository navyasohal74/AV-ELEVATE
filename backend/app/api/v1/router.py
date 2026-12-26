from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.copilot import router as copilot_router
from app.api.v1.employee import router as employee_router
from app.api.v1.health import router as health_router
from app.api.v1.hr import router as hr_router
from app.api.v1.hr_management import router as hr_management_router
from app.api.v1.interventions import router as interventions_router
from app.api.v1.manager import router as manager_router
from app.api.v1.memory import router as memory_router
from app.api.v1.nudges import router as nudges_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(copilot_router)
api_router.include_router(nudges_router)
api_router.include_router(interventions_router)
api_router.include_router(memory_router)
api_router.include_router(employee_router)
api_router.include_router(manager_router)
api_router.include_router(hr_router)
api_router.include_router(hr_management_router)
