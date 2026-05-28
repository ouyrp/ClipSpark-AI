from fastapi import APIRouter

from app.api.routes import asset_sources, assets, edit_plans, feedback, generate, health, projects, publish, render_jobs, text_generate

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(projects.router)
api_router.include_router(assets.router)
api_router.include_router(asset_sources.router)
api_router.include_router(generate.router)
api_router.include_router(text_generate.router)
api_router.include_router(edit_plans.router)
api_router.include_router(render_jobs.router)
api_router.include_router(publish.router)
api_router.include_router(feedback.router)
