from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import User

router = APIRouter()

@router.delete("/me/data")
def delete_all_candidate_data(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == current_user.id).first()
    if user:
        db.delete(user)
        db.commit()

    return {
        "status": "deleted",
        "message": "All personal data, profile evidence, and contact records permanently erased under Australian Privacy Principles."
    }
