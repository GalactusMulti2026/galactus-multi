from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.security import verify_neon_access_token

bearer_scheme = HTTPBearer(auto_error=False)

def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="A valid Neon Auth session is required")
    try:
        claims = verify_neon_access_token(credentials.credentials)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid or expired Neon Auth session")
    auth_user_id = claims["sub"]
    email = claims["email"].strip().lower()
    user = db.query(User).filter(User.neon_auth_user_id == auth_user_id).first()
    if user is None:
        # Link legacy accounts only when Neon confirms ownership of the email.
        if claims.get("email_verified") is True or claims.get("emailVerified") is True:
            user = db.query(User).filter(User.email == email).first()
            if user is not None:
                if user.neon_auth_user_id not in (None, auth_user_id):
                    raise HTTPException(status_code=409, detail="This account is linked to another sign-in identity")
                user.neon_auth_user_id = auth_user_id
        if user is None:
            if db.query(User).filter(User.email == email).first():
                raise HTTPException(status_code=403, detail="Verify your email before linking this existing account")
            user = User(email=email, password_hash="!managed-by-neon-auth", neon_auth_user_id=auth_user_id)
            db.add(user)
        else:
            user.neon_auth_user_id = auth_user_id
        try:
            db.commit()
            db.refresh(user)
        except Exception:
            db.rollback()
            # A concurrent first request may have created the mapping.
            user = db.query(User).filter(User.neon_auth_user_id == auth_user_id).first()
            if user is None:
                raise HTTPException(status_code=409, detail="Unable to link your account; please retry")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account unavailable")
    if user.email.lower() != email and (claims.get("email_verified") is True or claims.get("emailVerified") is True):
        raise HTTPException(status_code=403, detail="Your sign-in email does not match this account")
    return user

def subscribed_user(user: User = Depends(current_user)) -> User:
    if user.subscription_status not in {"active", "trialing"}:
        raise HTTPException(status_code=402, detail="An active monthly subscription is required")
    return user

def owner_user(user: User = Depends(current_user)) -> User:
    if user.role != "owner":
        raise HTTPException(status_code=403, detail="Owner access required")
    return user
