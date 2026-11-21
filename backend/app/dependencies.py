from dataclasses import dataclass
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from backend.app.config import settings
from backend.app.database import get_db
from sqlalchemy.orm import Session
from backend.app.models import User, CandidateProfile, WorkRightsProfile

security = HTTPBearer(auto_error=False)

@dataclass
class AuthenticatedUser:
    id: str
    email: Optional[str] = None
    role: str = "authenticated"

def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> AuthenticatedUser:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization Header with Bearer Token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials
    try:
        # Decode JWT (matches Supabase JWT structure)
        payload = jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            options={"verify_aud": False}
        )
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token claims: 'sub' missing"
            )
        email = payload.get("email")
        role = payload.get("role", "authenticated")

    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token validation failed: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Ensure user record exists in database
    user = db.query(User).filter((User.auth_subject == user_id) | (User.id == user_id)).first()
    if not user:
        user = User(id=user_id, auth_subject=user_id, email=email)
        db.add(user)
        # Seed initial candidate and work-rights profiles for the user
        profile = CandidateProfile(
            user_id=user_id,
            display_name="Hemeshakthi K M" if "hemeshakthi" in str(email or "").lower() or user_id.startswith("user-a") else "Candidate",
            headline="Software Engineer | Distributed Systems & Backend",
            summary="Computer Science student specializing in distributed backend architectures and evidence-grounded AI systems.",
            target_roles=["Backend Engineer", "Distributed Systems Engineer"],
            preferred_states=["NSW", "VIC"]
        )
        work_rights = WorkRightsProfile(
            user_id=user_id,
            visa_subclass="500",
            visa_name="Student visa (subclass 500)",
            condition_codes=["8105"],
            fortnight_hour_limit=48
        )
        db.add(profile)
        db.add(work_rights)
        db.commit()

    return AuthenticatedUser(id=user_id, email=email, role=role)

def get_current_user_id(user: AuthenticatedUser = Depends(get_current_user)) -> str:
    return user.id
