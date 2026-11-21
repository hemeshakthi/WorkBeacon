from fastapi import APIRouter, Depends, HTTPException
from backend.app.dependencies import AuthenticatedUser, get_current_user

router = APIRouter()

@router.get("/sources/{source_id}")
def get_source_details(
    source_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    # Public & official source registry inspection
    return {
        "source_id": source_id,
        "publisher": "Department of Home Affairs",
        "url": "https://immi.homeaffairs.gov.au/visas/already-have-a-visa/check-visa-details-and-conditions",
        "jurisdiction": "Commonwealth of Australia",
        "effective_date": "2026-10-01",
        "review_status": "approved",
        "access_scope": "public"
    }
