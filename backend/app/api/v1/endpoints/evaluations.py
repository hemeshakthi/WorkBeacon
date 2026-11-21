from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.dependencies import get_current_user_id
from backend.app.schemas.evaluations import RagEvaluationOut, ExtractionEvaluationOut, AgentEvaluationOut
from backend.app.services.evaluations.rag_metrics import RagMetricsEngine
from backend.app.services.evaluations.extraction_metrics import ExtractionMetricsEngine
from backend.app.services.evaluations.agent_metrics import AgentMetricsEngine

router = APIRouter()

@router.post("/rag/benchmark", response_model=RagEvaluationOut)
def run_rag_benchmark():
    """Runs full benchmark comparing 6 retrieval strategies and generation quality."""
    engine = RagMetricsEngine(top_k=5)
    result = engine.run_full_benchmark()
    return result

@router.post("/extraction/benchmark", response_model=ExtractionEvaluationOut)
def run_extraction_benchmark():
    """Runs candidate and job extraction benchmarks against versioned fixtures."""
    engine = ExtractionMetricsEngine()
    result = engine.run_full_extraction_benchmark()
    return result

@router.post("/agent/benchmark", response_model=AgentEvaluationOut)
def run_agent_benchmark():
    """Runs agent metrics evaluation with 16-node fault injection benchmark."""
    engine = AgentMetricsEngine()
    result = engine.run_full_agent_evaluation()
    return result
