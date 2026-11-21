from fastapi import APIRouter
from backend.app.api.v1.endpoints import (
    profile, documents, jobs, work_rights, companies,
    contacts, outreach, today, reminders, agent_runs, sources, user_data, rag, orchestrator,
    evaluations, privacy, observability
)

api_router = APIRouter()

api_router.include_router(orchestrator.router, tags=["Career Assistant Orchestrator"])
api_router.include_router(evaluations.router, prefix="/evaluations", tags=["Evaluations & Benchmarks"])
api_router.include_router(privacy.router, prefix="/privacy", tags=["Privacy Operations"])
api_router.include_router(observability.router, prefix="/observability", tags=["Observability & Telemetry"])

api_router.include_router(profile.router, tags=["Profile & Projects"])
api_router.include_router(documents.router, tags=["Documents & Resume"])
api_router.include_router(jobs.router, tags=["Jobs & Opportunities"])
api_router.include_router(work_rights.router, tags=["Work Rights & Visa"])
api_router.include_router(companies.router, tags=["Company Research"])
api_router.include_router(contacts.router, tags=["Network CRM"])
api_router.include_router(outreach.router, tags=["Outreach & Reply Copilot"])
api_router.include_router(today.router, tags=["Today Action Queue"])
api_router.include_router(reminders.router, tags=["Reminders"])
api_router.include_router(agent_runs.router, tags=["Agent Orchestration"])
api_router.include_router(sources.router, tags=["Sources Registry"])
api_router.include_router(user_data.router, tags=["Privacy & Data Deletion"])
api_router.include_router(rag.router, tags=["Knowledge Ingestion & Hybrid RAG"])
